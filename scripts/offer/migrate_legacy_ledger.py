#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Import prior BOSS application history into the local offer tracker."""
import argparse
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
from resume_matcher.application_ledger import import_legacy_applications


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, help='旧版 application_ledger.sqlite3')
    args = parser.parse_args()
    try:
        result = import_legacy_applications(args.source)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print('迁移完成：导入 %d 条，跳过 %d 条已有或无效记录。' %
          (result['imported'], result['skipped']))
    print('正在发送的旧记录已标为状态不明，需要人工核对后再更新。')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
