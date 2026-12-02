#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Validate and copy a user-supplied CSV of job descriptions into one run."""
import argparse
import csv
from pathlib import Path


REQUIRED = ('公司', '职位', '城市', 'link', 'employment_type', '岗位要求和职责')


def import_csv(source, run_dir):
    source = Path(source)
    destination = Path(run_dir) / 'state' / 'imported_jobs.csv'
    with source.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        missing = [field for field in REQUIRED if field not in (reader.fieldnames or [])]
        if missing:
            raise ValueError('CSV 缺少字段：' + '、'.join(missing))
        rows = list(reader)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=reader.fieldnames, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)
    return destination, len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True, help='人工整理的岗位 CSV')
    parser.add_argument('--run-dir', required=True, help='本批运行目录')
    args = parser.parse_args()
    try:
        path, count = import_csv(args.input, args.run_dir)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print('已导入 %d 个岗位：%s' % (count, path))
    print('匹配命令：python scripts/stages/run_matcher.py --mode quick --profile <简历profile.json> --input "%s" --output-dir "%s"' %
          (path, args.run_dir))


if __name__ == '__main__':
    main()
