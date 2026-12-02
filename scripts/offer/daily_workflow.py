#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Run local matching, screening and resume advice on a manually prepared CSV."""
import argparse
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from datetime import datetime


ROOT = Path(__file__).resolve().parents[2]


def digest(paths):
    hasher = hashlib.sha256()
    for path in paths:
        hasher.update(Path(path).read_bytes())
    return hasher.hexdigest()


def write_greeting_drafts(screen_path, output_path):
    report = json.loads(Path(screen_path).read_text(encoding='utf-8-sig'))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=('公司', '职位', 'link', '招呼草稿'))
        writer.writeheader()
        for job in report.get('recommended', []):
            writer.writerow({
                '公司': job.get('公司', ''), '职位': job.get('职位', ''),
                'link': job.get('link', ''),
                '招呼草稿': '您好，我是电气工程及自动化专业学生，想了解贵司%s实习岗位，方便介绍一下岗位要求和实习安排吗？' %
                             job.get('职位', '实习'),
            })


def run(args):
    source = Path(args.input).resolve()
    run_dir = Path(args.run_dir).resolve()
    profile = Path(args.profile).resolve()
    offer_profile = Path(args.offer_profile).resolve()
    resume_profile = Path(args.resume_profile).resolve()
    files = (source, profile, offer_profile, resume_profile)
    if not source.exists():
        print('今日岗位收件箱为空，先从官方 App 整理职位到：%s' % source)
        return
    for path in files:
        if not path.is_file():
            raise FileNotFoundError('输入文件不存在：%s' % path)
    state = run_dir / 'state'
    deliver = run_dir / 'deliver'
    marker = state / 'daily_workflow.json'
    current_digest = digest(files)
    if marker.exists():
        previous = json.loads(marker.read_text(encoding='utf-8'))
        if previous.get('sha256') != current_digest:
            raise ValueError('本批输入已变化。请使用新的 run-dir 保留原报告')
        required = (deliver / 'offer_screen.json', deliver / 'resume_advice.md',
                    deliver / 'greeting_drafts.csv')
        if all(path.is_file() for path in required):
            print('本批已完成且输入未变化，保留原有结果：%s' % run_dir)
            return
    state.mkdir(parents=True, exist_ok=True)
    command = [sys.executable, str(ROOT / 'scripts/stages/run_matcher.py'),
               '--mode', 'quick', '--profile', str(profile), '--input', str(source),
               '--output-dir', str(run_dir)]
    subprocess.run(command, cwd=ROOT, check=True)
    scored = state / 'scored_jobs.json'
    if not scored.is_file():
        raise FileNotFoundError('匹配器未生成 scored_jobs.json')
    subprocess.run([sys.executable, str(ROOT / 'scripts/offer/screen_jobs.py'),
                    '--run-dir', str(run_dir), '--input', str(scored),
                    '--profile', str(offer_profile)], cwd=ROOT, check=True)
    shutil_command = [sys.executable, str(ROOT / 'scripts/offer/resume_advice.py'),
                      '--run-dir', str(run_dir), '--resume-profile', str(resume_profile)]
    subprocess.run(shutil_command, cwd=ROOT, check=True)
    write_greeting_drafts(deliver / 'offer_screen.json', deliver / 'greeting_drafts.csv')
    marker.write_text(json.dumps({'sha256': current_digest}, indent=2), encoding='utf-8')
    print('本地求职筛选完成：%s' % run_dir)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', default='assets/job_inbox.csv')
    parser.add_argument('--run-dir', help='默认按北京时间创建 assets/daily_runs/YYYY-MM-DD')
    parser.add_argument('--profile', default='assets/profile.json', help='简历匹配器 profile')
    parser.add_argument('--offer-profile', default='assets/offer_profile.json')
    parser.add_argument('--resume-profile', default='assets/profile.json', help='简历证据分析 profile')
    args = parser.parse_args()
    if not args.run_dir:
        args.run_dir = 'assets/daily_runs/' + datetime.now().strftime('%Y-%m-%d')
    try:
        run(args)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
