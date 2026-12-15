"""Closed browser sockets must not be mislabeled as adapter failures or replayed."""
import io,json,sys,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'bridge'))
from server import Handler, _terminal_last

class FailingWriter:
    def __init__(self,error,at):self.error=error;self.at=at;self.calls=0
    def write(self,data):
        self.calls+=1
        if self.calls==self.at:raise self.error
        return len(data)

class DisconnectTests(unittest.TestCase):
    def handler(self,path='/api/status'):
        h=Handler.__new__(Handler);h.path=path;h.request_version='HTTP/1.1';h.command='POST';h.requestline='POST /api/status HTTP/1.1';h.close_connection=False
        h.server=SimpleNamespace(token='test-token',allowed_hosts={'localhost:8765'},server_address=('127.0.0.1',8765),bridge=SimpleNamespace(dispatch=Mock(return_value={'ok':True})))
        h.client_address=('127.0.0.1',4242)
        h.headers={'Host':'localhost:8765','Origin':'http://localhost:8765','Authorization':'Bearer test-token','Content-Type':'application/json','Content-Length':'2'}
        h.rfile=io.BytesIO(b'{}');h.wfile=io.BytesIO();return h
    def test_post_disconnect_during_headers_or_body_never_replies_twice(self):
        for exception in (ConnectionAbortedError(10053,'aborted'),ConnectionResetError(),BrokenPipeError(),TimeoutError()):
            for at in (1,2):
                with self.subTest(exception=type(exception).__name__,at=at):
                    _terminal_last.clear()
                    h=self.handler('/api/launch');h.wfile=FailingWriter(exception,at)
                    with patch('builtins.print') as log:h.do_POST()
                    h.server.bridge.dispatch.assert_called_once_with('launch',{})
                    self.assertEqual(h.wfile.calls,at);self.assertTrue(h.close_connection)
                    self.assertIn('http=200',log.call_args.args[0]);self.assertNotIn('test-token',str(log.call_args))
    def test_static_asset_disconnect_is_handled(self):
        h=self.handler('/app.js');h.command='GET';h.wfile=FailingWriter(ConnectionAbortedError(10053,'aborted'),2)
        with patch('builtins.print'):h.do_GET()
        self.assertTrue(h.close_connection);h.server.bridge.dispatch.assert_not_called()

    def test_missing_static_asset_returns_safe_503(self):
        h=self.handler('/app.js');h.command='GET'
        with patch('server.Path.read_bytes', side_effect=OSError('fixture')):
            h.do_GET()
        self.assertIn(b'503 Service Unavailable',h.wfile.getvalue())
        self.assertNotIn(b'fixture',h.wfile.getvalue())
    def test_adapter_error_still_returns_502_when_socket_works(self):
        h=self.handler();h.server.bridge.dispatch.side_effect=RuntimeError('internal detail')
        h.do_POST();raw=h.wfile.getvalue();self.assertIn(b'502 Bad Gateway',raw);self.assertNotIn(b'internal detail',raw)
    def test_disconnect_during_error_response_does_not_escape(self):
        h=self.handler();h.server.bridge.dispatch.side_effect=ValueError('bad request');h.wfile=FailingWriter(BrokenPipeError(),1)
        with patch('builtins.print') as log:h.do_POST()
        self.assertIn('http=400',log.call_args.args[0]);self.assertEqual(h.wfile.calls,1)
    def test_incomplete_or_disconnected_body_does_not_dispatch(self):
        for stream in (io.BytesIO(b'{'),Mock(read=Mock(side_effect=ConnectionAbortedError(10053,'aborted')))):
            h=self.handler();h.rfile=stream
            with patch('builtins.print'):h.do_POST()
            h.server.bridge.dispatch.assert_not_called();self.assertEqual(h.wfile.getvalue(),b'');self.assertTrue(h.close_connection)
    def test_unrelated_serialization_error_returns_safe_response(self):
        h=self.handler()
        h.reply(200,{'unsupported':object()})
        self.assertIn(b'500 Internal Server Error',h.wfile.getvalue())
        self.assertNotIn(b'object at',h.wfile.getvalue())

    def test_cookie_session_survives_refresh_then_logout_blocks_dispatch(self):
        h=self.handler('/api/connect');h.do_POST()
        response=h.wfile.getvalue().decode()
        cookie=next(line.split(': ',1)[1].split(';',1)[0] for line in response.split('\r\n') if line.startswith('Set-Cookie:'))
        self.assertIn('HttpOnly',response)
        resumed=self.handler('/api/session/resume');resumed.server=h.server
        resumed.headers['Authorization']='Bearer ';resumed.headers['Cookie']=cookie
        resumed.do_POST();self.assertIn(b'200 OK',resumed.wfile.getvalue())
        sessions=h.server.browser_sessions
        sessions.logout(next(iter(sessions.sessions)))
        revoked=self.handler('/api/launch');revoked.server=h.server
        revoked.headers['Authorization']='Bearer ';revoked.headers['Cookie']=cookie
        h.server.bridge.dispatch.reset_mock();revoked.do_POST()
        self.assertIn(b'401 Unauthorized',revoked.wfile.getvalue());h.server.bridge.dispatch.assert_not_called()

    def test_logout_revokes_only_browser_session(self):
        from browser_sessions import BrowserSessions
        h=self.handler('/api/session/logout');h.server.browser_sessions=BrowserSessions()
        key=h.server.browser_sessions.create();h.headers['Authorization']='Bearer '
        h.headers['Cookie']='nebulah_session='+key;h.do_POST()
        self.assertNotIn(key,h.server.browser_sessions.sessions)
        h.server.bridge.dispatch.assert_not_called()
        self.assertIn(b'Max-Age=0',h.wfile.getvalue())

