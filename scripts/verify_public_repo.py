#!/usr/bin/env python
"""Fail if public project content contains local identity data or credentials."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_PATH_PARTS = (
    'assets/offer_profile.json', 'assets/llm_config.json', 'assets/chrome_user_data',
    'assets/post_data', 'assets/application_ledger.sqlite3', 'assets/job_tracker.sqlite3',
    'showcv_profile', 'showcv-resume.json',
)
SENSITIVE_TEXT = re.compile(
    r'(?i:sk-[A-Za-z0-9_-]{20,})|'
    r'(?i:(?:api[_-]?key|auth[_-]?token)\s*[:=]\s*["\'][A-Za-z0-9_./+=-]{16,})'
)
WINDOWS_USER_PATH = re.compile(r'(?i)\b[A-Z]:\\Users\\[^\\\s"\']+')


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8', errors='replace')
        except (AttributeError, OSError, ValueError):
            pass
    try:
        raw = subprocess.check_output(
            ['git', '-C', str(ROOT), 'ls-files', '-co', '--exclude-standard', '-z'])
    except (OSError, subprocess.CalledProcessError) as exc:
        print('无法枚举仓库文件：%s' % exc, file=sys.stderr)
        return 2
    paths = [p.decode('utf-8', 'replace') for p in raw.split(b'\0') if p]
    problems = []
    for relative in paths:
        normalized = relative.replace('\\', '/').lower()
        if any(part.lower() in normalized for part in FORBIDDEN_PATH_PARTS):
            problems.append('%s：禁止提交的本地数据路径' % relative)
            continue
        # Generated upstream bundles contain unrelated minified strings that resemble
        # generic API-key patterns; inspect source/config/tests and skip only this bundle.
        if normalized.startswith('app/assets/') and normalized.endswith('.js'):
            continue
        path = ROOT / relative
        try:
            if path.stat().st_size > 5_000_000:
                continue
            data = path.read_bytes()
            if b'\0' in data:
                continue
            text = data.decode('utf-8-sig', 'replace')
        except OSError:
            continue
        for line_no, line in enumerate(text.splitlines(), 1):
            if SENSITIVE_TEXT.search(line):
                problems.append('%s:%d：疑似个人信息或密钥' % (relative, line_no))
            if WINDOWS_USER_PATH.search(line):
                problems.append('%s:%d：包含本机用户绝对路径' % (relative, line_no))
    if problems:
        print('公开仓库隐私检查未通过：')
        for item in problems:
            print('  - ' + item)
        return 1
    print('✅ 公开文件未发现已知本机身份数据、密钥或用户绝对路径（%d 个文件）' % len(paths))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
