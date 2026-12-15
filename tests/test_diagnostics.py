import json
import subprocess
import unittest
from unittest.mock import patch
from server import Bridge, BULK_PROCESS_TIMEOUT
from diagnostics import BridgeDiagnostic, ERRORS

class Diagnostics(unittest.TestCase):
    def test_stage_errors_are_allowlisted_and_private_output_is_dropped(self):
        for code in ERRORS:
            with self.subTest(code=code):
                p=subprocess.CompletedProcess([],1,json.dumps({'diagnostic':{'code':code,'stage':'com','architecture':'x86','reason':'SECRET','cpu_key':'SECRET'},'private':'SECRET'}).encode('utf-8'),b'SECRET')
                with patch('server.subprocess.run',return_value=p),self.assertRaises(BridgeDiagnostic) as caught:Bridge('unused').adapter('status')
                payload=caught.exception.payload()
                self.assertEqual(payload['diagnostic']['code'],code)
                self.assertNotIn('SECRET',json.dumps(payload))
    def test_hresult_is_strictly_numeric(self):
        self.assertEqual(BridgeDiagnostic('TRANSFER_READ_FAILED',hresult='0x80020005').payload()['diagnostic']['hresult'],'0x80020005')
        for value in ('SECRET', '0x80020005 SECRET', {}, None):
            self.assertIsNone(BridgeDiagnostic('TRANSFER_READ_FAILED',hresult=value).hresult)

    def test_module_phase_is_allowlisted_from_adapter(self):
        p=subprocess.CompletedProcess([],1,b'{"diagnostic":{"code":"MODULE_LOAD_FAILED","stage":"module","architecture":"x86","phase":"module-result","module_status":"0xC0000001","path_mode":"verified-usb-alias","hresult":"0x80131501","private":"SECRET"}}',b'')
        with patch('server.subprocess.run',return_value=p),self.assertRaises(BridgeDiagnostic) as caught:
            Bridge('unused').adapter('plugin-load',path='Test:\\plugin.xex')
        payload=caught.exception.payload()['diagnostic']
        self.assertEqual(payload['phase'],'module-result')
        self.assertEqual(payload['module_status'],'0xC0000001')
        self.assertEqual(payload['path_mode'],'verified-usb-alias')
        self.assertNotIn('SECRET',json.dumps(payload))
        self.assertIsNone(BridgeDiagnostic('MODULE_LOAD_FAILED',phase='SECRET').phase)
        self.assertIsNone(BridgeDiagnostic('MODULE_LOAD_FAILED',phase='module-result',module_status='SECRET').module_status)
        self.assertIsNone(BridgeDiagnostic('MODULE_LOAD_FAILED',path_mode='SECRET').path_mode)

    def test_missing_object_module_status_has_actionable_hint(self):
        issue=BridgeDiagnostic('MODULE_LOAD_FAILED','module','x86','0x80131501','module-result','0xC0000034')
        self.assertIn('Module path mode',issue.hint)
        self.assertEqual(issue.payload()['diagnostic']['module_status'],'0xC0000034')
        aliased=BridgeDiagnostic('MODULE_LOAD_FAILED','module','x86','0x80131501','module-result','0xC0000034','verified-usb-alias')
        self.assertIn('alias matched',aliased.hint)
        other=BridgeDiagnostic('MODULE_LOAD_FAILED','module','x86','0x80131501','module-result','0xC0000001')
        self.assertNotIn('Module path mode',other.hint)
        conflict=BridgeDiagnostic('MODULE_LOAD_FAILED','module','x86','0x80131501','module-result','0xC0000018','verified-usb-alias')
        self.assertEqual(conflict.title,'Module address conflict')
        self.assertIn('Refresh loaded modules',conflict.hint)
        self.assertIn('memory-address conflict',conflict.reason)

    def test_unload_diagnostics_distinguish_reboot_from_late_inventory(self):
        reboot=BridgeDiagnostic('MODULE_UNLOAD_FAILED',phase='module-probe')
        self.assertIn('before unload started',reboot.reason)
        self.assertIn('finish booting',reboot.hint)
        late=BridgeDiagnostic('MODULE_UNLOAD_FAILED',phase='module-inventory',module_status='0x00000000')
        self.assertIn('outcome uncertain',late.title)
        self.assertIn('Do not send another unload',late.hint)
        self.assertEqual(late.payload()['diagnostic']['module_status'],'0x00000000')
        self.assertIsNone(BridgeDiagnostic('MODULE_LOAD_FAILED',phase='module-inventory',module_status='0x00000000').module_status)

    def test_process_failures(self):
        for failure,expected in [(FileNotFoundError('SECRET'),'POWERSHELL_NOT_FOUND'),(PermissionError('SECRET'),'POWERSHELL_START_FAILED'),(subprocess.TimeoutExpired('SECRET',40,output='SECRET'),'ADAPTER_TIMEOUT')]:
            bridge=Bridge('unused')
            with patch('server.subprocess.run',side_effect=failure),self.assertRaises(BridgeDiagnostic) as caught:bridge.adapter('status')
            self.assertEqual(caught.exception.code,expected)
            self.assertNotIn('SECRET',json.dumps(caught.exception.payload()))
            self.assertIsNotNone(bridge.recovery_hold)
            self.assertEqual(bridge.recovery_warm_available,expected=='ADAPTER_TIMEOUT')
    def test_bad_output_and_execution_policy(self):
        for code,out,err,expected in [(0,'[]','','ADAPTER_RESPONSE_INVALID'),(0,'garbled SECRET','','ADAPTER_RESPONSE_INVALID'),(1,'','PSSecurityException SECRET','POWERSHELL_POLICY'),(1,'','SECRET','ADAPTER_PROCESS_FAILED')]:
            with patch('server.subprocess.run',return_value=subprocess.CompletedProcess([],code,out.encode('utf-8'),err.encode('utf-8'))),self.assertRaises(BridgeDiagnostic) as caught:Bridge('unused').adapter('status')
            self.assertEqual(caught.exception.code,expected)

    def test_uncertain_remote_actions_hold_after_lost_reply(self):
        for action in ('launch','launch-ini-apply','launch-ini-save','plugin-load','plugin-unload',
                       'component-load','component-unload','component-force-release',
                       'component-input-stop','component-input-pulse'):
            with self.subTest(action=action):
                bridge=Bridge('unused');bridge.target='demo'
                bridge._adapter=lambda *_args,**_kwargs: (_ for _ in ()).throw(BridgeDiagnostic('ADAPTER_TIMEOUT'))
                with self.assertRaises(BridgeDiagnostic):bridge.adapter(action)
                self.assertEqual(bridge.recovery_hold['code'],'ADAPTER_TIMEOUT')
        bridge=Bridge('unused');bridge.target='demo'
        bridge._adapter=lambda *_args,**_kwargs: (_ for _ in ()).throw(BridgeDiagnostic('ADAPTER_TIMEOUT'))
        with self.assertRaises(BridgeDiagnostic):bridge.adapter('component-probe')
        self.assertIsNone(bridge.recovery_hold)
    def test_default_target_and_success(self):
        with patch('server.subprocess.run',return_value=subprocess.CompletedProcess([],0,b'{"resolved_target":"LivingRoom","drives":["Usb9:\\\\"]}',b'')) as run:
            b=Bridge('powershell.exe');result=b.dispatch('connect',{'target':''})
            self.assertEqual(result['drives'],['Usb9:\\'])
            self.assertEqual(b.target,'LivingRoom')
            self.assertEqual(json.loads(run.call_args.kwargs['input'].decode('ascii'))['target'],'')
            self.assertIn('-ExecutionPolicy',run.call_args.args[0])
    def test_xex_inspection_uses_bulk_file_timeout(self):
        with patch('server.subprocess.run',return_value=subprocess.CompletedProcess([],0,b'{"ok":true}',b'')) as run:
            Bridge('powershell.exe')._adapter('receive',path='Usb0:\\Plugins\\Example.xex',local='inspect.xex')
        self.assertEqual(run.call_args.kwargs['timeout'],BULK_PROCESS_TIMEOUT)
    def test_failed_connect_clears_session_authority(self):
        b=Bridge('unused');b.target='old';b.tickets={'old':{}};b.private_tickets={'old':{}};b.game_inspections={'old':{}}
        with patch.object(b,'adapter',side_effect=BridgeDiagnostic('DEFAULT_CONSOLE_EMPTY')),self.assertRaises(BridgeDiagnostic):b.dispatch('connect',{'target':''})
        self.assertIsNone(b.target);self.assertEqual(b.drives,[]);self.assertEqual(b.tickets,{});self.assertEqual(b.private_tickets,{});self.assertEqual(b.game_inspections,{})
    def test_unknown_diagnostic_fields_do_not_escape(self):
        d=BridgeDiagnostic({'secret':1},{'secret':1},'SECRET').payload()['diagnostic']
        self.assertEqual(d['code'],'ADAPTER_PROCESS_FAILED');self.assertEqual(d['stage'],'startup');self.assertIsNone(d['architecture'])

class DiagnosticHTTP(unittest.TestCase):
    def test_structured_error_reaches_authenticated_browser(self):
        import http.client
        import threading
        from http.server import HTTPServer
        from server import Handler
        server=HTTPServer(('127.0.0.1',0),Handler)
        host='127.0.0.1:'+str(server.server_port)
        server.allowed_hosts={host};server.token='test-token';server.bridge=Bridge('unused')
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            with patch.object(server.bridge,'adapter',side_effect=BridgeDiagnostic('DEFAULT_CONSOLE_EMPTY','default-console','x86')):
                conn=http.client.HTTPConnection('127.0.0.1',server.server_port)
                conn.request('POST','/api/connect','{}',{'Host':host,'Origin':'http://'+host,'Authorization':'Bearer test-token','Content-Type':'application/json'})
                response=conn.getresponse();payload=json.loads(response.read());conn.close()
                self.assertEqual(response.status,502)
                self.assertEqual(payload['diagnostic']['code'],'DEFAULT_CONSOLE_EMPTY')
                self.assertNotIn('test-token',json.dumps(payload))
        finally:server.shutdown();server.server_close();thread.join()

