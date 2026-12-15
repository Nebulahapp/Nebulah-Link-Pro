"""Startup and phone pairing do not expose the bridge token."""
import http.client
import io
import json
import sys
import tempfile
import threading
import time
import unittest
from http.server import HTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'bridge'))
from browser_sessions import BrowserSessions
from server import Handler


class StartupPairing(unittest.TestCase):
    def server(self):
        return SimpleNamespace(allowed_hosts={'localhost:8765'}, server_address=('127.0.0.1',8765),
                               token='manual-token', launch_ticket={'key':'once','expires':time.monotonic()+120},
                               bridge=Mock(), browser_sessions=BrowserSessions(), phone_host=False)

    def request(self, server, path='/api/session/pair', auth='Bearer once', cookie='',
                origin='http://localhost:8765', client='127.0.0.1', body=None):
        h=object.__new__(Handler);h.server=server;h.path=path;h.client_address=(client,4242)
        data=json.dumps(body if body is not None else {}).encode()
        h.headers={'Host':origin.removeprefix('http://') if origin.startswith('http://') else 'localhost:8765',
                   'Origin':origin,'Authorization':auth,'Content-Type':'application/json',
                   'Content-Length':str(len(data)),'Cookie':cookie}
        h.rfile=io.BytesIO(data);h.reply=Mock();h.do_POST();return h

    def lan_server(self):
        s=self.server();s.phone_host=True;s.allowed_hosts={'192.168.12.158:8765'}
        s.server_address=('192.168.12.158',8765);s.bridge.target='Default';s.bridge.recovery_hold=None
        s.bridge.dispatch.return_value={'drives':[]};return s

    def lan_request(self, server, **kwargs):
        return self.request(server,origin='http://192.168.12.158:8765',**kwargs)

    def test_ticket_pairs_once_without_console_calls_or_returning_token(self):
        s=self.server();h=self.request(s)
        self.assertEqual(h.reply.call_args.args,(200,{'awaiting_console':True}))
        self.assertIn('HttpOnly',h.session_cookie);s.bridge.dispatch.assert_not_called()
        self.assertEqual(self.request(s).reply.call_args.args[0],401)

    def test_local_pc_pairs_without_token_but_lan_phone_cannot(self):
        s=self.lan_server()
        pc=self.lan_request(s,path='/api/session/local-pair',auth='',client='192.168.12.158')
        self.assertEqual(pc.reply.call_args.args,(200,{'awaiting_console':True}))
        self.assertIn('HttpOnly',pc.session_cookie)
        self.assertEqual(self.lan_request(s,path='/api/browse',auth='',
                         cookie=pc.session_cookie.split(';',1)[0]).reply.call_args.args[0],409)
        self.assertEqual(self.lan_request(s,path='/api/session/local-pair',auth='',
                         client='192.168.12.140').reply.call_args.args[0],401)
        self.assertEqual(self.lan_request(s,path='/api/session/local-pair',auth='',
                         client='192.168.12.158',body={'target':'other'}).reply.call_args.args[0],403)
        s.bridge.dispatch.assert_not_called()

    def test_wrong_origin_and_expired_ticket_do_not_pair(self):
        s=self.server();h=self.request(s,origin='http://evil.example')
        self.assertEqual(h.reply.call_args.args[0],403);self.assertIsNotNone(s.launch_ticket)
        s.launch_ticket['expires']=0
        self.assertEqual(self.request(s).reply.call_args.args[0],401)

    def test_waiting_resume_never_contacts_console_or_authorizes_storage(self):
        s=self.server();key=s.browser_sessions.create(waiting=True);cookie='nebulah_session='+key
        with patch('browser_sessions.time.monotonic',return_value=86400):
            self.assertEqual(self.request(s,path='/api/session/resume',auth='',cookie=cookie).reply.call_args.args,
                             (200,{'awaiting_console':True}))
        self.assertEqual(self.request(s,path='/api/browse',auth='',cookie=cookie).reply.call_args.args[0],409)
        s.bridge.dispatch.assert_not_called()

    def test_pc_creates_reusable_pin_phone_pairs_without_console_connect(self):
        s=self.lan_server();pc=s.browser_sessions.create();cookie='nebulah_session='+pc
        issued=self.lan_request(s,path='/api/session/phone-pin',auth='',cookie=cookie)
        self.assertEqual(issued.reply.call_args.args[0],200)
        pin=issued.reply.call_args.args[1]['pin'];self.assertRegex(pin,r'^[0-9]{6}$')
        self.assertEqual(issued.reply.call_args.args[1]['url'],'http://192.168.12.158:8765/')
        self.assertEqual(self.lan_request(s,path='/api/session/phone-pin',auth='',cookie=cookie).reply.call_args.args[1]['pin'],pin)
        phone=self.lan_request(s,path='/api/session/phone-pair',auth='',client='192.168.12.140',body={'pin':pin})
        self.assertEqual(phone.reply.call_args.args[0],200)
        self.assertEqual(phone.reply.call_args.args[1]['status'],{'drives':[]})
        self.assertIn('HttpOnly',phone.session_cookie)
        self.assertIn('Max-Age=31536000',phone.session_cookie)
        self.assertNotEqual(phone.session_cookie,issued.session_cookie)
        again=self.lan_request(s,path='/api/session/phone-pair',auth='',client='192.168.12.140',
                               cookie=phone.session_cookie.split(';',1)[0],body={'pin':pin})
        self.assertEqual(again.reply.call_args.args[0],200)
        self.assertEqual(again.session_cookie,phone.session_cookie)
        self.assertEqual(len(s.browser_sessions.sessions),2)
        self.assertEqual(s.bridge.dispatch.call_count,2)

    def test_phone_session_cannot_request_console_data_or_writes(self):
        s=self.lan_server();phone=s.browser_sessions.create();cookie='nebulah_session='+phone
        s.bridge.dispatch.reset_mock()
        for action in ('browse','files/download','console/screenshot','cpu-key/prepare',
                       'profiles/list','console/launch-ini','transfer/start','console/notify'):
            with self.subTest(action=action):
                reply=self.lan_request(s,path='/api/'+action,auth='',cookie=cookie,client='192.168.12.140')
                self.assertEqual(reply.reply.call_args.args[0],403)
        s.bridge.dispatch.assert_not_called()

    def test_loopback_pc_page_shows_lan_phone_url(self):
        s=self.server();s.phone_host=True;s.phone_url='http://192.168.12.158:8765/'
        s.bridge.target='Default';s.bridge.recovery_hold=None
        session=s.browser_sessions.create();cookie='nebulah_session='+session
        issued=self.request(s,path='/api/session/phone-pin',auth='',cookie=cookie)
        self.assertEqual(issued.reply.call_args.args[0],200)
        self.assertEqual(issued.reply.call_args.args[1]['url'],s.phone_url)

    def test_remote_cannot_create_pin_and_bad_pin_is_throttled(self):
        s=self.lan_server();pc=s.browser_sessions.create();cookie='nebulah_session='+pc
        self.assertEqual(self.lan_request(s,path='/api/status',auth='Bearer manual-token',
                                          client='192.168.12.140').reply.call_args.args[0],401)
        self.assertEqual(self.lan_request(s,path='/api/session/phone-pin',auth='',cookie=cookie,
                                          client='192.168.12.140').reply.call_args.args[0],403)
        pin=self.lan_request(s,path='/api/session/phone-pin',auth='',cookie=cookie).reply.call_args.args[1]['pin']
        for _ in range(5):
            self.assertEqual(self.lan_request(s,path='/api/session/phone-pair',auth='',client='192.168.12.140',
                                              body={'pin':'x'+pin}).reply.call_args.args[0],401)
        self.assertEqual(self.lan_request(s,path='/api/session/phone-pair',auth='',client='192.168.12.140',
                                          body={'pin':pin}).reply.call_args.args[0],429)
        s.bridge.dispatch.assert_not_called()

    def test_pin_rejects_wrong_origin_missing_console_and_bridge_restart(self):
        s=self.lan_server();pc=s.browser_sessions.create()
        pin=self.lan_request(s,path='/api/session/phone-pin',auth='',cookie='nebulah_session='+pc).reply.call_args.args[1]['pin']
        self.assertEqual(self.request(s,path='/api/session/phone-pair',auth='',client='192.168.12.140',
                                      origin='http://evil.example',body={'pin':pin}).reply.call_args.args[0],403)
        s.bridge.target=None
        self.assertEqual(self.lan_request(s,path='/api/session/phone-pair',auth='',client='192.168.12.140',
                                          body={'pin':pin}).reply.call_args.args[0],401)
        s.bridge.target='Default';s.browser_sessions=BrowserSessions()
        self.assertEqual(self.lan_request(s,path='/api/session/phone-pair',auth='',client='192.168.12.140',
                                          body={'pin':pin}).reply.call_args.args[0],401)

    def test_pc_and_phone_sessions_survive_idle_and_reconnect(self):
        s=self.lan_server();pc=s.browser_sessions.create();cookie='nebulah_session='+pc
        pin=self.lan_request(s,path='/api/session/phone-pin',auth='',cookie=cookie).reply.call_args.args[1]['pin']
        phone=self.lan_request(s,path='/api/session/phone-pair',auth='',client='192.168.12.140',body={'pin':pin})
        phone_cookie=phone.session_cookie.split(';',1)[0]
        with patch('browser_sessions.time.monotonic',return_value=time.monotonic()+86400):
            self.assertEqual(self.lan_request(s,path='/api/session/resume',auth='',cookie=cookie).reply.call_args.args[0],200)
            self.assertEqual(self.lan_request(s,path='/api/session/resume',auth='',cookie=phone_cookie).reply.call_args.args[0],200)
            self.assertEqual(self.lan_request(s,path='/api/connect',auth='',cookie=cookie).reply.call_args.args[0],200)
        self.assertEqual(self.lan_request(s,path='/api/session/logout',auth='',cookie=cookie).reply.call_args.args[0],200)
        self.assertEqual(self.lan_request(s,path='/api/session/resume',auth='',cookie=cookie).reply.call_args.args[0],401)
        self.assertEqual(self.lan_request(s,path='/api/session/resume',auth='',cookie=phone_cookie).reply.call_args.args[0],200)

    def test_phone_session_waits_for_same_console_after_bridge_restart(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'handoff.json'
            prior=BrowserSessions();phone=prior.create();prior.save_handoff(path,'192.168.12.141')
            s=self.lan_server();s.browser_sessions=BrowserSessions.load_handoff(path)
            cookie='nebulah_session='+phone
            s.bridge.target=None
            pending=self.lan_request(s,path='/api/session/resume',auth='',cookie=cookie)
            self.assertEqual(pending.reply.call_args.args[0],503)
            self.assertTrue(pending.reply.call_args.args[1]['reconnecting'])
            s.bridge.dispatch.assert_not_called()
            s.bridge.target='192.168.12.142'
            self.assertEqual(self.lan_request(s,path='/api/session/resume',auth='',cookie=cookie).reply.call_args.args[0],401)
            s.bridge.target='192.168.12.141'
            self.assertEqual(self.lan_request(s,path='/api/session/resume',auth='',cookie=cookie).reply.call_args.args[0],200)
            self.assertEqual(s.browser_sessions.lookup(cookie),phone)

    def test_http_phone_pin_roundtrip(self):
        server=HTTPServer(('127.0.0.1',0),Handler);host='127.0.0.1:'+str(server.server_port)
        server.allowed_hosts={host};server.phone_host=True;server.token='fixture-only'
        server.bridge=SimpleNamespace(target='Default',recovery_hold=None,dispatch=Mock(return_value={'drives':[]}))
        server.browser_sessions=BrowserSessions();pc=server.browser_sessions.create()
        worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
        def post(path,body=None,cookie=''):
            connection=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=3)
            connection.request('POST',path,json.dumps(body or {}),{'Host':host,'Origin':'http://'+host,
                               'Content-Type':'application/json','Cookie':cookie})
            response=connection.getresponse();result=(response.status,json.loads(response.read()),response.getheader('Set-Cookie'))
            connection.close();return result
        try:
            status,issued,_=post('/api/session/phone-pin',cookie='nebulah_session='+pc)
            self.assertEqual(status,200)
            status,joined,cookie=post('/api/session/phone-pair',{'pin':issued['pin']})
            self.assertEqual(status,200);self.assertEqual(joined['status'],{'drives':[]})
            self.assertIn('HttpOnly',cookie)
            self.assertIn('Max-Age=31536000',cookie)
            self.assertEqual(post('/api/session/resume',cookie=cookie.split(';',1)[0])[0],200)
        finally:
            server.shutdown();worker.join(3);server.server_close()

