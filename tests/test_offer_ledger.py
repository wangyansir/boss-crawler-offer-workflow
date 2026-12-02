import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
from resume_matcher.application_ledger import (
    job_id, mark_send_status_unknown, register_screened, reserve, seen_job_ids,
    set_status, status_for, import_legacy_applications,
)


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

    def test_job_identity_preserves_role_id_query_but_drops_tracking(self):
        first = 'https://jobs.example/detail?id=A&utm_source=test'
        same = 'https://jobs.example/detail?id=A&from=search'
        other = 'https://jobs.example/detail?id=B'
        self.assertEqual(job_id(first), job_id(same))
        self.assertNotEqual(job_id(first), job_id(other))

    def test_interrupted_send_is_unknown_and_stays_blocked(self):
        item = {'link': 'https://zhipin.com/job/partial', '公司': '示例', '职位': '实习生'}
        reserved, blocked = reserve([item], 'run-1')
        self.assertEqual(len(reserved), 1)
        self.assertEqual(blocked, [])
        mark_send_status_unknown(reserved, 'run-1', '测试中断')
        self.assertEqual(status_for(item['link']), 'needs_review')
        second, blocked_again = reserve([item], 'run-2')
        self.assertEqual(second, [])
        self.assertEqual(blocked_again[0][1], 'needs_review')

    def test_legacy_import_is_idempotent_and_blocks_uncertain_rows(self):
        source = Path(self.temp.name) / 'legacy.sqlite3'
        db = sqlite3.connect(source)
        db.execute('''CREATE TABLE applications (
            job_id TEXT PRIMARY KEY, company TEXT NOT NULL, position TEXT NOT NULL,
            status TEXT NOT NULL, run_dir TEXT NOT NULL)''')
        db.executemany('INSERT INTO applications VALUES (?, ?, ?, ?, ?)', [
            ('https://www.zhipin.com/job/sent-1', '甲公司', '电气实习生', 'sent', 'old-run'),
            ('https://www.zhipin.com/job/uncertain-1', '乙公司', '硬件实习生', 'in_progress', 'old-run'),
        ])
        db.commit()
        db.close()
        self.assertEqual(import_legacy_applications(source), {'imported': 2, 'skipped': 0})
        self.assertEqual(import_legacy_applications(source), {'imported': 0, 'skipped': 2})
        self.assertIn('https://www.zhipin.com/job/sent-1', seen_job_ids())
        self.assertIn('https://www.zhipin.com/job/uncertain-1', seen_job_ids())
        self.assertEqual(status_for('https://www.zhipin.com/job/sent-1'), 'sent')
        self.assertEqual(status_for('https://www.zhipin.com/job/uncertain-1'), 'needs_review')


if __name__ == '__main__':
    unittest.main()
