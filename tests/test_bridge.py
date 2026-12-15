import sys, struct, unittest, threading, http.client, json, tempfile
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'bridge'))
from server import validate_xex, safe_path, protected_private_file, sanitize_telemetry, Bridge, Handler, HTTPServer
from companion import Companion
from diagnostics import BridgeDiagnostic

def fixture(flags=1):
    b=bytearray(1024);b[:4]=b'XEX2';struct.pack_into('>5I',b,4,flags,512,0,32,0);struct.pack_into('>I',b,32,384);return bytes(b)
class Validation(unittest.TestCase):
    def test_key_named_downloads_are_refused_before_console_io(self):
        bridge=Bridge('unused')
        with patch.object(bridge,'_adapter') as adapter:
            for name in ('CPUKey.bin','MytenCPUKey.txt','Keyvault.dat','KV.bin'):
                with self.subTest(name=name),self.assertRaises(ValueError):
                    bridge.adapter('download-file',path='HDD:\\'+name,local='unused',size=16)
            adapter.assert_not_called()
        self.assertFalse(protected_private_file('HDD:\\readme.txt'))

    def test_valid_and_plugin(self):
        self.assertTrue(validate_xex(fixture())['valid']);self.assertTrue(validate_xex(fixture(9))['plugin'])
    def test_corrupt(self):
        for b in (b'XEX2',b'bad'+fixture(),fixture()[:40],fixture(0)):
            with self.assertRaises(ValueError):validate_xex(b)
    def test_bounds(self):
        b=bytearray(fixture());struct.pack_into('>I',b,20,4097)
        with self.assertRaises(ValueError):validate_xex(b)
    def test_path(self):
        self.assertEqual(safe_path('Usb9:\\Games\\default.xex',['Usb9:\\']),'Usb9:\\Games\\default.xex')
        for p in ('Usb0:\\x.xex','Usb9:\\..\\x.xex','Usb9:\\x.xex\r\nmagicboot','Usb9:\\a".xex'):
            with self.assertRaises(ValueError):safe_path(p,['Usb9:\\'])
class Fake(Bridge):
    def __init__(self):super().__init__('unused');self.target='demo';self.drives=['Test:\\'];self.content=fixture();self.launched=False;self.test_workspace=tempfile.TemporaryDirectory();self.companion=Companion(self,Path(self.test_workspace.name)/'companion.db')
    def __del__(self):
        if hasattr(self,'test_workspace'):self.test_workspace.cleanup()
    def inspect(self,path):return validate_xex(self.content)
    def adapter(self,action,**kwargs):self.launched=action=='launch';return {}
class Tickets(unittest.TestCase):
    def test_launch_and_replay(self):
        b=Fake();v=b.dispatch('validate',{'path':'Test:\\a.xex'});b.dispatch('launch',{'ticket':v['ticket']});self.assertTrue(b.launched)
        with self.assertRaises(ValueError):b.dispatch('launch',{'ticket':v['ticket']})
    def test_changed_file(self):
        b=Fake();v=b.dispatch('validate',{'path':'Test:\\a.xex'});b.content=b.content[:-1]+b'a'
        with self.assertRaises(ValueError):b.dispatch('launch',{'ticket':v['ticket']})
        self.assertFalse(b.launched)
    def test_plugin_and_expiry(self):
        b=Fake();b.content=fixture(9);v=b.dispatch('validate',{'path':'Test:\\p.xex'})
        with self.assertRaises(ValueError):b.dispatch('launch',{'ticket':v['ticket']})
        b.content=fixture();v=b.dispatch('validate',{'path':'Test:\\a.xex'});b.tickets[v['ticket']]['expires']=0
        with self.assertRaises(ValueError):b.dispatch('launch',{'ticket':v['ticket']})
class ConsolePower(unittest.TestCase):
    def test_requires_exact_confirmed_mode_and_invalidates_connection(self):
        b=Fake();calls=[]
        b.adapter=lambda action,**kwargs:(calls.append((action,kwargs)) or {'accepted':True,'mode':kwargs.get('mode')})
        for payload in ({},{'mode':'cold'},{'mode':'cold','confirmed':False},
                        {'mode':'power-on','confirmed':True},{'mode':'cold','confirmed':True,'raw':'command'}):
            with self.assertRaises(ValueError):b.dispatch('console/power',payload)
        self.assertEqual(calls,[])
        b.tickets['ticket']={'expires':999};b.plugin_managed['module.xex']={}
        result=b.dispatch('console/power',{'mode':'cold','confirmed':True})
        self.assertEqual(calls,[('power',{'mode':'cold'})])
        self.assertEqual(result,{'accepted':True,'mode':'cold','connection':'reconnect-required'})
        self.assertIsNone(b.target)
        self.assertEqual(b.tickets,{})
        self.assertEqual(b.plugin_managed,{})

    def test_unconfirmed_adapter_response_preserves_connection(self):
        b=Fake();b.adapter=lambda action,**kwargs:{'accepted':False,'mode':kwargs['mode']}
        with self.assertRaisesRegex(ValueError,'confirm'):
            b.dispatch('console/power',{'mode':'warm','confirmed':True})
        self.assertEqual(b.target,'demo')
        self.assertEqual(b.recovery_hold['code'],'CONSOLE_POWER_FAILED')
    def test_failed_power_adapter_holds_recovery(self):
        b=Bridge('unused');b.target='demo'
        b._adapter=lambda action,**kwargs: (_ for _ in ()).throw(BridgeDiagnostic('CONSOLE_OPEN_FAILED','open-console'))
        with self.assertRaises(BridgeDiagnostic):
            b.dispatch('console/power',{'mode':'warm','confirmed':True})
        self.assertEqual(b.recovery_hold['code'],'CONSOLE_OPEN_FAILED')
    def test_active_transfer_blocks_power_command(self):
        b=Fake();b.companion.transfer={'state':'running'}
        with self.assertRaisesRegex(ValueError,'active transfer'):
            b.dispatch('console/power',{'mode':'shutdown','confirmed':True})
        self.assertEqual(b.target,'demo')
    def test_power_and_same_target_reconnect_keep_uncertain_unload_hold(self):
        b=Fake();b.plugin_unload_uncertain.add('xbox360stream.xex');b.plugin_unload_target='demo'
        b.adapter=lambda action,**kwargs:{'accepted':True,'mode':kwargs['mode']} if action=='power' else {'drives':['Test:\\']}
        b.dispatch('console/power',{'mode':'warm','confirmed':True})
        self.assertIn('xbox360stream.xex',b.plugin_unload_uncertain)
        b.dispatch('connect',{'target':'demo'})
        self.assertIn('xbox360stream.xex',b.plugin_unload_uncertain)
        b.dispatch('connect',{'target':'other'})
        self.assertFalse(b.plugin_unload_uncertain)
class ConsoleNotification(unittest.TestCase):
    def test_confirmed_printable_message_accepts_a_documented_icon(self):
        b=Fake();calls=[]
        b.adapter=lambda action,**kwargs:(calls.append((action,kwargs)) or {'accepted':True})
        for payload in ({},{'message':'Hello'},{'message':'Hello','confirmed':False},
                        {'message':'Bad\ntext','confirmed':True},{'message':'é','confirmed':True},
                        {'message':'Hello','confirmed':True,'icon':999},
                        {'message':'Hello','confirmed':True,'icon':1.5},
                        {'message':'Hello','confirmed':True,'raw':'command'}):
            with self.assertRaises(ValueError):b.dispatch('console/notify',payload)
        self.assertEqual(calls,[])
        self.assertEqual(b.dispatch('console/notify',{'message':'Nebulah Link test','confirmed':True}),{'accepted':True})
        self.assertEqual(b.dispatch('console/notify',{'message':'Preferred','icon':14,'confirmed':True}),{'accepted':True})
        self.assertEqual(b.dispatch('console/notify',{'message':'Award','icon':60,'confirmed':True}),{'accepted':True})
        self.assertEqual(calls,[('notify',{'message':'Nebulah Link test','icon':1}),('notify',{'message':'Preferred','icon':14}),('notify',{'message':'Award','icon':60})])
        self.assertEqual(b.target,'demo')

    def test_unconfirmed_reply_is_not_success(self):
        b=Fake();b.adapter=lambda action,**kwargs:{'accepted':False}
        with self.assertRaisesRegex(ValueError,'notification'):
            b.dispatch('console/notify',{'message':'Test','confirmed':True})
class HTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=HTTPServer(('127.0.0.1',0),Handler);cls.host='127.0.0.1:'+str(cls.server.server_port);cls.server.allowed_hosts={cls.host};cls.server.token='test-token';cls.server.bridge=Fake();cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
    @classmethod
    def tearDownClass(cls):cls.server.shutdown();cls.server.server_close();cls.thread.join()
    def req(self,token='test-token',origin=None,host=None):
        c=http.client.HTTPConnection('127.0.0.1',self.server.server_port);headers={'Host':host or self.host,'Origin':origin or 'http://'+self.host,'Authorization':'Bearer '+token,'Content-Type':'application/json'};c.request('POST','/api/validate',json.dumps({'path':'Test:\\a.xex'}),headers);r=c.getresponse();body=r.read();status=r.status;c.close();return status,body
    def test_auth_and_origin(self):
        self.assertEqual(self.req(token='wrong')[0],401);self.assertEqual(self.req(origin='http://evil.example')[0],403);self.assertEqual(self.req(host='evil.example')[0],403)
    def test_valid_request(self):self.assertEqual(self.req()[0],200)
    def test_rte_browser_asset_is_served(self):
        connection=http.client.HTTPConnection('127.0.0.1',self.server.server_port)
        connection.request('GET','/rte.js',headers={'Host':self.host})
        response=connection.getresponse();body=response.read();connection.close()
        self.assertEqual(response.status,200)
        self.assertIn(b'function refreshRte()',body)
    def test_controller_browser_asset_is_served(self):
        connection=http.client.HTTPConnection('127.0.0.1',self.server.server_port)
        connection.request('GET','/controller.js',headers={'Host':self.host})
        response=connection.getresponse();body=response.read();connection.close()
        self.assertEqual(response.status,200)
        self.assertIn(b'function refreshControllerSupport()',body)
    def test_folder_transfer_asset_is_served(self):
        connection=http.client.HTTPConnection('127.0.0.1',self.server.server_port)
        connection.request('GET','/folder_transfer.js',headers={'Host':self.host})
        response=connection.getresponse();body=response.read();connection.close()
        self.assertEqual(response.status,200)
        self.assertIn(b'async function syncDashCovers()',body)
    def test_local_iso_inspector_is_served(self):
        connection=http.client.HTTPConnection('127.0.0.1',self.server.server_port)
        connection.request('GET','/iso.js',headers={'Host':self.host})
        response=connection.getresponse();body=response.read();connection.close()
        self.assertEqual(response.status,200)
        self.assertIn(b'const localIso=',body)
    def test_igdb_images_are_allowlisted_without_external_scripts(self):
        connection=http.client.HTTPConnection('127.0.0.1',self.server.server_port)
        connection.request('GET','/',headers={'Host':self.host})
        response=connection.getresponse();response.read();connection.close()
        policy=response.getheader('Content-Security-Policy')
        self.assertIn("img-src 'self' data: https://images.igdb.com",policy)
        self.assertIn("default-src 'self'",policy)
class Telemetry(unittest.TestCase):
    def test_projection_and_partial_sensors(self):
        s=sanitize_telemetry({'temperatures':{'cpu':58,'gpu':61.5,'edram':None,'motherboard':36,'cpu_key':'secret'},'current_title':{'executable':'Usb9:\\Apps\\default.xex','title_id':'abcdef12','serial':'secret'},'keyvault':'secret'})
        self.assertEqual(s['temperatures'],{'cpu':58,'gpu':61.5,'edram':None,'motherboard':36})
        self.assertEqual(s['current_title']['title_id'],'ABCDEF12')
        self.assertNotIn('secret',json.dumps(s))
    def test_bad_values_and_missing_plugin(self):
        for value in [None,True,'58',float('nan'),float('inf'),-1,0,126]:
            self.assertIsNone(sanitize_telemetry({'temperatures':{'cpu':value}})['temperatures']['cpu'])
        self.assertEqual(sanitize_telemetry({})['current_title'],{'executable':None,'title_id':None})
        self.assertIsNone(sanitize_telemetry({'current_title':{'executable':'bad\npath','title_id':'invalid'}})['current_title']['executable'])
    def test_status_includes_only_allowlist(self):
        b=Bridge('unused');b.adapter=lambda action:{'type':'Retail','kernel':'Unavailable','drives':['Usb9:\\'],'temperatures':{'cpu':50},'serial':'secret'}
        s=b.status();self.assertEqual(s['temperatures']['cpu'],50);self.assertNotIn('serial',s)
    def test_status_adds_only_safe_cached_title_name(self):
        b=Bridge('unused')
        b.adapter=lambda action:{'current_title':{'title_id':'41560817','executable':'USB0:\\Games\\default_mp.xex'}}
        b.discord_title=lambda:{'name':'Call of Duty: Modern Warfare 2'}
        self.assertEqual(b.status()['current_title']['name'],'Call of Duty: Modern Warfare 2')
        b.discord_title=lambda:{'name':'bad\nname'}
        self.assertNotIn('name',b.status()['current_title'])
    def test_open_console_object_without_live_reads_is_not_connected(self):
        b=Bridge('unused')
        b.adapter=lambda action:{'drives':[],'storage':{'source':'none','state':'FAILED'},
            'telemetry_fields':{'type':{'state':'OK'},'kernel':{'state':'CHANNEL_FAILED'},'executable':{'state':'CHANNEL_FAILED'}}}
        with self.assertRaises(BridgeDiagnostic) as caught:b.dispatch('connect',{'target':'192.168.12.141'})
        self.assertEqual(caught.exception.code,'CONSOLE_OPEN_FAILED')
        self.assertIsNone(b.target)
        self.assertEqual(b.recovery_hold['code'],'CONSOLE_OPEN_FAILED')
        self.assertFalse(b.recovery_warm_available)
    def test_live_telemetry_keeps_partial_storage_connection_available(self):
        b=Bridge('unused')
        b.adapter=lambda action:{'drives':[],'storage':{'source':'none','state':'FAILED'},
            'telemetry_fields':{'kernel':{'state':'OK','source':'xbdm'}}}
        self.assertEqual(b.dispatch('connect',{'target':'192.168.12.141'})['storage']['state'],'FAILED')
    def test_status_timeout_holds_writes_and_allows_one_confirmed_warm_reboot(self):
        b=Bridge('unused');b.target='demo';calls=[]
        def adapter(action,**kwargs):
            calls.append((action,kwargs))
            if action=='status':raise BridgeDiagnostic('ADAPTER_TIMEOUT','operation')
            return {'accepted':True,'mode':kwargs.get('mode')}
        b._adapter=adapter
        with self.assertRaises(BridgeDiagnostic) as caught:b.status()
        self.assertEqual(caught.exception.code,'ADAPTER_TIMEOUT')
        self.assertTrue(b.recovery_warm_available)
        self.assertTrue(b.dispatch('recovery/status',{})['warm_reboot_available'])
        with self.assertRaises(BridgeDiagnostic) as blocked:
            b.dispatch('console/notify',{'message':'blocked','confirmed':True})
        self.assertEqual(blocked.exception.code,'RECOVERY_REQUIRED')
        self.assertEqual([action for action,_ in calls],['status'])
        self.assertEqual(b.dispatch('console/power',{'mode':'warm','confirmed':True})['accepted'],True)
        self.assertFalse(b.recovery_warm_available)
        with self.assertRaises(BridgeDiagnostic) as retried:
            b.dispatch('console/power',{'mode':'warm','confirmed':True})
        self.assertEqual(retried.exception.code,'RECOVERY_REQUIRED')
        self.assertEqual([action for action,_ in calls],['status','power'])
    def test_status_open_failure_allows_the_same_guarded_warm_reboot(self):
        b=Bridge('unused');b.target='demo'
        b._adapter=lambda action,**kwargs:{'drives':[],'storage':{'source':'none','state':'FAILED'},'telemetry_fields':{}}
        with self.assertRaises(BridgeDiagnostic) as caught:b.status()
        self.assertEqual(caught.exception.code,'CONSOLE_OPEN_FAILED')
        self.assertTrue(b.recovery_warm_available)
    def test_default_connection_binds_resolved_target_without_exposing_it(self):
        b=Bridge('unused');b.plugin_unload_target='LivingRoom';b.plugin_unload_uncertain.add('xbox360stream.xex')
        b.adapter=lambda action:{'resolved_target':'LivingRoom','drives':['Usb9:\\'],'storage':{'source':'xdevkit','state':'OK'}}
        result=b.dispatch('connect',{'target':''})
        self.assertEqual(b.target,'LivingRoom')
        self.assertIn('xbox360stream.xex',b.plugin_unload_uncertain)
        self.assertNotIn('resolved_target',result)
    def test_default_connection_rejects_missing_or_invalid_resolved_target(self):
        for resolved in (None,'','bad/path'):
            b=Bridge('unused');b.plugin_unload_target='LivingRoom';b.plugin_unload_uncertain.add('xbox360stream.xex')
            b.adapter=lambda action:{'resolved_target':resolved,'storage':{'source':'xdevkit','state':'OK'}}
            with self.assertRaises(BridgeDiagnostic) as caught:b.dispatch('connect',{'target':''})
            self.assertEqual(caught.exception.code,'DEFAULT_CONSOLE_FAILED')
            self.assertIsNone(b.target)
            self.assertIn('xbox360stream.xex',b.plugin_unload_uncertain)
    def test_connection_toast_waits_for_stable_title_and_sends_once(self):
        b=Bridge('unused');calls=[]
        title={'executable':'\\Device\\Flash\\lhelper.xex','title_id':'F5D10000'}
        b.adapter=lambda action:{'storage':{'source':'xdevkit','state':'OK'},
            'plugin_support':{'observed':[],'jrpc':'responding'},'current_title':title}
        b._adapter=lambda action,**kwargs:(calls.append((action,kwargs)) or {'accepted':True})
        with patch('server.time.monotonic',return_value=100):
            result=b.dispatch('connect',{'target':'LivingRoom'})
        self.assertEqual(result['connection_toast'],'pending')
        with patch('server.time.monotonic',return_value=120):b.status()
        self.assertEqual(calls,[])
        title['executable']='dash.xex'
        with patch('server.time.monotonic',return_value=101):b.status()
        with patch('server.time.monotonic',return_value=105):b.status()
        self.assertEqual(calls,[])
        with patch('server.time.monotonic',return_value=106):result=b.status()
        self.assertEqual(calls,[('notify',{'message':'Nebulah Link connected','icon':1})])
        self.assertEqual(result['connection_toast'],'accepted')
        b.status()
        self.assertEqual(b.dispatch('connect',{'target':'LivingRoom'})['connection_toast'],'already-sent')
        self.assertEqual(len(calls),1)
        self.assertEqual(b.target,'LivingRoom')
    def test_boot_connection_defers_companion_file_cleanup(self):
        b=Bridge('unused')
        title={'executable':'\\Device\\Flash\\lhelper.xex','title_id':'F5D10000'}
        b.adapter=lambda action:{'storage':{'source':'xdevkit','state':'OK'},'current_title':title}
        with patch('plugin_adapter.NeighborhoodPluginAdapter.cleanup_companion_runs',return_value={'removed':1,'pending':0}) as cleanup:
            self.assertEqual(b.dispatch('connect',{'target':'LivingRoom'})['companion_cleanup'],{'state':'deferred'})
            cleanup.assert_not_called()
            title['executable']='dash.xex'
            self.assertEqual(b.dispatch('connect',{'target':'LivingRoom'})['companion_cleanup'],{'removed':1,'pending':0})
            cleanup.assert_called_once()
    def test_failed_console_toast_does_not_undo_connection(self):
        b=Bridge('unused')
        b.adapter=lambda action:{'storage':{'source':'xdevkit','state':'OK'},
            'plugin_support':{'observed':['jrpc2.xex'],'jrpc':'responding'},
            'current_title':{'executable':'dash.xex'}}
        def fail(action,**kwargs):raise BridgeDiagnostic('ADAPTER_TIMEOUT')
        b._adapter=fail
        with patch('server.time.monotonic',return_value=100):result=b.dispatch('connect',{'target':'LivingRoom'})
        self.assertEqual(result['connection_toast'],'pending')
        with patch('server.time.monotonic',return_value=105):result=b.status()
        self.assertEqual(result['connection_toast'],'unconfirmed')
        self.assertEqual(b.target,'LivingRoom')
        self.assertIsNone(b.recovery_hold)
        self.assertEqual(b.dispatch('connect',{'target':'LivingRoom'})['connection_toast'],'already-sent')
    def test_boot_connection_waits_for_jrpc_to_respond(self):
        b=Bridge('unused');calls=[]
        support={'jrpc':'rejected'}
        b.adapter=lambda action:{'storage':{'source':'xdevkit','state':'OK'},
            'plugin_support':support,'current_title':{'executable':'dash.xex'}}
        b._adapter=lambda action,**kwargs:(calls.append(action) or {'accepted':True})
        with patch('server.time.monotonic',return_value=100):
            self.assertEqual(b.dispatch('connect',{'target':'LivingRoom'})['connection_toast'],'unavailable')
        with patch('server.time.monotonic',return_value=106):b.status()
        self.assertEqual(calls,[])
        support['jrpc']='responding'
        with patch('server.time.monotonic',return_value=107):
            self.assertEqual(b.status()['connection_toast'],'accepted')
        self.assertEqual(calls,['notify'])

class PrivateConsent(unittest.TestCase):
    def make_bridge(self):
        b=Fake();b.calls=[]
        def adapter(action,**kwargs):
            b.calls.append(action)
            return {'cpu_key':'1234567890abcdef1234567890abcdef','drives':[]}
        b.adapter=adapter
        return b
    def test_prepare_and_missing_consent_never_read(self):
        b=self.make_bridge();v=b.dispatch('cpu-key/prepare',{})
        for payload in ({},{'confirmed':False},{'confirmed':'true'},{'confirmed':True}):
            with self.assertRaises(ValueError):b.dispatch('cpu-key/reveal',payload)
        self.assertEqual(b.calls,[])
        self.assertIn('confirmation_ticket',v)
    def test_confirm_reads_once_and_replay_fails(self):
        b=self.make_bridge();v=b.dispatch('cpu-key/prepare',{});payload={**v,'confirmed':True}
        self.assertEqual(len(b.dispatch('cpu-key/reveal',payload)['cpu_key']),32)
        with self.assertRaises(ValueError):b.dispatch('cpu-key/reveal',payload)
        self.assertEqual(b.calls,['cpu-key'])
    def test_expiry_and_reconnect_invalidate(self):
        b=self.make_bridge();v=b.dispatch('cpu-key/prepare',{});b.private_tickets[v['confirmation_ticket']]=0
        with self.assertRaises(ValueError):b.dispatch('cpu-key/reveal',{**v,'confirmed':True})
        v=b.dispatch('cpu-key/prepare',{});b.dispatch('connect',{'target':'other'})
        with self.assertRaises(ValueError):b.dispatch('cpu-key/reveal',{**v,'confirmed':True})
        self.assertNotIn('cpu-key',b.calls)
    def test_status_never_returns_key(self):
        b=self.make_bridge();self.assertNotIn('cpu_key',b.status());self.assertEqual(b.calls,['status'])
    def test_invalid_key_fails_closed(self):
        b=self.make_bridge();b.adapter=lambda action:{'cpu_key':'not a key'};v=b.dispatch('cpu-key/prepare',{})
        with self.assertRaises(ValueError):b.dispatch('cpu-key/reveal',{**v,'confirmed':True})

if __name__=='__main__':unittest.main()

