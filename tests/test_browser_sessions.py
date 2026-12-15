import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from browser_sessions import BrowserSessions

class Sessions(unittest.TestCase):
    def test_browser_session_lasts_until_logout_or_bridge_restart(self):
        s=BrowserSessions()
        key=s.create()
        header='nebulah_session='+key
        with patch('browser_sessions.time.monotonic',return_value=86400):self.assertEqual(s.lookup(header),key)
        self.assertIsNone(BrowserSessions().lookup('nebulah_session='+key))
        s.logout(key)
        self.assertIsNone(s.lookup(header))
        self.assertIn('HttpOnly',s.cookie(key));self.assertIn('SameSite=Strict',s.cookie(key))
        self.assertIn('Max-Age=31536000',s.cookie(key))
        self.assertIn('Max-Age=0',s.cookie(''))

    def test_waiting_session_stays_waiting_until_activation(self):
        s=BrowserSessions();key=s.create(waiting=True)
        with patch('browser_sessions.time.monotonic',return_value=86400):
            self.assertEqual(s.lookup('nebulah_session='+key),key)
            self.assertIn(key,s.waiting)
        s.activate(key);self.assertNotIn(key,s.waiting)

    def test_phone_pin_is_six_digits_and_attempts_are_limited(self):
        s=BrowserSessions();ready_pin=s.phone_pin;pc=s.create();pin=s.issue_phone_pin('Default',pc)
        self.assertEqual(pin,ready_pin)
        self.assertRegex(pin,r'^[0-9]{6}$')
        self.assertEqual(s.issue_phone_pin('Other',pc),pin)
        self.assertEqual(s.check_phone_pin(pin,'Default','phone-a'),'valid')
        with patch('browser_sessions.time.monotonic',return_value=100):
            for _ in range(5):self.assertEqual(s.check_phone_pin('00000x','Default','phone-b'),'invalid')
            self.assertEqual(s.check_phone_pin(pin,'Default','phone-b'),'locked')
        with patch('browser_sessions.time.monotonic',return_value=1000):
            self.assertEqual(s.check_phone_pin(pin,'Default','phone-b'),'valid')
        self.assertEqual(s.check_phone_pin(pin,None,'phone-c'),'invalid')

    def test_same_console_cookie_survives_brief_bridge_restart_without_storing_token(self):
        with tempfile.TemporaryDirectory() as folder, patch('browser_sessions.time.time',return_value=1000):
            path=Path(folder)/'handoff.json'
            old=BrowserSessions();phone=old.create();old.create(waiting=True)
            self.assertTrue(old.save_handoff(path,'192.168.12.141'))
            self.assertNotIn(phone,path.read_text(encoding='utf-8'))
            restarted=BrowserSessions.load_handoff(path)
            self.assertFalse(path.exists())
            cookie='nebulah_session='+phone
            self.assertEqual(restarted.recover(cookie,None),'pending')
            self.assertEqual(restarted.recover(cookie,'192.168.12.142'),'wrong-target')
            self.assertIsNone(restarted.lookup(cookie))
            self.assertEqual(restarted.recover(cookie,'192.168.12.141'),'restored')
            self.assertEqual(restarted.lookup(cookie),phone)
            restarted.logout(phone)
            self.assertIsNone(restarted.lookup(cookie))

    def test_restart_handoff_expires_and_missing_explicit_target_never_persists(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'handoff.json';old=BrowserSessions();phone=old.create()
            self.assertFalse(old.save_handoff(path,''))
            self.assertFalse(old.save_handoff(path,'Default'))
            with patch('browser_sessions.time.time',return_value=1000):
                self.assertTrue(old.save_handoff(path,'192.168.12.141'))
            with patch('browser_sessions.time.time',return_value=1181):
                restarted=BrowserSessions.load_handoff(path)
                self.assertIsNone(restarted.recover('nebulah_session='+phone,'192.168.12.141'))

