"""Safety contracts for adaptive demo capture, without a VNC server."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from agent_driver import BankAgent, engine


class CaptureContracts(unittest.TestCase):
    def test_missing_or_ambiguous_digits_send_no_clicks(self):
        for lines in ([], [{'text':'1','confidence':1,'xyxy':[1,1,2,2]}] * 2):
            agent = object.__new__(BankAgent)
            agent.screen = Mock(return_value={'lines':lines,'bbox':[690,180,550,800]})
            agent.author = Mock()
            agent.input = Mock()
            with self.assertRaises(RuntimeError):
                agent.demo_keypad(otp=True,submit='Send transfer')
            agent.author._send.assert_not_called()
            agent.input.assert_called_once_with('move', x=1600, y=900)

    def test_generated_replay_pauses_instead_of_reusing_shuffled_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            recorder = engine.Recorder(tmp,metadata={'title':'Synthetic keypad contract'})
            recorder.set_resolution(1920,1080)
            recorder.add_vkbd_region('demo_otp',700,400,300,200)
            recorder.begin_credential('otp','DEMO_OTP','Public synthetic demo code')
            recorder.record_pointer(1,750,450)
            recorder.record_pointer(0,750,450)
            recorder.end_credential()
            result=recorder.finalize()
            script=(Path(result['dir'])/(result['name']+'.py')).read_text()
            body=script[script.index('def replay('):]
            self.assertIn('wait_for_virtual_keyboard_input',body)
            self.assertNotIn('mouse_click(',body)
            self.assertNotIn('mouse_down(',body)


if __name__=='__main__':
    unittest.main()
