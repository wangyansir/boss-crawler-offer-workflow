import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
from llm import client
from llm.config import LLMConfig


class CodexTransportTests(unittest.TestCase):
    def test_uses_authenticated_cli_without_api_key(self):
        events = [
            {'type': 'item.completed', 'item': {'type': 'agent_message',
                                                   'text': '{"ok": true}'}},
            {'type': 'turn.completed', 'usage': {'input_tokens': 12,
                                                   'output_tokens': 4}},
        ]
        completed = SimpleNamespace(returncode=0,
                                    stdout='\n'.join(json.dumps(x) for x in events),
                                    stderr='')
        cfg = LLMConfig(protocol='codex', api_key='', model='default')
        with patch('shutil.which', return_value='codex.exe'), \
                patch.object(client.subprocess, 'run', return_value=completed) as run:
            content, usage = client._post_codex(
                cfg, [{'role': 'user', 'content': '只返回 JSON'}], True)

        self.assertEqual(content, '{"ok": true}')
        self.assertEqual(usage, {'prompt_tokens': 12, 'completion_tokens': 4,
                                 'total_tokens': 16})
        args, kwargs = run.call_args
        self.assertIn('--ephemeral', args[0])
        self.assertIn('--sandbox', args[0])
        self.assertEqual(kwargs['input'].splitlines()[0], '[user]')
        self.assertNotIn('OPENAI_API_KEY', kwargs['env'])


if __name__ == '__main__':
    unittest.main()
