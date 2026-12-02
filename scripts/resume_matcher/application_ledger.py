"""Local offer workflow ledger, sharing the crawler's application database."""
import os
import sqlite3
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .config import OUTPUT_DIR

JOB_STATUSES = {
    'screened', 'needs_review', 'shortlisted', 'contact_pending', 'contact_sent',
    'applied', 'reply_received', 'interview', 'rejected', 'withdrawn', 'offer', 'closed',
    'send_status_unknown', 'not_selected',
}


def job_id(link):
    parts = urlsplit((link or '').strip())
    query = [(key, value) for key, value in parse_qsl(parts.query, keep_blank_values=True)
             if key.lower() not in {'from', 'source', 'sid', 'scene', 'utm_source',
                                    'utm_medium', 'utm_campaign'}]
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip('/'),
                       urlencode(query, doseq=True), ''))


def ledger_path():
    return os.environ.get('BOSS_APPLICATION_LEDGER_PATH') or os.path.join(
        OUTPUT_DIR, 'application_ledger.sqlite3')


def _connect():
    path = ledger_path()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    db = sqlite3.connect(path, timeout=30)
    db.execute('''CREATE TABLE IF NOT EXISTS applications (
        job_id TEXT PRIMARY KEY, company TEXT NOT NULL, position TEXT NOT NULL,
        status TEXT NOT NULL, run_dir TEXT NOT NULL,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )''')
    db.execute('''CREATE TABLE IF NOT EXISTS job_records (
        job_id TEXT PRIMARY KEY, link TEXT NOT NULL, company TEXT NOT NULL DEFAULT '',
        position TEXT NOT NULL DEFAULT '', city TEXT NOT NULL DEFAULT '',
        employment_type TEXT NOT NULL DEFAULT 'unknown', channel TEXT NOT NULL DEFAULT 'unspecified',
        status TEXT NOT NULL DEFAULT 'screened', first_seen TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        last_seen TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, run_dir TEXT NOT NULL DEFAULT ''
    )''')
    db.execute('''CREATE TABLE IF NOT EXISTS job_events (
        event_id INTEGER PRIMARY KEY AUTOINCREMENT, job_id TEXT NOT NULL,
        old_status TEXT, new_status TEXT NOT NULL,
        changed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, note TEXT DEFAULT ''
    )''')
    return db


def seen_job_ids():
    db = _connect()
    try:
        return ({row[0] for row in db.execute('SELECT job_id FROM job_records')} |
                {row[0] for row in db.execute('SELECT job_id FROM applications')})
    finally:
        db.close()


def import_legacy_applications(source_path):
    """Import the old BOSS applications table without overwriting newer records."""
    source_path = os.path.abspath(source_path)
    source = sqlite3.connect('file:%s?mode=ro' % source_path.replace('\\', '/'), uri=True)
    destination = _connect()
    imported = 0
    skipped = 0
    status_map = {
        'sent': ('sent', 'contact_sent'),
        'applied': ('sent', 'contact_sent'),
        'in_progress': ('needs_review', 'send_status_unknown'),
        'needs_review': ('needs_review', 'send_status_unknown'),
        'no_chat': ('needs_review', 'needs_review'),
        'send_status_unknown': ('needs_review', 'send_status_unknown'),
    }
    try:
        columns = {row[1] for row in source.execute('PRAGMA table_info(applications)')}
        required = {'job_id', 'company', 'position', 'status', 'run_dir'}
        if not required.issubset(columns):
            raise ValueError('旧台账 applications 表字段不完整')
        rows = source.execute('SELECT job_id, company, position, status, run_dir FROM applications')
        destination.execute('BEGIN IMMEDIATE')
        for link, company, position, old_status, old_run in rows:
            key = job_id(link)
            if not key or not key.startswith(('http://', 'https://')):
                skipped += 1
                continue
            exists = destination.execute(
                'SELECT 1 FROM job_records WHERE job_id=? UNION '
                'SELECT 1 FROM applications WHERE job_id=? LIMIT 1', (key, key)
            ).fetchone()
            if exists:
                skipped += 1
                continue
            app_status, job_status = status_map.get(str(old_status),
                                                     ('needs_review', 'send_status_unknown'))
            run_dir = 'legacy-import:%s' % (old_run or 'unknown')
            destination.execute('''INSERT INTO applications
                (job_id, company, position, status, run_dir)
                VALUES (?, ?, ?, ?, ?)''',
                (key, str(company or ''), str(position or ''), app_status, run_dir))
            destination.execute('''INSERT INTO job_records
                (job_id, link, company, position, status, run_dir)
                VALUES (?, ?, ?, ?, ?, ?)''',
                (key, key, str(company or ''), str(position or ''), job_status, run_dir))
            destination.execute('''INSERT INTO job_events
                (job_id, old_status, new_status, note) VALUES (?, NULL, ?, ?)''',
                (key, job_status, '从旧版 BOSS 台账迁移，原状态=%s' % old_status))
            imported += 1
        destination.commit()
    except BaseException:
        destination.rollback()
        raise
    finally:
        source.close()
        destination.close()
    return {'imported': imported, 'skipped': skipped}


def register_screened(items, run_dir):
    """Register screened/review jobs without changing an existing job's status."""
    db = _connect()
    inserted = 0
    try:
        for item in items:
            key = job_id(item.get('link'))
            if not key:
                continue
            company = str(item.get('公司') or item.get('company') or '')
            position = str(item.get('职位') or item.get('position') or '')
            city = str(item.get('城市') or item.get('city') or '')
            employment_type = str(item.get('employment_type') or 'unknown')
            channel = str(item.get('channel') or 'unspecified')
            row = db.execute('SELECT status FROM job_records WHERE job_id=?', (key,)).fetchone()
            if row:
                db.execute('''UPDATE job_records SET last_seen=CURRENT_TIMESTAMP, run_dir=?,
                    company=CASE WHEN company='' THEN ? ELSE company END,
                    position=CASE WHEN position='' THEN ? ELSE position END
                    WHERE job_id=?''', (run_dir, company, position, key))
                continue
            db.execute('''INSERT INTO job_records
                (job_id, link, company, position, city, employment_type, channel, status, run_dir)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                (key, item.get('link'), company, position, city, employment_type,
                 channel, item.get('screen_status', 'screened'), run_dir))
            db.execute('INSERT INTO job_events(job_id, old_status, new_status, note) VALUES (?, NULL, ?, ?)',
                       (key, item.get('screen_status', 'screened'), '首次筛选登记'))
            inserted += 1
        db.commit()
    finally:
        db.close()
    return inserted


def status_for(link):
    key = job_id(link)
    if not key:
        return None
    db = _connect()
    try:
        row = db.execute('SELECT status FROM applications WHERE job_id=?', (key,)).fetchone()
        return row[0] if row else None
    finally:
        db.close()


def reserve(items, run_dir):
    """Atomically reserve posts before any external message is sent."""
    reserved, blocked = [], []
    db = _connect()
    try:
        db.execute('BEGIN IMMEDIATE')
        for item in items:
            key = job_id(item.get('link'))
            if not key:
                blocked.append((item, '缺少岗位链接'))
                continue
            try:
                db.execute('''INSERT INTO applications(job_id, company, position, status, run_dir)
                    VALUES (?, ?, ?, ?, ?)''',
                    (key, str(item.get('公司') or item.get('company') or ''),
                     str(item.get('职位') or item.get('position') or ''), 'in_progress', run_dir))
                reserved.append(item)
                _change_job_status(db, key, 'contact_pending', '已开始执行已确认的联系动作', run_dir)
            except sqlite3.IntegrityError:
                row = db.execute('SELECT status FROM applications WHERE job_id=?', (key,)).fetchone()
                blocked.append((item, row[0] if row else '已登记'))
        db.commit()
    finally:
        db.close()
    return reserved, blocked


def _change_job_status(db, key, status, note='', run_dir=''):
    if status not in JOB_STATUSES and status not in {'in_progress', 'sent', 'needs_review'}:
        raise ValueError('不支持的岗位状态: %s' % status)
    row = db.execute('SELECT status FROM job_records WHERE job_id=?', (key,)).fetchone()
    old = row[0] if row else None
    if row:
        db.execute('UPDATE job_records SET status=?, run_dir=?, last_seen=CURRENT_TIMESTAMP WHERE job_id=?',
                   (status, run_dir, key))
    else:
        db.execute('''INSERT INTO job_records(job_id, link, status, run_dir)
                      VALUES (?, ?, ?, ?)''', (key, key, status, run_dir))
    if old != status:
        db.execute('INSERT INTO job_events(job_id, old_status, new_status, note) VALUES (?, ?, ?, ?)',
                   (key, old, status, note))


def set_status(link, status, note='', run_dir=''):
    key = job_id(link)
    if not key:
        raise ValueError('岗位链接不能为空')
    db = _connect()
    try:
        _change_job_status(db, key, status, note, run_dir)
        if status in {'contact_pending', 'contact_sent', 'applied', 'send_status_unknown'}:
            row = db.execute('SELECT company, position FROM job_records WHERE job_id=?', (key,)).fetchone()
            company, position = row if row else ('', '')
            app_status = {
                'contact_pending': 'in_progress', 'contact_sent': 'sent',
                'applied': 'applied', 'send_status_unknown': 'needs_review',
            }[status]
            db.execute('''INSERT INTO applications(job_id, company, position, status, run_dir)
                          VALUES (?, ?, ?, ?, ?)
                          ON CONFLICT(job_id) DO UPDATE SET status=excluded.status,
                          run_dir=excluded.run_dir, updated_at=CURRENT_TIMESTAMP''',
                       (key, company, position, app_status, run_dir))
        db.commit()
    finally:
        db.close()


def record_results(results, run_dir):
    db = _connect()
    try:
        for result in results:
            job = result.get('job') or {}
            key = job_id(job.get('link') or result.get('link'))
            if not key:
                continue
            status = result.get('status') or 'unknown'
            if result.get('greeting_verified') and result.get('attachment_sent') is False:
                status = 'sent_attachment_failed'
            elif result.get('greeting_verified') or status == 'applied':
                status = 'sent'
            elif status in ('partial', 'unknown'):
                status = 'send_status_unknown'
            elif status not in ('error', 'no_chat', 'no_button'):
                status = 'send_status_unknown'
            db.execute('''UPDATE applications SET status=?, run_dir=?, updated_at=CURRENT_TIMESTAMP
                          WHERE job_id=?''', (status, run_dir, key))
            job_status = 'contact_sent' if status == 'sent' else 'send_status_unknown'
            _change_job_status(db, key, job_status, '联系结果：%s' % status, run_dir)
        db.commit()
    finally:
        db.close()


def mark_send_status_unknown(items, run_dir, note='发送过程未返回结果，请人工核对'):
    """Close reservations whose delivery state cannot be established."""
    db = _connect()
    try:
        for item in items:
            key = job_id(item.get('link'))
            if not key:
                continue
            row = db.execute('SELECT status FROM applications WHERE job_id=?', (key,)).fetchone()
            if not row or row[0] != 'in_progress':
                continue
            db.execute('''UPDATE applications SET status='needs_review', run_dir=?,
                          updated_at=CURRENT_TIMESTAMP WHERE job_id=?''', (run_dir, key))
            _change_job_status(db, key, 'send_status_unknown', note, run_dir)
        db.commit()
    finally:
        db.close()
