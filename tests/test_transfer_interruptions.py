"""Interruption matrix: synthetic remote files and a real local process deadline.
Never invokes PowerShell, COM, or a console; production contains no fault switch.
"""
import base64
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'bridge'))
from server import Bridge, Handler, BULK_PROCESS_TIMEOUT
from companion import Companion, TransferFailure
from diagnostics import BridgeDiagnostic

class Interruptions(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.b=Bridge('NEVER-EXECUTE');self.b.target='fixture';self.b.drives=['Usb3:\\']
        self.c=Companion(self.b,Path(self.tmp.name)/'workspace.db');self.b.companion=self.c
        self.addCleanup(self.c.reset)
        self.files={'Usb3:\\existing.txt':b'preserve me'};self.calls=[];self.fault=None
        self.b._adapter=self.adapter
        self.content=b'synthetic interruption fixture'*64
    def adapter(self,action,**data):
        self.calls.append(action);path=data.get('path')
        if action=='browse':return {'files':[{'name':p.rsplit('\\',1)[-1],'directory':False,'size':len(v)} for p,v in self.files.items()]}
        if action=='status':return {'drives':['Usb3:\\']}
        if action=='upload-file':
            if self.fault=='send-before':raise BridgeDiagnostic('TRANSFER_CREATE_FAILED','transfer-create','x86','0x82DA0101')
            self.files[path]=Path(data['local']).read_bytes()
            if self.fault=='send-partial':
                self.files[path]=self.files[path][:1024]
                raise BridgeDiagnostic('TRANSFER_CREATE_FAILED','transfer-create','x86','0x82DA0101')
            if self.fault=='send-reply-lost':raise BridgeDiagnostic('TRANSFER_CREATE_FAILED','transfer-create','x86','0x82DA0101')
            return {'ok':True}
        if action=='verify-upload':
            if self.fault=='readback':raise BridgeDiagnostic('TRANSFER_READBACK_FAILED','transfer-readback','x86','0x82DA0101')
            return {'sha256':hashlib.sha256(self.files[path]).hexdigest()}
        if action=='rename-transfer':
            if self.fault=='rename-before':raise BridgeDiagnostic('TRANSFER_RENAME_FAILED','transfer-rename','x86','0x82DA0101')
            self.files[data['destination']]=self.files.pop(path)
            if self.fault=='rename-reply-lost':raise BridgeDiagnostic('TRANSFER_RENAME_FAILED','transfer-rename','x86','0x82DA0101')
            return {'ok':True}
        raise AssertionError(action)
    def stage(self):
        s=self.b.dispatch('transfer/start',{'direction':'upload','path':'Usb3:\\new.bin','size':len(self.content),
            'sha256':hashlib.sha256(self.content).hexdigest(),'confirmed':True,'upload_protocol':2})
        self.b.dispatch('transfer/chunk',{'id':s['id'],'offset':0,'content':base64.b64encode(self.content).decode()})
        return s
    def assert_held(self,s,phase):
        result=self.b.dispatch('transfer/status',{'id':s['id']})
        self.assertEqual(result['state'],'failed');self.assertEqual(result['phase'],phase)
        self.assertEqual(result['failure']['hresult'],'0x82DA0101')
        self.assertEqual(self.files['Usb3:\\existing.txt'],b'preserve me')
        before=list(self.calls)
        for action in ('status','browse','transfer/finish','launch'):
            with self.assertRaises(BridgeDiagnostic):self.b.dispatch(action,{'id':s['id']})
        self.assertEqual(self.calls,before)
        self.b.dispatch('transfer/cancel',{'id':s['id']})
        self.assertEqual(self.c.transfer['state'],'failed')
        self.assertNotIn('local_stage',self.c.transfer)
    def test_send_fails_before_remote_creation(self):
        self.fault='send-before';s=self.stage()
        with self.assertRaises(TransferFailure):self.b.dispatch('transfer/finish',{'id':s['id']})
        self.assertNotIn(s['temporary'],self.files);self.assertNotIn(s['path'],self.files)
        self.assert_held(s,'sending');self.assertEqual(self.calls.count('upload-file'),1)
    def test_send_fails_after_partial_remote_write(self):
        self.fault='send-partial';s=self.stage()
        with self.assertRaises(TransferFailure):self.b.dispatch('transfer/finish',{'id':s['id']})
        self.assertEqual(self.files[s['temporary']],self.content[:1024]);self.assertNotIn(s['path'],self.files)
        self.assert_held(s,'sending');self.assertNotIn('verify-upload',self.calls)
    def test_send_reply_lost_after_complete_remote_write(self):
        self.fault='send-reply-lost';s=self.stage()
        with self.assertRaises(TransferFailure):self.b.dispatch('transfer/finish',{'id':s['id']})
        self.assertEqual(self.files[s['temporary']],self.content);self.assertNotIn(s['path'],self.files)
        self.assert_held(s,'sending');self.assertNotIn('rename-transfer',self.calls)
    def test_readback_loss_preserves_complete_unfinalized_partial(self):
        s=self.stage();self.b.dispatch('transfer/finish',{'id':s['id']});self.fault='readback'
        with self.assertRaises(TransferFailure):self.b.dispatch('transfer/finish',{'id':s['id']})
        self.assertEqual(self.files[s['temporary']],self.content);self.assertNotIn(s['path'],self.files)
        self.assert_held(s,'verifying');self.assertNotIn('rename-transfer',self.calls)
    def test_rename_loss_before_mutation_retains_partial(self):
        s=self.stage()
        for _ in range(2):self.b.dispatch('transfer/finish',{'id':s['id']})
        self.fault='rename-before'
        with self.assertRaises(TransferFailure):self.b.dispatch('transfer/finish',{'id':s['id']})
        self.assertEqual(self.files[s['temporary']],self.content);self.assertNotIn(s['path'],self.files)
        self.assert_held(s,'finalizing')
    def test_rename_reply_loss_does_not_claim_destination_absent_or_repeat_rename(self):
        s=self.stage()
        for _ in range(2):self.b.dispatch('transfer/finish',{'id':s['id']})
        self.fault='rename-reply-lost'
        with self.assertRaises(TransferFailure):self.b.dispatch('transfer/finish',{'id':s['id']})
        self.assertNotIn(s['temporary'],self.files);self.assertEqual(self.files[s['path']],self.content)
        self.assert_held(s,'finalizing');self.assertEqual(self.calls.count('rename-transfer'),1)
        self.b.dispatch('connect',{'target':'fixture','recovery_confirmed':True})
        self.assertEqual(self.calls.count('rename-transfer'),1)
        with self.assertRaisesRegex(ValueError,'Destination exists'):self.stage()
    def test_real_stalled_child_is_reaped_and_hold_prevents_further_processes(self):
        s=self.stage();self.b._adapter=Bridge._adapter.__get__(self.b,Bridge)
        real_run=subprocess.run;children=[]
        def stalled(args,**kwargs):
            # Inspect requested production deadline, then use a fast host-only child.
            self.assertEqual(kwargs['timeout'],BULK_PROCESS_TIMEOUT)
            children.append(1)
            return real_run([sys.executable,'-c','import time; time.sleep(5)'],capture_output=True,text=True,timeout=0.1)
        # Skip the already-tested destination listing; only inject at bulk send.
        with patch.object(self.c,'require_new_destination'),patch('server.subprocess.run',side_effect=stalled):
            with self.assertRaises(TransferFailure) as error:self.b.dispatch('transfer/finish',{'id':s['id']})
            self.assertEqual(error.exception.diagnostic['code'],'ADAPTER_TIMEOUT')
            with self.assertRaises(BridgeDiagnostic):self.b.dispatch('status',{})
        self.assertEqual(len(children),1);self.assertEqual(self.c.transfer['state'],'failed')
        self.assertNotIn('local_stage',self.c.transfer)
    def test_browser_disconnect_during_failure_response_preserves_hold_without_replay(self):
        s=self.stage();self.fault='send-partial'
        h=Handler.__new__(Handler);h.path='/api/transfer/finish';h.command='POST'
        h.request_version='HTTP/1.1';h.requestline='POST /api/transfer/finish HTTP/1.1';h.close_connection=False
        h.server=SimpleNamespace(token='fixture-only',allowed_hosts={'localhost:8765'},server_address=('127.0.0.1',8765),bridge=self.b)
        h.client_address=('127.0.0.1',4242)
        body=json.dumps({'id':s['id']}).encode()
        h.headers={'Host':'localhost:8765','Origin':'http://localhost:8765','Authorization':'Bearer fixture-only','Content-Type':'application/json','Content-Length':str(len(body))}
        h.rfile=io.BytesIO(body)
        class ClosedBrowser:
            def write(self,data):raise BrokenPipeError()
        h.wfile=ClosedBrowser()
        with patch('builtins.print'):h.do_POST()
        self.assertTrue(h.close_connection);self.assertEqual(self.calls.count('upload-file'),1)
        self.assert_held(s,'sending')

