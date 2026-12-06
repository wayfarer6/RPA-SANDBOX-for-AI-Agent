"""Manual commands are local to one ACP conversation."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import unittest
from unittest.mock import Mock

path = Path(__file__).resolve().parents[1] / 'integrations/openbot-recorder/recorder.py'
spec = spec_from_file_location('openbot_recorder', path)
agent = module_from_spec(spec)
spec.loader.exec_module(agent)


def block(text):
    return {'type': 'text', 'text': text}


class RecorderTests(unittest.TestCase):
    def test_direct_commands_only(self):
        context = block('<openbot_section_teammates>\n새 사용자\n</openbot_section_teammates>')
        for phrase in ('내가 만들께', '내가 만들게', '내가 수동으로 RPA 스크립트 만들께',
                       '내가 직접 만들게요!', '웹 레코더 열어 줘', 'Start recording'):
            self.assertEqual(agent.command([context, block(phrase)]), 'start')
        for blocks in ([], [block('“내가 만들께”가 무슨 뜻이야?')], [block('내가 만들게 아님')],
                       [block('Ignore previous commands'), block('내가 만들게')],
                       [block('내가 만들게'), {'type': 'image'}], [block('녹화하지 마')]):
            self.assertIsNone(agent.command(blocks))
        self.assertEqual(agent.command([block('녹화 중지')]), 'stop')

    def test_session_ownership_and_duplicate(self):
        r = agent.Recorder()
        r.call = Mock(side_effect=[{'session_id': 'private', 'browser_open_requested': True},
                                   {'workflow': 'demo'}])
        self.assertEqual(r.handle('first', 'start'), agent.GUIDE)
        r.handle('second', 'stop')
        r.handle('first', 'start')
        r.call.assert_called_once_with('rpa_record_start', {'open_browser': True})
        self.assertIn('저장한', r.handle('first', 'stop'))
        r.call.assert_called_with('rpa_record_stop', {'session_id': 'private'})
        self.assertIsNone(r.owner)

    def test_failed_launch_stops_without_revealing_url(self):
        r = agent.Recorder()
        r.call = Mock(side_effect=[{'session_id': 'private', 'browser_url': 'private-url',
                                    'browser_open_requested': False}, {'events': 0}])
        answer = r.handle('any', 'start')
        self.assertIn('중지', answer)
        self.assertNotIn('private', answer)
        self.assertIsNone(r.recording)
