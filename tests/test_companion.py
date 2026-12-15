import base64,hashlib,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'bridge'))
from database import open_database
from server import Bridge
from companion import Companion,Workspace,CHUNK,console_upload_filename

class CompanionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.b=Bridge('unused');self.b.target='ConsoleA';self.b.drives=['Usb3:\\']
        self.c=Companion(self.b,Path(self.tmp.name)/'workspace.db');self.b.companion=self.c;self.addCleanup(self.c.reset)
        self.files={'Usb3:\\Games\\default.xex':b'filedata','Usb3:\\readme.txt':b'text'};self.folders=set();self.calls=[]
        self.b.adapter=self.adapter
    def adapter(self,action,**data):
        self.calls.append((action,data));path=data.get('path')
        if action=='browse-many':
            return {'listings':[CompanionTests._browse_fixture(self,folder) for folder in data['paths']]}
        if action=='browse':
            return CompanionTests._browse_fixture(self,path)
        if action=='create-directory':
            self.folders.add(path);return {'ok':True}
        if action=='file-info':return {'size':len(self.files[path]),'directory':False}
        if action=='download-file':
            Path(data['local']).write_bytes(self.files[path]);return {'ok':True}
        if action in ('upload-file','upload-empty'):
            self.files[path]=Path(data['local']).read_bytes();return {'ok':True}
        if action=='verify-upload':return {'sha256':hashlib.sha256(self.files[path]).hexdigest()}
        if action=='rename-transfer':
            if data['destination'] in self.files:raise ValueError('exists')
            self.files[data['destination']]=self.files.pop(path);return {'ok':True}
        if action=='capacity':return {'total':1024,'free':400}
        if action=='status':return {'drives':['Usb3:\\']}
        raise AssertionError(action)
    def _browse_fixture(self,path):
        prefix=path.rstrip('\\')+'\\';entries={}
        for key,value in self.files.items():
            if key.startswith(prefix):
                child=key[len(prefix):];name=child.split('\\')[0];entries[name]={'name':prefix+name,'directory':'\\' in child,'size':len(value) if '\\' not in child else 0}
        for key in self.folders:
            if key.startswith(prefix):
                child=key[len(prefix):];name=child.split('\\')[0];entries[name]={'name':prefix+name,'directory':True,'size':0}
        return {'files':list(entries.values())}
    def test_create_folder_requires_consent_and_checks_parent(self):
        with self.assertRaisesRegex(ValueError,'Confirm'):
            self.c.dispatch('transfer/mkdir',{'path':'Usb3:\\Covers'})
        self.assertEqual(self.calls,[])
        result=self.c.dispatch('transfer/mkdir',{'path':'Usb3:\\Covers','confirmed':True})
        self.assertEqual(result['path'],'Usb3:\\Covers\\')
        self.assertIn('Usb3:\\Covers',self.folders)
        with self.assertRaisesRegex(ValueError,'exists'):
            self.c.dispatch('transfer/mkdir',{'path':'Usb3:\\Covers','confirmed':True})
        with self.assertRaises(ValueError):
            self.c.dispatch('transfer/mkdir',{'path':'Usb3:\\..\\escape','confirmed':True})
    def browsed_paths(self):
        return [path for action,data in self.calls for path in
                ([data['path']] if action=='browse' else data['paths'] if action=='browse-many' else [])]
    def test_transfer_preserves_safe_adapter_failure(self):
        from diagnostics import BridgeDiagnostic
        s=self.start_upload(b'abc')
        self.c.dispatch('transfer/chunk',{'id':s['id'],'offset':0,'content':'YWJj'})
        self.c.dispatch('transfer/finish',{'id':s['id']})
        self.b.adapter=lambda *a,**k: (_ for _ in ()).throw(BridgeDiagnostic('TRANSFER_READBACK_FAILED','transfer-readback','x86','0x80020005'))
        with self.assertRaisesRegex(ValueError,'TRANSFER_READBACK_FAILED; HRESULT 0x80020005'):
            self.c.dispatch('transfer/finish',{'id':s['id']})
        self.assertEqual(self.c.transfer['state'],'failed')
        self.assertNotIn('local_stage',self.c.transfer)
    def finish_upload(self,s):
        for _ in range(3):s=self.c.dispatch('transfer/finish',{'id':s['id']})
        self.assertEqual(s['state'],'completed')
        return s

    def test_old_upload_client_is_refused_before_remote_write(self):
        with self.assertRaisesRegex(ValueError,'Hard-refresh'):
            self.c.dispatch('transfer/start',{'direction':'upload','path':'Usb3:\\new.bin','size':3,'sha256':hashlib.sha256(b'abc').hexdigest(),'confirmed':True})
        self.assertEqual(self.calls,[])
    def test_profiles_require_explicit_target_and_persist(self):
        with self.assertRaises(ValueError):self.c.dispatch('profiles/save',{'name':'Default','target':''})
        self.c.dispatch('profiles/save',{'name':'Living room','target':'ConsoleA'})
        self.assertEqual(Workspace(self.c.store.path).profiles()[0]['target'],'ConsoleA')
    def test_favorites_scoped_and_do_not_launch(self):
        self.c.dispatch('favorites/save',{'path':'Usb3:\\readme.txt','name':'Notes','directory':False})
        self.assertEqual(len(self.c.dispatch('favorites/list',{})['favorites']),1)
        self.b.target='ConsoleB';self.assertEqual(self.c.dispatch('favorites/list',{})['favorites'],[])
        self.assertNotIn('launch',[a for a,d in self.calls])
    def test_scan_progress_cancel_and_persist(self):
        s=self.c.dispatch('scan/start',{'path':'Usb3:\\','depth':4})
        s=self.c.dispatch('scan/step',{'id':s['id']});self.assertEqual(s['visited'],1)
        s=self.c.dispatch('scan/step',{'id':s['id']});self.assertEqual(s['found'],1);self.assertEqual(s['state'],'completed')
        self.assertEqual(self.c.dispatch('library/list',{})['files'][0]['path'],'Usb3:\\Games\\default.xex')
        s=self.c.dispatch('scan/start',{'path':'Usb3:\\'});self.c.dispatch('scan/cancel',{'id':s['id']})
        count=len(self.calls);self.c.dispatch('scan/step',{'id':s['id']});self.assertEqual(len(self.calls),count)

    def test_multiple_discovered_roots_share_one_scan_and_deduplicate_overlapping_folders(self):
        self.b.drives.append('Extra7:\\')
        self.files['Extra7:\\Apps\\example.xex']=b'fixture'
        state=self.c.dispatch('scan/start',{'paths':['Usb3:\\','USB3:\\','Usb3:\\Games\\','Extra7:\\'],'depth':6})
        while state['state']=='running':state=self.c.dispatch('scan/step',{'id':state['id']})
        self.assertEqual(state['found'],2)
        paths=[path.lower() for path in self.browsed_paths()]
        self.assertEqual(len(paths),len(set(paths)))
        self.assertEqual(state['visited'],4)

    def test_install_library_uses_numbered_usb_path_when_generic_alias_is_discovered(self):
        self.b.drives=['USB:\\','USB0:\\','Nfinite:\\','GAME:\\']
        alias='USB:\\Games\\Example\\default.xex'
        numbered='USB0:\\Games\\Example\\default.xex'
        self.c.store.record_file('ConsoleA',alias,100)
        self.c.store.record_file('ConsoleA',numbered,100)
        self.c.store.record_file('ConsoleA','Nfinite:\\Games\\Example\\default.xex',100)
        self.c.store.record_file('ConsoleA','GAME:\\Games\\Example\\default.xex',100)
        listed=self.c.dispatch('library/list',{'view':'installs'})
        self.assertEqual([item['path'] for item in listed['files']],[numbered])
        self.assertEqual(self.c.dispatch('library/prune-uninspected',{}),{'count':1})
        self.b.drives=['USB:\\']
        scoped=self.c.dispatch('library/list',{'view':'installs','root':'USB:\\'})
        self.assertEqual([item['path'] for item in scoped['files']],[alias])

    def test_install_scan_skips_generic_usb_alias_only_when_numbered_root_exists(self):
        self.b.drives=['USB:\\','USB0:\\','Nfinite:\\','GAME:\\']
        self.files={'USB:\\Games\\Example\\default.xex':b'x',
                    'USB0:\\Games\\Example\\default.xex':b'x',
                    'Nfinite:\\Games\\Example\\default.xex':b'x',
                    'GAME:\\Games\\Example\\default.xex':b'x'}
        state=self.c.dispatch('scan/start',{'paths':self.b.drives,'view':'installs'})
        while state['state']=='running':state=self.c.dispatch('scan/step',{'id':state['id']})
        self.assertEqual(state['found'],1)
        self.assertTrue(self.browsed_paths())
        self.assertTrue(all(path.startswith('USB0:\\') for path in self.browsed_paths()))
        with self.assertRaisesRegex(ValueError,'numbered USB storage root'):
            self.c.dispatch('scan/start',{'path':'USB:\\','view':'installs'})

    def test_install_scan_batches_queued_folders_in_one_adapter_call(self):
        self.files={f'Usb3:\\Games\\Title{i}\\default.xex':b'x' for i in range(8)}
        state=self.c.dispatch('scan/start',{'path':'Usb3:\\','view':'installs'})
        while state['state']=='running':state=self.c.dispatch('scan/step',{'id':state['id']})
        batches=[data['paths'] for action,data in self.calls if action=='browse-many']
        self.assertTrue(batches)
        self.assertTrue(all(1<len(paths)<=8 for paths in batches))
        self.assertEqual(len(self.calls),3)
        self.assertEqual(state['visited'],10)
        self.assertEqual(state['found'],8)

    def test_batch_browse_keeps_good_folders_when_one_is_unavailable(self):
        self.files={'Usb3:\\Games\\Good\\default.xex':b'x',
                    'Usb3:\\Games\\Missing\\default.xex':b'x'}
        original=self.adapter
        def missing_folder(action,**data):
            result=original(action,**data)
            if action=='browse-many':
                for path,item in zip(data['paths'],result['listings']):
                    if path.endswith('Missing\\'):item.clear();item['error']=True
            return result
        self.b.adapter=missing_folder
        state=self.c.dispatch('scan/start',{'path':'Usb3:\\','view':'installs'})
        while state['state']=='running':state=self.c.dispatch('scan/step',{'id':state['id']})
        self.assertEqual(state['errors'],1)
        self.assertEqual(state['found'],1)
        self.assertEqual(self.c.dispatch('library/list',{'view':'installs'})['items'][0]['name'],'Good')

    def test_multiple_root_scan_rejects_unknown_roots_and_invalid_lists_before_reads(self):
        for data in ({'paths':[]},{'paths':['Unknown:\\']},{'paths':'Usb3:\\'},{'paths':['Usb3:\\'],'path':'Usb3:\\'},{'paths':['Usb3:\\']*33}):
            with self.subTest(data=data),self.assertRaises(ValueError):self.c.dispatch('scan/start',data)
        self.assertEqual(self.calls,[])

    def test_physical_scan_skips_package_children_and_support_folders_but_keeps_discs(self):
        self.files={
            'Usb3:\\default.xex':b'dashboard',
            'Usb3:\\Games\\Example\\default.xex':b'primary',
            'Usb3:\\Games\\Example\\unused.xex':b'extra',
            'Usb3:\\Games\\Example\\tools\\default.xex':b'helper',
            'Usb3:\\Games\\Example\\Disc 2\\default.xex':b'disc',
            'Usb3:\\Backups\\Example\\default.xex':b'backup',
            'Usb3:\\$SystemUpdate\\update.xex':b'update',
            'Usb3:\\Homebrew\\Tool\\tool.xex':b'homebrew'}
        state=self.c.dispatch('scan/start',{'path':'Usb3:\\','view':'installs','depth':6})
        while state['state']=='running':state=self.c.dispatch('scan/step',{'id':state['id']})
        browsed=[path.lower() for path in self.browsed_paths()]
        self.assertFalse(any('tools' in path or 'backups' in path or '$systemupdate' in path for path in browsed))
        self.assertTrue(any('disc 2' in path for path in browsed))
        listing=self.c.dispatch('library/list',{'view':'installs'})
        self.assertEqual(len(listing['items']),3)
        self.assertEqual(len(listing['files']),3)
        self.assertEqual(listing['inventory_count'],3)
        self.assertEqual(state['found'],3)
        self.assertTrue(all(action in ('browse','browse-many') for action,data in self.calls))

    def test_invalid_scan_view_is_rejected_before_any_console_operation(self):
        for request in ({'path':'Usb3:\\','view':'unknown'},
                        {'path':'Usb3:\\','view':'installs','formats':'iso-god','disclaimer_accepted':True}):
            with self.assertRaises(ValueError):self.c.dispatch('scan/start',request)
        self.assertEqual(self.calls,[])
    def test_prune_uninspected_games_requires_matching_preview_and_never_touches_console(self):
        path='Usb3:\\Games\\Unread\\default.xex'
        self.c.store.record_file(self.b.target,path,600)
        self.assertEqual(self.c.dispatch('library/prune-uninspected',{'root':'Usb3:\\'}),{'count':1})
        with self.assertRaisesRegex(ValueError,'Preview unread games'):
            self.c.dispatch('library/prune-uninspected',{'root':'Usb3:\\','confirmed':True})
        with self.assertRaisesRegex(ValueError,'Library changed'):
            self.c.dispatch('library/prune-uninspected',{'root':'Usb3:\\','confirmed':True,'expected_count':2})
        self.assertEqual(self.c.dispatch('library/prune-uninspected',{'root':'Usb3:\\','confirmed':True,'expected_count':1}),{'removed':1})
        self.assertEqual(self.c.dispatch('library/list',{'view':'installs'})['items'],[])
        self.assertEqual(self.calls,[])

    def test_artwork_eviction_keeps_identified_names_with_bounded_metadata_rows(self):
        with self.c.store.db() as db:
            for i in range(2001):
                ident=f'{i+1:08X}'
                data={'title_id':ident,'title':f'Known title {i}','cover':'data:image/jpeg;base64,c3ludGhldGlj','state':'available'}
                db.execute('INSERT INTO titles VALUES(?,?,?)',(ident,json.dumps(data),i))
        def lookup(path,limit):
            return b'\xff\xd8\xff' if path.endswith('.jpg') else json.dumps({'id':'415608C3','title':{'full':'New title'}}).encode()
        with patch('companion.remote_bytes',side_effect=lookup):self.c.store.title('415608C3',True)
        with self.c.store.db() as db:
            rows=db.execute('SELECT data FROM titles').fetchall()
        self.assertEqual(len(rows),2000)
        self.assertEqual(sum(bool(json.loads(row['data']).get('cover')) for row in rows),200)
        cached=self.c.store.title('00000003')
        self.assertEqual(cached['title'],'Known title 2')
        self.assertIsNone(cached['cover'])
        self.assertEqual(cached['artwork_state'],'evicted')
    def test_scan_bounds_and_reconnect_invalidation(self):
        with self.assertRaises(ValueError):self.c.dispatch('scan/start',{'path':'Usb3:\\','depth':20})
        s=self.c.dispatch('scan/start',{'path':'Usb3:\\'});self.b.dispatch('connect',{'target':'ConsoleB'})
        with self.assertRaises(ValueError):self.c.dispatch('scan/step',{'id':s['id']})
    def start_upload(self,data):
        return self.c.dispatch('transfer/start',{'direction':'upload','path':'Usb3:\\new.bin','size':len(data),'sha256':hashlib.sha256(data).hexdigest(),'confirmed':True,'upload_protocol':2})
    def test_upload_normalizes_problematic_name_before_console_write(self):
        original='Screenshot 2025-10-11 at 3.38.24 PM.pdf'
        normalized=console_upload_filename(original)
        self.assertEqual(normalized,'Screenshot_2025-10-11_a5c19a.pdf')
        self.assertLessEqual(len(normalized),32)
        self.assertEqual(console_upload_filename('default.xex'),'default.xex')
        content=b'pdf';s=self.c.dispatch('transfer/start',{'direction':'upload','path':'Usb3:\\'+original,'size':len(content),'sha256':hashlib.sha256(content).hexdigest(),'confirmed':True,'upload_protocol':2})
        self.assertEqual(s['path'],'Usb3:\\'+normalized)
        self.assertEqual([action for action,_ in self.calls],['browse'])
        self.c.dispatch('transfer/chunk',{'id':s['id'],'offset':0,'content':base64.b64encode(content).decode()})
        self.finish_upload(s)
        self.assertEqual(self.files['Usb3:\\'+normalized],content)
        self.assertNotIn('Usb3:\\'+original,self.files)
    def test_upload_normalized_destination_collision_is_refused(self):
        original='Screenshot 2025-10-11 at 3.38.24 PM.pdf'
        normalized=console_upload_filename(original)
        self.files['Usb3:\\'+normalized]=b'existing'
        with self.assertRaisesRegex(ValueError,'exists'):
            self.c.dispatch('transfer/start',{'direction':'upload','path':'Usb3:\\'+original,'size':3,'sha256':hashlib.sha256(b'pdf').hexdigest(),'confirmed':True,'upload_protocol':2})
        self.assertEqual(self.files['Usb3:\\'+normalized],b'existing')
        self.assertFalse(any(action=='upload-file' for action,_ in self.calls))
    def test_upload_chunk_readback_and_hash_before_finalize(self):
        content=b'x'*404910;s=self.start_upload(content)
        self.assertLessEqual(len(s['temporary'].split('\\')[-1]),42)
        for offset in range(0,len(content),CHUNK):
            s=self.c.dispatch('transfer/chunk',{'id':s['id'],'offset':offset,'content':base64.b64encode(content[offset:offset+CHUNK]).decode()})
        self.assertNotIn(s['temporary'],self.files)
        self.assertNotIn('Usb3:\\new.bin',self.files)
        s=self.finish_upload(s)
        self.assertEqual([a for a,d in self.calls if a in ('upload-file','verify-upload','rename-transfer')],['upload-file','verify-upload','rename-transfer'])
        self.assertEqual(s['sha256'],hashlib.sha256(content).hexdigest());self.assertEqual(self.files['Usb3:\\new.bin'],content)
    def test_upload_confirmation_existing_file_and_replayed_offset(self):
        with self.assertRaises(ValueError):self.c.dispatch('transfer/start',{'direction':'upload','path':'Usb3:\\new.bin','size':1})
        self.files['Usb3:\\new.bin']=b'existing'
        with self.assertRaises(ValueError):self.start_upload(b'x')
        del self.files['Usb3:\\new.bin'];s=self.start_upload(b'abc')
        with self.assertRaises(ValueError):self.c.dispatch('transfer/chunk',{'id':s['id'],'offset':1,'content':'YWJj'})
        self.assertNotIn('Usb3:\\new.bin',self.files)
    def test_cancel_preserves_partial_and_never_finalizes(self):
        s=self.start_upload(b'x'*(CHUNK+1));self.c.dispatch('transfer/chunk',{'id':s['id'],'offset':0,'content':base64.b64encode(b'x'*CHUNK).decode()})
        self.c.dispatch('transfer/cancel',{'id':s['id']})
        with self.assertRaises(ValueError):self.c.dispatch('transfer/finish',{'id':s['id']})
        self.assertNotIn(s['temporary'],self.files);self.assertNotIn('Usb3:\\new.bin',self.files)
        self.assertNotIn('local_stage',self.c.transfer)
    def test_destination_appearing_during_upload_is_preserved(self):
        s=self.start_upload(b'abc');self.c.dispatch('transfer/chunk',{'id':s['id'],'offset':0,'content':'YWJj'})
        self.files['Usb3:\\new.bin']=b'keep'
        with self.assertRaises(ValueError):self.c.dispatch('transfer/finish',{'id':s['id']})
        self.assertEqual(self.files['Usb3:\\new.bin'],b'keep')
    def test_upload_hash_mismatch_and_remote_readback_failure(self):
        s=self.start_upload(b'abc');self.c.dispatch('transfer/chunk',{'id':s['id'],'offset':0,'content':'YWJk'})
        with self.assertRaises(ValueError):self.c.dispatch('transfer/finish',{'id':s['id']})
        self.assertNotIn('Usb3:\\new.bin',self.files)
        s=self.start_upload(b'abc');self.c.dispatch('transfer/chunk',{'id':s['id'],'offset':0,'content':'YWJj'})
        self.c.dispatch('transfer/finish',{'id':s['id']})
        self.files[s['temporary']]=b'bad'
        with self.assertRaises(ValueError):self.c.dispatch('transfer/finish',{'id':s['id']})
        self.assertIn(s['temporary'],self.files)
    def test_private_key_download_is_refused_before_console_io(self):
        for name in ('CPUKey.bin','MytenCPUKey.txt','Keyvault.dat','KV.bin'):
            with self.subTest(name=name),self.assertRaises(ValueError):
                self.c.dispatch('transfer/start',{'direction':'download','path':'Usb3:\\'+name})
        self.assertEqual(self.calls,[])
        self.assertIsNone(self.c.transfer)

    def test_download_and_zero_length_upload(self):
        s=self.c.dispatch('transfer/start',{'direction':'download','path':'Usb3:\\readme.txt'})
        r=self.c.dispatch('transfer/chunk',{'id':s['id'],'offset':0});self.assertEqual(base64.b64decode(r['content']),b'text')
        r=self.c.dispatch('transfer/finish',{'id':s['id']});self.assertEqual(r['sha256'],hashlib.sha256(b'text').hexdigest())
        s=self.start_upload(b'');self.finish_upload(s);self.assertEqual(self.files['Usb3:\\new.bin'],b'')
    def test_download_uses_one_bulk_receive_and_cleans_stage(self):
        content=b'x'*404910;self.files['Usb3:\\large.bin']=content
        s=self.c.dispatch('transfer/start',{'direction':'download','path':'Usb3:\\large.bin'})
        local=Path(self.c.transfer['local_path']);received=b''
        while s['offset']<s['size']:
            s=self.c.dispatch('transfer/chunk',{'id':s['id'],'offset':s['offset']})
            received+=base64.b64decode(s['content'])
        self.c.dispatch('transfer/finish',{'id':s['id']})
        self.assertEqual(received,content);self.assertFalse(local.exists())
        self.assertEqual([a for a,d in self.calls].count('download-file'),1)
    def test_failed_download_never_returns_bytes(self):
        from diagnostics import BridgeDiagnostic
        s=self.c.dispatch('transfer/start',{'direction':'download','path':'Usb3:\\readme.txt'})
        local=Path(self.c.transfer['local_path'])
        self.b.adapter=lambda *a,**k: (_ for _ in ()).throw(BridgeDiagnostic('TRANSFER_READ_FAILED','transfer-read','x86','0x82DA000E'))
        with self.assertRaisesRegex(ValueError,'TRANSFER_READ_FAILED'):
            self.c.dispatch('transfer/chunk',{'id':s['id'],'offset':0})
        self.assertFalse(local.exists());self.assertEqual(self.c.transfer['state'],'failed')
    def test_cancel_after_send_never_renames_and_removes_local_stage(self):
        s=self.start_upload(b'abc');self.c.dispatch('transfer/chunk',{'id':s['id'],'offset':0,'content':'YWJj'})
        local=Path(self.c.transfer['local_path'])
        s=self.c.dispatch('transfer/finish',{'id':s['id']});self.assertEqual(s['phase'],'sent')
        self.c.dispatch('transfer/cancel',{'id':s['id']})
        self.assertFalse(local.exists());self.assertIn(s['temporary'],self.files)
        self.assertNotIn('rename-transfer',[a for a,d in self.calls])
    def test_collision_after_verification_never_overwrites(self):
        s=self.start_upload(b'abc');self.c.dispatch('transfer/chunk',{'id':s['id'],'offset':0,'content':'YWJj'})
        self.c.dispatch('transfer/finish',{'id':s['id']});self.c.dispatch('transfer/finish',{'id':s['id']})
        self.files['Usb3:\\new.bin']=b'keep'
        with self.assertRaises(ValueError):self.c.dispatch('transfer/finish',{'id':s['id']})
        self.assertEqual(self.files['Usb3:\\new.bin'],b'keep')
    def test_launch_requires_changed_evidence(self):
        self.c.launch_accepted('Usb3:\\game.xex',{'title_id':'12345678'},{'title_id':'12345678'})
        self.assertEqual(self.c.observe({'title_id':'12345678'})['state'],'accepted')
        self.c.launch['started']-=61;self.assertEqual(self.c.observe({})['state'],'unconfirmed')
        self.c.launch_accepted('Usb3:\\game.xex',{'title_id':'12345678'},{'title_id':'87654321'})
        self.assertEqual(self.c.observe({'title_id':'12345678'})['state'],'confirmed-title-id')
        self.c.launch_accepted('Usb3:\\Aurora\\Aurora.xex',{'title_id':'FFFE07D1'},
                               {'title_id':'FFFE07D1','executable':'dash.xex'})
        self.assertEqual(self.c.observe({'title_id':'FFFE07D1','executable':r'\Device\Mass0\Aurora\Aurora.xex'})['state'],
                         'confirmed-executable-name')
        self.c.launch_accepted('Usb3:\\Aurora\\Aurora.xex',{'title_id':'FFFE07D1'},
                               {'title_id':'FFFE07D1','executable':r'\Device\Other\Aurora.xex'})
        self.assertEqual(self.c.observe({'title_id':'FFFE07D1','executable':r'\Device\Mass0\Aurora\Aurora.xex'})['state'],
                         'accepted')
    def test_capacity_bounds(self):
        self.assertEqual(self.c.dispatch('storage/capacity',{'root':'Usb3:\\'})['used'],624)
        self.b.adapter=lambda *a,**k:{'total':100,'free':101}
        with self.assertRaises(ValueError):self.c.dispatch('storage/capacity',{'root':'Usb3:\\'})
    def test_metadata_opt_in_pinned_host_and_no_trust(self):
        with patch('companion.remote_bytes') as fetch:
            self.assertEqual(self.c.dispatch('metadata/lookup',{'title_id':'12345678'})['state'],'not-cached');fetch.assert_not_called()
            fetch.side_effect=[json.dumps({'id':'12345678','title':{'full':'Test title'}}).encode(),b'\xff\xd8\xffcover']
            result=self.c.dispatch('metadata/lookup',{'title_id':'12345678','online':True})
            self.assertEqual(result['title'],'Test title');self.assertNotIn('verified',result);self.assertNotIn('sha256',result)
            self.assertEqual(fetch.call_args_list[0].args[0],'titles/12345678/info.json')
        self.assertEqual(self.c.dispatch('metadata/lookup',{'title_id':'12345678'})['title'],'Test title')
    def test_metadata_identity_mismatch_and_traversal_rejected(self):
        with patch('companion.remote_bytes',return_value=b'{"id":"87654321","title":{"full":"Wrong"}}'):
            with self.assertRaises(ValueError):self.c.dispatch('metadata/lookup',{'title_id':'12345678','online':True})
        with self.assertRaises(ValueError):self.c.dispatch('metadata/lookup',{'title_id':'../bad','online':True})

    def test_favorite_case_update_at_limit_and_case_insensitive_remove(self):
        for i in range(200):self.c.store.favorite('ConsoleA',f'Usb3:\\{i}.txt',str(i),False)
        self.c.store.favorite('consolea','usb3:\\0.TXT','Updated',False)
        self.assertEqual(len(self.c.store.list('favorites','ConsoleA')),200)
        with self.assertRaisesRegex(ValueError,'limit'):self.c.store.favorite('ConsoleA','Usb3:\\new.txt','New',False)
        self.c.store.remove_favorite('CONSOLEA','USB3:\\0.txt')
        self.assertEqual(len(Workspace(self.c.store.path).list('favorites','consolea')),199)
    def test_recent_confirmation_keeps_launch_time_and_isolated_persistence(self):
        with patch('companion.time.time',return_value=100):self.c.launch_accepted('Usb3:\\game.xex',{}, {})
        with patch('companion.time.time',return_value=200):self.c.observe({'executable':'usb3:\\GAME.xex'})
        recent=Workspace(self.c.store.path).list('recent','consolea')
        self.assertEqual(recent[0]['launched'],100);self.assertEqual(recent[0]['state'],'confirmed-path')
        self.assertEqual(self.c.store.list('recent','ConsoleB'),[])
        for i in range(35):self.c.store.record_launch('ConsoleA',f'Usb3:\\{i}.xex')
        self.assertEqual(len(self.c.store.list('recent','ConsoleA')),30)
    def test_title_missing_artwork_cache_and_lookup_errors_preserve_cache(self):
        import urllib.error
        meta=json.dumps({'id':'12345678','title':{'full':'Test'}}).encode()
        with patch('companion.remote_bytes',side_effect=[meta,TimeoutError()]):
            result=self.c.store.title('12345678',True)
        self.assertIsNone(result['cover']);self.assertEqual(result['artwork_state'],'unavailable')
        self.assertFalse(result['cached'])
        with patch('companion.remote_bytes') as fetch:
            self.assertTrue(Workspace(self.c.store.path).title('12345678')['cached']);fetch.assert_not_called()
        for error,pattern in [(urllib.error.HTTPError('',404,'',{},None),'not found'),(TimeoutError(),'lookup failed')]:
            with patch('companion.remote_bytes',side_effect=error):
                with self.assertRaisesRegex(ValueError,pattern):self.c.store.title('12345678',True)
            self.assertEqual(self.c.store.title('12345678')['title'],'Test')
    def test_title_malformed_response_rejected_without_cache(self):
        for payload in (b'[]',b'{"id":null}',b'{"id":"12345678","title":null}',b'bad json'):
            with patch('companion.remote_bytes',return_value=payload):
                with self.assertRaises(ValueError):self.c.store.title('12345678',True)
        self.assertEqual(self.c.store.title('12345678')['state'],'not-cached')
    def test_empty_download_requires_actual_receive_and_failure_cleans_stage(self):
        self.files['Usb3:\\empty.bin']=b''
        s=self.c.dispatch('transfer/start',{'direction':'download','path':'Usb3:\\empty.bin'})
        result=self.c.dispatch('transfer/finish',{'id':s['id']})
        self.assertEqual(result['sha256'],hashlib.sha256(b'').hexdigest())
        self.assertEqual([a for a,d in self.calls].count('download-file'),1)
        s=self.c.dispatch('transfer/start',{'direction':'download','path':'Usb3:\\empty.bin'})
        local=Path(self.c.transfer['local_path'])
        self.b.adapter=lambda *a,**k: (_ for _ in ()).throw(ValueError('disconnected'))
        with self.assertRaises(ValueError):self.c.dispatch('transfer/finish',{'id':s['id']})
        self.assertFalse(local.exists());self.assertEqual(self.c.transfer['state'],'failed')
    def test_transfer_roundtrip_sizes_and_two_discovered_roots(self):
        self.b.drives.append('External7:\\')
        for root,size in [('Usb3:',0),('External7:',1),('Usb3:',65536),('External7:',65537),('Usb3:',2*1024*1024+7)]:
            with self.subTest(root=root,size=size):
                content=(b'12345678'*(size//8+1))[:size];path=root+'\\trial.bin'
                s=self.c.dispatch('transfer/start',{'direction':'upload','path':path,'size':size,'sha256':hashlib.sha256(content).hexdigest(),'confirmed':True,'upload_protocol':2})
                for offset in range(0,size,CHUNK):self.c.dispatch('transfer/chunk',{'id':s['id'],'offset':offset,'content':base64.b64encode(content[offset:offset+CHUNK]).decode()})
                self.finish_upload(s)
                s=self.c.dispatch('transfer/start',{'direction':'download','path':path});received=b''
                while s['offset']<s['size']:
                    s=self.c.dispatch('transfer/chunk',{'id':s['id'],'offset':s['offset']});received+=base64.b64decode(s['content'])
                result=self.c.dispatch('transfer/finish',{'id':s['id']})
                self.assertEqual(received,content);self.assertEqual(result['sha256'],hashlib.sha256(content).hexdigest());del self.files[path]
        self.assertEqual([a for a,d in self.calls].count('upload-empty'),1)
    def test_oversize_refused_and_verified_upload_cancel_preserves_partial(self):
        with self.assertRaisesRegex(ValueError,'128 MiB'):
            self.c.dispatch('transfer/start',{'direction':'upload','path':'Usb3:\\new.bin','size':128*1024*1024+1,'sha256':'a'*64,'confirmed':True,'upload_protocol':2})
        s=self.start_upload(b'abc');self.c.dispatch('transfer/chunk',{'id':s['id'],'offset':0,'content':'YWJj'})
        self.c.dispatch('transfer/finish',{'id':s['id']});self.c.dispatch('transfer/finish',{'id':s['id']})
        self.c.dispatch('transfer/cancel',{'id':s['id']})
        self.assertIn(s['temporary'],self.files);self.assertNotIn('Usb3:\\new.bin',self.files)
    def test_reconnect_discards_transfer_and_rejects_old_id(self):
        s=self.start_upload(b'abc');local=Path(self.c.transfer['local_path'])
        self.b.dispatch('connect',{'target':'ConsoleB'})
        self.assertFalse(local.exists())
        with self.assertRaisesRegex(ValueError,'expired'):self.c.dispatch('transfer/chunk',{'id':s['id'],'offset':0,'content':'YWJj'})

class FavoriteModes(unittest.TestCase):
    def test_migration_and_mode_persistence(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'legacy.db'
            with open_database(path) as db:
                db.execute('CREATE TABLE favorites(target TEXT,path TEXT,name TEXT,directory INTEGER,PRIMARY KEY(target,path))')
                db.execute("INSERT INTO favorites VALUES('console','Usb:default_mp.xex','Old favorite',0)")
            store=Workspace(path)
            self.assertEqual(store.list('favorites','console')[0]['mode'],'')
            store.favorite('console','Usb:default_mp.xex','BO2',False,'multiplayer')
            self.assertEqual(Workspace(path).list('favorites','console')[0]['mode'],'multiplayer')
            for mode in (None,[],True,'invalid'):
                with self.assertRaises(ValueError):store.favorite('console','Usb:default_mp.xex','BO2',False,mode)
            with self.assertRaises(ValueError):store.favorite('console','Usb:folder','Folder',True,'zombies')
            self.assertEqual(len(store.list('favorites','console')),1)

