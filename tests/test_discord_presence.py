import json
import struct
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'bridge'))
from discord_presence import DiscordPresence, _frame, _image, _read, _title
from server import Bridge


class Pipe:
    def __init__(self):
        ready = {'cmd': 'DISPATCH', 'evt': 'READY', 'data': {'user': {'id': 'ignored'}}}
        accepted = {'cmd': 'SET_ACTIVITY', 'evt': None, 'data': None}
        self.input = bytearray(_frame(1, ready) + _frame(1, accepted) + _frame(1, accepted))
        self.writes = []
        self.closed = False

    def read(self, length):
        result = self.input[:length]
        del self.input[:length]
        return bytes(result)

    def write(self, raw):
        self.writes.append(raw)

    def close(self):
        self.closed = True


class DiscordPresenceTests(unittest.TestCase):
    def test_activity_uses_only_a_folder_label(self):
        self.assertEqual(_title({'title_id': '415607E6', 'executable':
                                 r'USB0:\Games\Call of Duty 4 Modern Warfare\default.xex'}),
                         'Call of Duty 4 Modern Warfare')
        self.assertEqual(_title({'title_id': 'FFFE07D1', 'executable': r'HDD:\dash.xex'}),
                         'Xbox 360 Dashboard')
        self.assertEqual(_title({'title_id': 'FFFE07D1', 'executable':
                                 r'\Device\Mass0\Nebulah\Dash\360DashRev38.xex'}), 'Nebulah Dash')
        self.assertEqual(_title({'title_id': '415607E6', 'name': 'Call of Duty 4: Modern Warfare',
                                 'executable': r'USB0:\Games\COD4\default.xex'}), 'Call of Duty 4: Modern Warfare')
        self.assertIsNone(_title({'title_id': None, 'executable': r'HDD:\private\default.xex'}))

    def test_icon_uses_verified_public_title_url_or_fallback(self):
        with patch('discord_presence.urllib.request.urlopen') as open_url:
            response = open_url.return_value.__enter__.return_value
            response.status = 200
            response.headers.get_content_type.return_value = 'image/png'
            self.assertEqual(_image('415607E6', 'nebulah_n'),
                             'https://raw.githubusercontent.com/xenia-manager/x360db/main/titles/415607E6/artwork/icon.png')
            self.assertEqual(open_url.call_args.kwargs['timeout'], 4)
            response.status = 404
            self.assertEqual(_image('415607E6', 'nebulah_n'), 'nebulah_n')
            self.assertEqual(_image('FFFE07D1', 'nebulah_n'), 'nebulah_n')
            self.assertEqual(_image('../private', 'nebulah_n'), 'nebulah_n')

    def test_cached_title_enrichment_exposes_only_name_to_presence(self):
        bridge = Bridge('unused')
        bridge.last_title = {'title_id': '415607E6', 'executable': r'USB0:\Games\COD4\default.xex'}
        class Store:
            def title(self, ident):
                self_ident = ident
                return {'state': 'available', 'title': 'Call of Duty 4: Modern Warfare',
                        'cover': 'private image bytes', 'path': self_ident}
        class Workspace:
            store = Store()
        bridge.workspace = lambda: Workspace()
        self.assertEqual(bridge.discord_title(), {**bridge.last_title,
                          'name': 'Call of Duty 4: Modern Warfare'})

    def test_local_ipc_handshake_update_and_clear(self):
        pipe = Pipe()
        presence = DiscordPresence(pipe_open=lambda *_args, **_kwargs: pipe)
        with patch('discord_presence._image', return_value='https://example.com/icon.png'):
            self.assertTrue(presence.start('123456789012345678', 'nebulah_n',
                                           {'title_id': '415607E6', 'executable':
                                            r'USB0:\Games\COD4\default.xex'})['enabled'])
            deadline = time.monotonic() + 1
            while len(pipe.writes) < 2 and time.monotonic() < deadline:
                time.sleep(.01)
        self.assertEqual(presence.snapshot()['state'], 'active')
        self.assertEqual(struct.unpack('<I', pipe.writes[0][:4])[0], 0)
        activity = _read_bytes(pipe.writes[1])['args']['activity']
        self.assertEqual(activity['details'], 'Playing COD4')
        self.assertEqual(activity['assets']['large_image'], 'https://example.com/icon.png')
        self.assertEqual(activity['buttons'], [
            {'label': 'Website', 'url': 'https://nebulah.app/'},
            {'label': 'Join Discord', 'url': 'https://discord.gg/QCQcXaz6RU'}])
        self.assertNotIn('USB0:', json.dumps(activity))
        self.assertEqual(presence.stop()['state'], 'disabled')
        self.assertIsNone(_read_bytes(pipe.writes[-1])['args']['activity'])
        self.assertTrue(pipe.closed)

    def test_invalid_configuration_never_opens_discord(self):
        presence = DiscordPresence(pipe_open=lambda *_args, **_kwargs: self.fail('pipe opened'))
        with self.assertRaises(ValueError):
            presence.start('invalid', 'nebulah_n', {})
        with self.assertRaises(ValueError):
            presence.start('123456789012345678', '../image', {})
        self.assertFalse(presence.snapshot()['enabled'])


def _read_bytes(raw):
    class Reader:
        def __init__(self):self.raw = bytearray(raw)
        def read(self, length):
            result = self.raw[:length]
            del self.raw[:length]
            return bytes(result)
    return _read(Reader())[1]


if __name__ == '__main__':
    unittest.main()

