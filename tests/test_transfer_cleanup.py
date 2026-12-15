"""Explicit cleanup trial for generated remote upload partials."""
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bridge"))
from companion import Companion
from server import Bridge


class TransferCleanup(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.workspace = Path(temporary.name) / 'companion.sqlite3'

    def test_cleanup_requires_exact_failed_upload_and_confirmation(self):
        deleted=[]
        bridge=Bridge("fixture")
        bridge.target='console'
        bridge.drives=['Hdd1:\\']
        bridge._adapter=lambda action, **data: deleted.append((action,data)) or {'ok':True}
        companion=Companion(bridge,self.workspace)
        bridge.companion=companion
        companion.transfer={
            'id':'job1','direction':'upload','path':'Hdd1:\\game.bin','state':'cancelled',
            'remote_attempted':True,'temporary':'Hdd1:\\nb-0123456789abcdef01234567.part',
            'size':10,'offset':4,'hash':None,'phase':'sending','started':0,
        }
        with self.assertRaises(Exception):
            bridge.dispatch('transfer/cleanup',{'id':'job1','confirmed':False,'recovery_confirmed':True})
        result=bridge.dispatch('transfer/cleanup',{'id':'job1','path':'Hdd1:\\nb-0123456789abcdef01234567.part','confirmed':True,'recovery_confirmed':True})
        self.assertTrue(result['partial_cleaned'])
        self.assertEqual(deleted[0][0],'delete-file')
        self.assertEqual(deleted[0][1]['path'],companion.transfer['temporary'])

    def test_cleanup_is_blocked_for_download_or_active_job(self):
        bridge=Bridge('fixture');bridge.target='console';bridge.drives=['Hdd1:\\'];companion=Companion(bridge,self.workspace)
        bridge.companion=companion
        companion.transfer={'id':'job2','direction':'download','state':'failed','remote_attempted':False,'temporary':None}
        with self.assertRaises(Exception):
            bridge.dispatch('transfer/cleanup',{'id':'job2','confirmed':True,'recovery_confirmed':True})

