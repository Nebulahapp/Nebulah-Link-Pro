"""Synthetic socket tests; no console module or vendor viewer is executed."""
import http.client
import base64
import json
import socket
import struct
import sys
import threading
import time
import unittest
from http.server import HTTPServer
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'bridge'))
from stream360.receiver import Stream360Receiver,HEADER,MAGIC,INITIAL_CONTROL,MAX_BROWSER_JPEG,MAX_BROWSER_AUDIO
from server import Bridge,Handler


def packet(codec,payload=b'',width=0,height=0,quality=0):
    return HEADER.pack(MAGIC,codec,0,width,height,quality,len(payload),1,0,0)+payload


class ReceiverTests(unittest.TestCase):
    def setUp(self):
        self.receiver=Stream360Receiver()
        self.receiver.start('127.0.0.1',bind_host='127.0.0.1',port=0)
        self.addCleanup(lambda:self.receiver.stop(force=True))

    def connect(self):
        client=socket.create_connection(('127.0.0.1',self.receiver.status()['port']),timeout=2)
        client.settimeout(2)
        self.addCleanup(client.close)
        self.assertEqual(client.recv(len(INITIAL_CONTROL)),INITIAL_CONTROL)
        return client

    def wait_for(self,predicate):
        deadline=time.monotonic()+2
        while time.monotonic()<deadline:
            state=self.receiver.status()
            if predicate(state):return state
            time.sleep(.01)
        self.fail('Receiver did not reach expected state: '+str(self.receiver.status()))

    def test_connect_counts_valid_packets_and_requires_safe_unload(self):
        client=self.connect()
        client.sendall(packet(0,b'AV_STREAM_V38_CONNECTED'))
        client.sendall(packet(1,b'\xff\xd8data\xff\xd9',640,480,60))
        client.sendall(packet(3,b'\0'*8,2,16,48000))
        self.wait_for(lambda s:s['video_frames']==1 and s['audio_packets']==1)
        sequence,jpeg,codec=self.receiver.frame(0)
        self.assertEqual((jpeg,codec),(b'\xff\xd8data\xff\xd9','jpeg'))
        self.assertEqual(self.receiver.frame(sequence),(sequence,None,'jpeg'))
        with self.assertRaisesRegex(ValueError,'SAFE_TO_UNLOAD'):self.receiver.stop()
        self.assertTrue(self.receiver.prepare_unload()['preparing_unload'])
        self.assertEqual(client.recv(1),b'X')
        client.sendall(packet(0,b'SAFE_TO_UNLOAD'))
        self.wait_for(lambda s:s['safe_to_unload'])
        self.assertEqual(self.receiver.stop()['state'],'stopped')
        self.assertFalse(self.receiver.status()['safe_to_unload'])
        self.assertFalse(self.receiver.status()['preparing_unload'])
        self.assertIsNone(self.receiver.frame(0)[1])

    def test_invalid_packet_is_rejected_and_listener_remains_available(self):
        client=self.connect()
        client.sendall(HEADER.pack(0,1,0,640,480,60,0,1,0,0))
        self.wait_for(lambda s:s['last_error']=='invalid-packet' and s['state']=='listening')
        second=self.connect()
        second.sendall(packet(1,b'\xff\xd8ok\xff\xd9',320,240,60))
        self.wait_for(lambda s:s['video_frames']==1)

    def test_safe_unload_survives_expected_disconnect_until_stop(self):
        client=self.connect()
        self.receiver.prepare_unload()
        self.assertEqual(client.recv(1),b'X')
        client.sendall(packet(0,b'SAFE_TO_UNLOAD'))
        self.wait_for(lambda s:s['safe_to_unload'])
        client.close()
        self.wait_for(lambda s:s['state']=='listening')
        self.assertTrue(self.receiver.status()['safe_to_unload'])
        self.assertIsNone(self.receiver.status()['last_error'])
        second=self.connect()
        self.wait_for(lambda s:s['connected'])
        self.assertFalse(self.receiver.status()['safe_to_unload'])
        second.close()
        self.wait_for(lambda s:s['state']=='listening')
        self.assertEqual(self.receiver.stop()['state'],'stopped')
        self.assertFalse(self.receiver.status()['safe_to_unload'])

    def test_unexpected_peer_is_not_accepted(self):
        self.receiver.stop(force=True)
        self.receiver.start('192.168.1.2',bind_host='127.0.0.1',port=0)
        client=socket.create_connection(('127.0.0.1',self.receiver.status()['port']),timeout=2)
        client.close()
        time.sleep(.05)
        self.assertEqual(self.receiver.status()['state'],'listening')
        self.assertEqual(self.receiver.status()['video_frames'],0)

    def test_second_receiver_cannot_share_listener_port(self):
        second=Stream360Receiver()
        with self.assertRaisesRegex(ValueError,'Could not open Stream360 TCP port'):
            second.start('127.0.0.1',bind_host='127.0.0.1',port=self.receiver.status()['port'])
        self.assertEqual(self.receiver.status()['state'],'listening')

    def test_listening_duration_resets_after_connection(self):
        self.receiver.listening_since=time.monotonic()-21
        self.assertGreaterEqual(self.receiver.status()['waiting_seconds'],20)
        client=self.connect()
        self.assertEqual(self.receiver.status()['waiting_seconds'],0)
        client.close()
        self.wait_for(lambda state:state['state']=='listening')
        self.assertLess(self.receiver.status()['waiting_seconds'],20)

    def test_large_jpeg_is_counted_without_browser_retention(self):
        client=self.connect()
        payload=b'\xff\xd8'+b'0'*(MAX_BROWSER_JPEG-2)+b'\xff\xd9'
        client.sendall(packet(1,payload,640,480,60))
        state=self.wait_for(lambda s:s['video_frames']==1)
        self.assertEqual(state['video_codec'],'jpeg')
        self.assertFalse(state['browser_frame_available'])
        self.assertIsNone(self.receiver.frame(0)[1])

    def test_audio_is_opt_in_bounded_and_cleared_on_disable(self):
        client=self.connect()
        pcm=b'\x00\x40\x00\xc0'*8
        client.sendall(packet(3,pcm,2,16,48000))
        self.wait_for(lambda s:s['audio_packets']==1)
        self.assertEqual(self.receiver.audio(0)[1],[])
        self.assertTrue(self.receiver.set_audio(True)['audio_enabled'])
        self.assertEqual(client.recv(1),b'J')
        client.sendall(packet(3,pcm,2,16,48000))
        self.wait_for(lambda s:s['audio_packets']==2)
        sequence,packets=self.receiver.audio(0)
        self.assertEqual(packets,[(sequence,48000,16,pcm)])
        self.assertEqual(self.receiver.audio(sequence)[1],[])
        client.sendall(packet(3,b'\0'*(MAX_BROWSER_AUDIO+4),2,16,48000))
        self.wait_for(lambda s:s['audio_packets']==3)
        self.assertEqual(self.receiver.audio(sequence)[1],[])
        self.assertFalse(self.receiver.set_audio(False)['audio_enabled'])
        self.assertEqual(client.recv(1),b'K')
        self.assertEqual(self.receiver.audio(0)[1],[])

    def test_audio_enabled_before_connection_changes_initial_control(self):
        self.receiver.set_audio(True)
        client=socket.create_connection(('127.0.0.1',self.receiver.status()['port']),timeout=2)
        self.addCleanup(client.close)
        self.assertEqual(client.recv(len(INITIAL_CONTROL)),INITIAL_CONTROL.replace(b'K',b'J'))


class BridgeRoutes(unittest.TestCase):
    def test_start_requires_connected_console_and_private_peer(self):
        bridge=Bridge('unused')
        with self.assertRaises(ValueError):bridge.dispatch('stream360/start',{'console_ip':'192.168.1.2'})
        bridge.target='ConsoleA'
        for value in ('127.0.0.1','8.8.8.8','bad',None):
            with self.subTest(value=value),self.assertRaisesRegex(ValueError,'private console LAN'):
                bridge.dispatch('stream360/start',{'console_ip':value})
        self.assertIsNone(bridge.stream360)
        with patch.object(Stream360Receiver,'start',return_value={'state':'listening'}) as start:
            self.assertEqual(bridge.dispatch('stream360/start',{'console_ip':'192.168.1.2'}),{'state':'listening'})
        start.assert_called_once_with('192.168.1.2')
        self.assertEqual(bridge.dispatch('stream360/status',{})['state'],'stopped')

    def test_status_exposes_uncertain_unload_hold(self):
        bridge=Bridge('unused')
        bridge.plugin_unload_uncertain.add('xbox360stream.xex')
        self.assertTrue(bridge.dispatch('stream360/status',{})['unload_uncertain'])

    def test_unknown_options_and_operations_are_rejected(self):
        bridge=Bridge('unused');bridge.target='ConsoleA'
        for action,data in (('stream360/status',{'extra':1}),('stream360/unknown',{})):
            with self.subTest(action=action),self.assertRaises(ValueError):bridge.dispatch(action,data)

    def test_receiver_can_be_stopped_after_neighborhood_target_is_lost(self):
        bridge=Bridge('unused')
        bridge.stream360=Stream360Receiver()
        bridge.stream360.start('127.0.0.1',bind_host='127.0.0.1',port=0)
        self.addCleanup(lambda:bridge.stream360.stop(force=True))
        self.assertEqual(bridge.dispatch('stream360/status',{})['state'],'listening')
        self.assertEqual(bridge.dispatch('stream360/stop',{})['state'],'stopped')

    def test_stream_ip_matches_literal_neighborhood_target(self):
        bridge=Bridge('unused');bridge.target='192.168.12.141'
        with self.assertRaisesRegex(ValueError,'must match'):
            bridge.dispatch('stream360/start',{'console_ip':'192.168.12.142'})
        self.assertIsNone(bridge.stream360)

    def test_frame_route_returns_new_jpeg_once(self):
        bridge=Bridge('unused');bridge.target='ConsoleA'
        receiver=Stream360Receiver();bridge.stream360=receiver
        receiver.start('127.0.0.1',bind_host='127.0.0.1',port=0)
        self.addCleanup(lambda:receiver.stop(force=True))
        client=socket.create_connection(('127.0.0.1',receiver.status()['port']),timeout=2)
        self.addCleanup(client.close)
        self.assertEqual(client.recv(len(INITIAL_CONTROL)),INITIAL_CONTROL)
        client.sendall(packet(1,b'\xff\xd8frame\xff\xd9',320,240,60))
        deadline=time.monotonic()+2
        while receiver.status()['video_frames']==0 and time.monotonic()<deadline:time.sleep(.01)
        frame=bridge.dispatch('stream360/frame',{'after':0})
        self.assertEqual(base64.b64decode(frame['jpeg']),b'\xff\xd8frame\xff\xd9')
        self.assertEqual(frame['codec'],'jpeg')
        self.assertIsNone(bridge.dispatch('stream360/frame',{'after':frame['sequence']})['jpeg'])
        with self.assertRaises(ValueError):bridge.dispatch('stream360/frame',{'after':-1})

    def test_audio_route_returns_only_paired_pcm_packets(self):
        bridge=Bridge('unused');bridge.target='ConsoleA'
        receiver=Stream360Receiver();bridge.stream360=receiver
        receiver.start('127.0.0.1',bind_host='127.0.0.1',port=0)
        self.addCleanup(lambda:receiver.stop(force=True))
        bridge.dispatch('stream360/audio-enable',{'enabled':True})
        client=socket.create_connection(('127.0.0.1',receiver.status()['port']),timeout=2)
        self.addCleanup(client.close)
        self.assertEqual(client.recv(len(INITIAL_CONTROL)),INITIAL_CONTROL.replace(b'K',b'J'))
        pcm=b'\x00\x40\x00\xc0'*8
        client.sendall(packet(3,pcm,2,16,48000))
        deadline=time.monotonic()+2
        while receiver.status()['audio_packets']==0 and time.monotonic()<deadline:time.sleep(.01)
        audio=bridge.dispatch('stream360/audio',{'after':0})
        self.assertEqual(base64.b64decode(audio['packets'][0]['pcm']),pcm)
        self.assertEqual((audio['packets'][0]['rate'],audio['packets'][0]['bits']),(48000,16))
        self.assertEqual(bridge.dispatch('stream360/audio',{'after':audio['sequence']})['packets'],[])
        with self.assertRaises(ValueError):bridge.dispatch('stream360/audio',{'after':-1})

    def test_http_stream_status_uses_existing_pairing_gate(self):
        bridge=Bridge('unused');bridge.target='ConsoleA'
        server=HTTPServer(('127.0.0.1',0),Handler)
        host='127.0.0.1:'+str(server.server_port)
        server.allowed_hosts={host};server.token='test-token';server.bridge=bridge
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        def request(auth,action='stream360/status',payload=None):
            client=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=2)
            try:
                client.request('POST','/api/'+action,json.dumps(payload or {}),{'Host':host,'Origin':'http://'+host,
                              'Authorization':auth,'Content-Type':'application/json'})
                response=client.getresponse()
                return response.status,json.loads(response.read())
            finally:client.close()
        try:
            self.assertEqual(request('Bearer wrong')[0],401)
            status,body=request('Bearer test-token')
            self.assertEqual(status,200)
            self.assertEqual(body['state'],'stopped')
            self.assertFalse(body['connected'])
            self.assertEqual(request('Bearer wrong','stream360/frame',{'after':0})[0],401)
            self.assertEqual(request('Bearer wrong','stream360/audio',{'after':0})[0],401)
            status,body=request('Bearer test-token','stream360/frame',{'after':0})
            self.assertEqual(status,200)
            self.assertIsNone(body['jpeg'])
            status,body=request('Bearer test-token','stream360/audio',{'after':0})
            self.assertEqual((status,body['packets']),(200,[]))
        finally:
            server.shutdown();server.server_close();thread.join()

