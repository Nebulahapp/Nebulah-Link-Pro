import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'bridge'))
import xbdm
import screenshot
from server import Bridge


class Stream:
    def __init__(self, reply):
        self.queue = bytearray(reply)
        self.commands = []
        self.closed = False

    def __enter__(self):return self
    def __exit__(self, *_):self.closed = True
    def settimeout(self, timeout):self.timeout = timeout
    def sendall(self, command):self.commands.append(command)
    def recv(self, count):
        data = self.queue[:count]
        del self.queue[:count]
        return bytes(data)
    def recv_into(self, buffer):
        data = self.recv(len(buffer))
        buffer[:len(data)] = data
        return len(data)


class XbdmDriveProbe(unittest.TestCase):
    def probe(self, reply):
        stream = Stream(reply)
        with patch.object(xbdm.socket, 'create_connection', return_value=stream) as connect:
            result = xbdm.drives('192.168.12.141')
        connect.assert_called_once_with(('192.168.12.141', 730), timeout=3)
        self.assertEqual(stream.commands, [b'drivelist\r\n'])
        self.assertTrue(stream.closed)
        return result

    def test_lists_actual_roots_without_assuming_hdd_or_usb(self):
        reply = b'201- connected\r\n202- list\r\ndrivename="Flash:"\r\ndrivename="Custom2:"\r\ndrivename="flash:"\r\n.\r\n'
        self.assertEqual(self.probe(reply), ['Flash:\\', 'Custom2:\\'])

    def test_malformed_or_incomplete_reply_is_not_an_empty_drive_list(self):
        for reply in (b'201- connected\r\n202- list\r\ndrivename="Hdd:"\r\n',
                      b'201- connected\r\n202- list\r\ndrivename="Hdd:\\bad"\r\n.\r\n',
                      b'201- connected\r\n400- rejected\r\n'):
            with self.subTest(reply=reply), self.assertRaises(ValueError):self.probe(reply)

    def test_compares_with_neighborhood_and_does_not_override_its_roots(self):
        bridge = Bridge('unused')
        bridge.target = '192.168.12.141'
        bridge.adapter = lambda action: {'drives':['Hdd:\\','Usb0:\\'], 'storage':{'source':'xdevkit','state':'OK'}}
        with patch.object(xbdm, 'drives', return_value=['Hdd:\\','Flash:\\']):
            result = bridge.dispatch('console/storage-compare', {})
        self.assertEqual(result['only_neighborhood'], ['Usb0:\\'])
        self.assertEqual(result['only_xbdm'], ['Flash:\\'])
        self.assertEqual(bridge.drives, ['Hdd:\\','Usb0:\\'])
        with patch.object(xbdm, 'drives', side_effect=OSError('private socket detail')):
            unavailable = bridge.dispatch('console/storage-compare', {})
        self.assertEqual(unavailable['state'], 'unavailable')
        self.assertNotIn('private socket detail', str(unavailable))


class XbdmScreenshot(unittest.TestCase):
    def test_bounded_tiled_capture_returns_png_without_disk_write(self):
        raw=bytearray(4096);raw[:4]=b'\x00\x00\xff\x00'
        header=(b'203- binary response follows\r\n'
                b'pitch=0x80 width=0x20 height=0x20 format=0x18280186 '
                b'offsetx=0x0 offsety=0x0, framebuffersize=0x1000 '
                b'sw=0x20 sh=0x20 colorspace=0x0\r\n')
        stream=Stream(b'201- connected\r\n'+header+raw)
        with patch.object(xbdm.socket,'create_connection',return_value=stream):
            result=screenshot.capture('192.168.12.141')
        self.assertEqual(stream.commands,[b'screenshot\r\n'])
        self.assertTrue(stream.closed)
        self.assertEqual((result['width'],result['height']),(32,32))
        self.assertTrue(__import__('base64').b64decode(result['png']).startswith(b'\x89PNG\r\n\x1a\n'))

    def test_invalid_frame_metadata_and_short_body_fail_closed(self):
        valid=(b'pitch=0x80 width=0x20 height=0x20 format=0x18280186 '
               b'offsetx=0x0 offsety=0x0 framebuffersize=0x1000 '
               b'sw=0x20 sh=0x20 colorspace=0x0\r\n')
        for header in (valid.replace(b'0x1000',b'0x10000000'),
                       valid.replace(b'0x18280186',b'0x1234'),
                       valid.replace(b'width=0x20',b'width=0x0')):
            with self.subTest(header=header),self.assertRaises(ValueError):
                screenshot.parse_metadata(header)
        stream=Stream(b'201- connected\r\n203- binary response follows\r\n'+valid+b'\x00'*12)
        with patch.object(xbdm.socket,'create_connection',return_value=stream),self.assertRaisesRegex(ValueError,'before the framebuffer'):
            screenshot.capture('192.168.12.141')

    def test_bridge_requires_no_options_and_sanitizes_capture_failure(self):
        bridge=Bridge('unused');bridge.target='192.168.12.141'
        with self.assertRaises(ValueError):bridge.dispatch('console/screenshot',{'path':'Hdd:\\'})
        with patch.object(screenshot,'capture',return_value={'png':'opaque','width':32,'height':32}):
            self.assertEqual(bridge.dispatch('console/screenshot',{})['png'],'opaque')
        with patch.object(screenshot,'capture',side_effect=OSError('private socket detail')):
            with self.assertRaisesRegex(Exception,'screen capture is unavailable') as failure:
                bridge.dispatch('console/screenshot',{})
            self.assertNotIn('private socket detail',str(failure.exception))

