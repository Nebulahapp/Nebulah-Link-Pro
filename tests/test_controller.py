"""Controller API validation stays separate from hardware compatibility proof."""
import unittest
from unittest.mock import Mock
from test_game_candidates import Console
from plugin_adapter import NeighborhoodPluginAdapter
from diagnostics import BridgeDiagnostic


class ControllerConsole(Console):
    def __init__(self):
        super().__init__()
        self.protocol = 4
        self.available = True
        self.pulses = []

    def adapter(self, action, **kwargs):
        self.calls.append(action)
        if action == 'component-probe':
            return {'ready': True, 'protocol': self.protocol}
        if action == 'component-input-probe':
            return {'available': self.available}
        if action == 'component-input-pulse':
            self.pulses.append(kwargs['buttons'])
            return {'accepted': True}
        return super().adapter(action, **kwargs)


class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.bridge = ControllerConsole()
        self.addCleanup(self.bridge.test_workspace.cleanup)
        self.addCleanup(self.bridge.companion.reset)

    def test_pulse_requires_compatible_input_capability_and_one_known_button(self):
        self.assertTrue(self.bridge.dispatch('controller/capabilities', {})['available'])
        self.assertEqual(self.bridge.dispatch('controller/pulse', {'button': 'down'}), {'accepted': True})
        self.assertEqual(self.bridge.pulses, [0x0002])
        for invalid in ({'button': 'guide'}, {'button': 'A'}, {'button': 'down', 'buttons': 0xffff}, {}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.bridge.dispatch('controller/pulse', invalid)
        self.assertEqual(self.bridge.pulses, [0x0002])
        for protocol, ready in ((3, True), (4, False)):
            self.bridge.protocol, self.bridge.available = protocol, ready
            self.assertFalse(self.bridge.dispatch('controller/capabilities', {})['available'])
            with self.assertRaises(ValueError):
                self.bridge.dispatch('controller/pulse', {'button': 'a'})
        self.assertEqual(self.bridge.pulses, [0x0002])

    def test_active_companion_cannot_be_unloaded(self):
        bridge=Mock()
        bridge.adapter.side_effect=lambda action: ({'name':'NebulahCompanion.xex','protocol':4}
            if action=='component-probe' else {'active':True})
        adapter=NeighborhoodPluginAdapter(bridge)
        with self.assertRaisesRegex(ValueError,'Cold reboot'):
            adapter.assert_controller_inactive('NebulahCompanion.xex')

        bridge.adapter.side_effect=lambda action: ({'name':'NebulahCompanion.xex','protocol':4}
            if action=='component-probe' else {'active':False})
        adapter.assert_controller_inactive('NebulahCompanion.xex')
        bridge.adapter.side_effect=OSError('probe failed')
        with self.assertRaisesRegex(ValueError,'Cold reboot'):
            adapter.assert_controller_inactive('NebulahCompanion.xex')

    def test_component_stop_releases_active_hook_before_unload(self):
        bridge=Mock()
        active=[True]
        def respond(action, **kwargs):
            if action == 'component-probe':
                return {'name':'NebulahCompanion.xex','protocol':4}
            if action == 'component-input-probe':
                return {'active':active[0]}
            if action == 'component-input-stop':
                active[0]=False
                return {'stopped':True}
            raise AssertionError(action)
        bridge.adapter.side_effect=respond
        NeighborhoodPluginAdapter(bridge).stop_controller('NebulahCompanion.xex')
        self.assertEqual([item.args[0] for item in bridge.adapter.call_args_list],
                         ['component-probe','component-input-probe','component-input-stop'])

    def test_virtual_binding_error_is_actionable(self):
        original=self.bridge.adapter
        def disconnected(action, **kwargs):
            if action=='component-input-pulse':
                raise BridgeDiagnostic('ADAPTER_OPERATION_FAILED','module',phase='module-result',module_status='0x0000B105')
            return original(action,**kwargs)
        self.bridge.adapter=disconnected
        with self.assertRaisesRegex(ValueError,'Virtual controller binding was not confirmed'):
            self.bridge.dispatch('controller/pulse',{'button':'down'})


if __name__ == '__main__':
    unittest.main()

