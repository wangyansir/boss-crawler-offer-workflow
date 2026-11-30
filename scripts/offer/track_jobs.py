#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Read and update job progress in the same local SQLite ledger as BOSS sending."""
import argparse
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
from resume_matcher.application_ledger import JOB_STATUSES, _connect, set_status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ledger', help='默认复用 BOSS_APPLICATION_LEDGER_PATH / assets/application_ledger.sqlite3')
    sub = parser.add_subparsers(dest='command', required=True)
    change = sub.add_parser('set', help='更新状态并记录历史事件')
    change.add_argument('--link', required=True)
    change.add_argument('--status', required=True, choices=sorted(JOB_STATUSES))
    change.add_argument('--note', default='')
    change.add_argument('--run-dir', default='')
    summary = sub.add_parser('summary', help='按状态统计本地岗位')
    summary.add_argument('--limit', type=int, default=20)
    show = sub.add_parser('show', help='查看岗位与最近状态变化')
    show.add_argument('--link', required=True)
    args = parser.parse_args()
    if args.ledger:
        import os
        os.environ['BOSS_APPLICATION_LEDGER_PATH'] = args.ledger
    if args.command == 'set':
        set_status(args.link, args.status, args.note, args.run_dir)
        print('✅ 状态已记录：%s' % args.status)
        return 0
    db = _connect()
    try:
        if args.command == 'summary':
            rows = db.execute('''SELECT status, COUNT(*) FROM job_records
                                 GROUP BY status ORDER BY COUNT(*) DESC, status''').fetchall()
            print('岗位总数：%d' % sum(row[1] for row in rows))
            for status, count in rows:
                print('%-22s %d' % (status, count))
            print('\n最近岗位：')
            recent = db.execute('''SELECT company, position, city, employment_type, status, link
                                   FROM job_records ORDER BY last_seen DESC LIMIT ?''',
                                (max(1, min(args.limit, 200)),)).fetchall()
            for company, position, city, emp_type, status, link in recent:
                print('%s | %s | %s | %s | %s | %s' %
                      (company, position, city, emp_type, status, link))
            return 0
        from resume_matcher.application_ledger import job_id
        key = job_id(args.link)
        row = db.execute('SELECT company, position, city, employment_type, channel, status, link '
                         'FROM job_records WHERE job_id=?', (key,)).fetchone()
        if not row:
            print('没有找到该岗位记录')
            return 1
        print('岗位：%s | %s | %s | %s | %s' % row[:5])
        print('状态：%s' % row[5])
        print('链接：%s' % row[6])
        for event in db.execute('''SELECT old_status, new_status, changed_at, note
                                   FROM job_events WHERE job_id=? ORDER BY event_id''', (key,)):
            print('%s → %s | %s | %s' % (event[0] or '（初始）', event[1], event[2], event[3] or ''))
        return 0
    finally:
        db.close()


if __name__ == '__main__':
    raise SystemExit(main())
