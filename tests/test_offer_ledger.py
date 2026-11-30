import os
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
from resume_matcher.application_ledger import register_screened, reserve, seen_job_ids, set_status, status_for


class OfferLedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old = os.environ.get('BOSS_APPLICATION_LEDGER_PATH')
        os.environ['BOSS_APPLICATION_LEDGER_PATH'] = str(Path(self.temp.name) / 'ledger.sqlite3')

    def tearDown(self):
        if self.old is None:
            os.environ.pop('BOSS_APPLICATION_LEDGER_PATH', None)
        else:
            os.environ['BOSS_APPLICATION_LEDGER_PATH'] = self.old
        self.temp.cleanup()

    def test_register_status_history_and_duplicate_send_reservation(self):
        item = {'link': 'https://zhipin.com/job/1', '公司': '示例科技', '职位': '实习生',
                '城市': '杭州', 'employment_type': 'internship', 'channel': 'campus'}
        self.assertEqual(register_screened([item], 'run-1'), 1)
        self.assertIn('https://zhipin.com/job/1', seen_job_ids())
        set_status(item['link'], 'shortlisted', '用户选中')
        reserved, blocked = reserve([item], 'run-1')
        self.assertEqual(len(reserved), 1)
        self.assertEqual(blocked, [])
        blocked_reserved, blocked_again = reserve([item], 'run-2')
        self.assertEqual(blocked_reserved, [])
        self.assertEqual(blocked_again[0][1], 'in_progress')
        self.assertEqual(status_for(item['link']), 'in_progress')
        set_status(item['link'], 'contact_sent', '已确认并发送')
        self.assertEqual(status_for(item['link']), 'sent')


if __name__ == '__main__':
    unittest.main()
