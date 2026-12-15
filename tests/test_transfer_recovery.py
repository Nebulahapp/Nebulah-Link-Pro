"""Host fault injection only; no Windows COM or console is contacted."""
import base64
import hashlib
import http.client
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'bridge'))
from server import Bridge, Handler, HTTPServer, BULK_PROCESS_TIMEOUT
from companion import Companion, TransferFailure
from diagnostics import BridgeDiagnostic

class TransferRecovery(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.bridge=Bridge('fixture');self.bridge.target='fixture';self.bridge.drives=['Usb3:\\']
        self.companion=Companion(self.bridge,Path(self.tmp.name)/'workspace.db')
        self.bridge.companion=self.companion;self.addCleanup(self.companion.reset)
        self.calls=[]
        self.failure=BridgeDiagnostic('TRANSFER_CREATE_FAILED','transfer-create','x86','0x82DA0101')
        self.bridge._adapter=Mock(side_effect=self.adapter)
    def adapter(self,action,**data):
        self.calls.append(action)
        if action=='browse':return {'files':[]}
        if action=='status':return {'drives':['Usb3:\\']}
        if action=='upload-file':raise self.failure
        raise AssertionError(action)
    def stage(self):
        job=self.bridge.dispatch('transfer/start',{'direction':'upload','path':'Usb3:\\new.bin','size':3,
            'sha256':hashlib.sha256(b'abc').hexdigest(),'confirmed':True,'upload_protocol':2})
        self.bridge.dispatch('transfer/chunk',{'id':job['id'],'offset':0,'content':base64.b64encode(b'abc').decode()})
        return job
    def fail(self):
        job=self.stage()
        with self.assertRaises(TransferFailure) as caught:self.bridge.dispatch('transfer/finish',{'id':job['id']})
        return job,caught.exception
    def test_send_failure_holds_all_console_routes_without_retry(self):
        self.bridge.tickets={'old':{}};self.bridge.private_tickets={'old':{}}
        job,error=self.fail();before=list(self.calls)
        self.assertEqual(error.payload()['diagnostic']['phase'],'sending')
        self.assertEqual(error.payload()['diagnostic']['hresult'],'0x82DA0101')
        self.assertTrue(error.payload()['recovery_required'])
        for action in ('status','browse','plugins/list','launch','storage/capacity','transfer/finish','connect'):
            with self.subTest(action=action),self.assertRaises(BridgeDiagnostic) as caught:
                self.bridge.dispatch(action,{'id':job['id']})
            self.assertEqual(caught.exception.code,'RECOVERY_REQUIRED')
        with self.assertRaises(BridgeDiagnostic):self.bridge.adapter('status')
        self.assertEqual(self.calls,before);self.assertEqual(self.calls.count('upload-file'),1)
        self.assertEqual(self.bridge.tickets,{});self.assertEqual(self.bridge.private_tickets,{})
        self.assertNotIn('rename-transfer',self.calls)
    def test_cleanup_preserves_failure_phase_and_possible_partial(self):
        job,error=self.fail()
        result=self.bridge.dispatch('transfer/cancel',{'id':job['id']})
        self.assertEqual(result['state'],'failed');self.assertEqual(result['phase'],'sending')
        self.assertEqual(result['failure'],error.payload()['diagnostic'])
        self.assertTrue(result['remote_partial_possible'])
        self.assertNotIn('local_stage',self.companion.transfer)
        self.assertTrue(self.bridge.dispatch('recovery/status',{})['recovery_required'])
    def test_cancel_during_local_staging_does_not_claim_remote_partial(self):
        job=self.stage();result=self.bridge.dispatch('transfer/cancel',{'id':job['id']})
        self.assertEqual(result['state'],'cancelled');self.assertFalse(result['remote_partial_possible'])
        self.assertIsNone(self.bridge.recovery_hold);self.assertNotIn('upload-file',self.calls)
    def test_failed_reconnect_keeps_original_evidence_and_requires_confirmation_again(self):
        job,error=self.fail();original=self.bridge.recovery_hold.copy()
        self.bridge._adapter.side_effect=BridgeDiagnostic('CONSOLE_OPEN_FAILED','open-console')
        with self.assertRaises(BridgeDiagnostic):self.bridge.dispatch('connect',{'recovery_confirmed':True})
        self.assertEqual(self.bridge.recovery_hold,original)
        self.assertEqual(self.bridge.dispatch('transfer/status',{'id':job['id']})['state'],'failed')
        before=self.bridge._adapter.call_count
        with self.assertRaises(BridgeDiagnostic):self.bridge.dispatch('connect',{})
        self.assertEqual(self.bridge._adapter.call_count,before)
    def test_explicit_successful_reconnect_clears_hold_without_replaying_upload(self):
        self.fail();self.bridge.dispatch('connect',{'target':'fixture','recovery_confirmed':True})
        self.assertIsNone(self.bridge.recovery_hold);self.assertIsNone(self.companion.transfer)
        self.assertEqual(self.calls.count('upload-file'),1);self.assertEqual(self.calls[-1],'status')
    def test_process_timeout_latches_hold_and_exceeds_com_deadline(self):
        b=Bridge('fixture')
        with patch('server.subprocess.run',side_effect=subprocess.TimeoutExpired('fixture',BULK_PROCESS_TIMEOUT)) as run:
            with self.assertRaises(BridgeDiagnostic):b.adapter('upload-file')
            self.assertGreater(run.call_args.kwargs['timeout'],180)
            with self.assertRaises(BridgeDiagnostic):b.adapter('status')
            self.assertEqual(run.call_count,1)
        self.assertEqual(b.recovery_hold['code'],'ADAPTER_TIMEOUT')
    def test_invalid_success_response_and_rename_error_hold_console(self):
        for action in ('upload-file','verify-upload','download-file','rename-transfer'):
            b=Bridge('fixture')
            with patch('server.subprocess.run',return_value=subprocess.CompletedProcess([],0,b'bad private output',b'')):
                with self.assertRaises(BridgeDiagnostic):b.adapter(action)
            self.assertEqual(b.recovery_hold['code'],'ADAPTER_RESPONSE_INVALID')
            self.assertNotIn('private output',json.dumps(b.recovery_hold))
    def test_queued_http_status_cannot_contact_console_after_send_failure(self):
        job=self.stage();entered=threading.Event();release=threading.Event();queued=threading.Event()
        def blocked(action,**data):
            if action=='upload-file':
                entered.set()
                if not release.wait(5):raise AssertionError('fixture deadline')
            return self.adapter(action,**data)
        self.bridge._adapter.side_effect=blocked
        server=HTTPServer(('127.0.0.1',0),Handler);host=f'127.0.0.1:{server.server_port}'
        server.allowed_hosts={host};server.token='fixture-only';server.bridge=self.bridge
        worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
        responses={};errors=[]
        def post(action,body,ready=None):
            try:
                connection=http.client.HTTPConnection(host,timeout=5)
                connection.request('POST','/api/'+action,json.dumps(body),{'Content-Type':'application/json','Origin':'http://'+host,'Authorization':'Bearer fixture-only'})
                if ready:ready.set()
                response=connection.getresponse();responses[action]=(response.status,json.loads(response.read()));connection.close()
            except Exception as error:errors.append(str(error))
        first=threading.Thread(target=post,args=('transfer/finish',{'id':job['id']}))
        second=threading.Thread(target=post,args=('status',{},queued))
        try:
            first.start();self.assertTrue(entered.wait(3));second.start();self.assertTrue(queued.wait(3))
            self.assertNotIn('status',self.calls)
            release.set();first.join(5);second.join(5)
            self.assertEqual(errors,[])
            self.assertEqual(responses['status'][0],423)
            self.assertTrue(responses['transfer/finish'][1]['recovery_required'])
            self.assertNotIn('status',self.calls)
        finally:
            release.set();server.shutdown();server.server_close();worker.join(3)

