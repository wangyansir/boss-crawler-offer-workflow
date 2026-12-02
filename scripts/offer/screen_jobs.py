#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Validate, classify, deduplicate and cap the ranked BOSS job pool."""
import argparse
import csv
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
from resume_matcher.application_ledger import job_id, register_screened, seen_job_ids

TRACKING_KEYS = {'from', 's', 'source', 'sid', 'scene', 'utm_source', 'utm_medium', 'utm_campaign'}
TYPE_VALUES = {
    'internship': 'internship', '实习': 'internship',
    'campus_full_time': 'campus_full_time', '校招全职': 'campus_full_time',
    'experienced_full_time': 'experienced_full_time', '社招全职': 'experienced_full_time',
    'part_time': 'part_time', '兼职': 'part_time', 'other': 'other', '其他': 'other',
}


def value(job, *keys):
    for key in keys:
        item = job.get(key)
        if item is not None and str(item).strip():
            return str(item).strip()
    return ''


def canonical_link(link):
    parts = urlsplit((link or '').strip())
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if k.lower() not in TRACKING_KEYS]
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip('/'),
                       urlencode(query, doseq=True), ''))


def job_text(job):
    return '\n'.join(value(job, *keys) for keys in (
        ('职位', 'position', '岗位名称'), ('岗位要求和职责', '岗位职责和要求', 'jd', 'description', 'job_description'),
        ('技能标签', 'skills'), ('经验', 'experience'), ('学历', 'degree'), ('job_type', 'employment_type'),
    )).lower()


def classify_employment_type(job):
    explicit = value(job, 'employment_type', 'job_type', '工作类型', '招聘类型')
    normalized = TYPE_VALUES.get(explicit.lower(), TYPE_VALUES.get(explicit))
    if normalized:
        return normalized
    title = value(job, '职位', 'position', '岗位名称').lower()
    text = title + '\n' + job_text(job)
    if any(x in title for x in ('实习', 'intern')) or any(
            x in text for x in ('实习生招聘', '实习岗位', '日常实习', '暑期实习', '寒假实习')):
        return 'internship'
    if '兼职' in text or 'part-time' in text or 'part time' in text:
        return 'part_time'
    campus = any(x in text for x in ('校招', '校园招聘', '应届毕业生', '应届生'))
    experienced = any(x in text for x in ('社招', '社会招聘', '社会人才'))
    full_time = any(x in title for x in ('全职', '正式员工')) or any(
        x in text for x in ('全职岗位', '全职招聘', 'full-time', 'full time'))
    if full_time and campus:
        return 'campus_full_time'
    if full_time and experienced:
        return 'experienced_full_time'
    if full_time:
        return 'unknown'
    if explicit:
        return 'other'
    return 'unknown'


def classify_channel(job):
    text = (value(job, '招聘渠道', 'channel') + '\n' + job_text(job)).lower()
    campus = any(x in text for x in ('校招', '校园招聘', '应届毕业生', '应届生'))
    experienced = any(x in text for x in ('社招', '社会招聘', '社会人才'))
    if campus and experienced:
        return 'both'
    if campus:
        return 'campus'
    if experienced:
        return 'experienced'
    return 'unspecified'


def classify_english(job):
    text = job_text(job)
    mentions = any(x in text for x in ('cet-4', 'cet4', '英语四级', '大学英语四级', '四级证书'))
    if not mentions:
        return 'unspecified'
    if any(x in text for x in ('不要求四级', '无需四级', '四级不限', '无四级要求', '无需英语四级')):
        return 'not_required'
    if any(x in text for x in ('四级优先', '四级加分', 'cet-4 preferred', 'cet4 preferred')):
        return 'preferred'
    if any(x in text for x in ('必须通过四级', '必须通过英语四级', '须通过四级',
                               '须通过英语四级', '需通过四级', '需通过英语四级',
                               '四级硬性要求', '必须有四级', '要求通过四级', '要求英语四级',
                               'cet-4 required', 'cet4 required')):
        return 'hard_required'
    return 'mentioned_unspecified'


def is_closed(job):
    raw = value(job, '已失效', 'closed', 'is_closed').lower()
    return raw in {'1', 'true', 'yes', '是', '已失效', '已关闭'}


def load_jobs(path):
    path = Path(path)
    if path.suffix.lower() == '.csv':
        with path.open(encoding='utf-8-sig', newline='') as f:
            return list(csv.DictReader(f))
    data = json.loads(path.read_text(encoding='utf-8-sig'))
    if isinstance(data, list):
        return data
    tiers = [data.get(key) for key in ('tier1', 'tier2', 'tier3', 'tier4')]
    if any(isinstance(tier, list) for tier in tiers):
        return [job for tier in tiers if isinstance(tier, list) for job in tier]
    for key in ('qualified_jobs', 'jobs', 'recommended'):
        if isinstance(data.get(key), list):
            return data[key]
    raise ValueError('输入 JSON 中未找到岗位列表')


def screen(jobs, profile, target, seen):
    target_types = {TYPE_VALUES.get(str(v).lower(), TYPE_VALUES.get(str(v), str(v)))
                    for v in profile.get('recruitment_types', ['internship'])}
    target_types.discard('all')
    no_cet4 = profile.get('english', {}).get('cet4') is False
    allowed_cities = {str(city).strip().lower() for city in profile.get('cities', []) if str(city).strip()}
    minimum_months = profile.get('availability', {}).get('minimum_months')
    days_per_week = profile.get('availability', {}).get('days_per_week')
    selected, review, excluded = [], [], []
    batch_seen = set()
    duplicate_count = 0
    for source_rank, raw in enumerate(jobs, 1):
        job = dict(raw)
        link = canonical_link(value(job, 'link', 'url'))
        if not link:
            job['screen_status'] = 'needs_review'
            job['review_reasons'] = ['缺少可追溯职位链接']
            review.append(job)
            continue
        key = job_id(link)
        if key in batch_seen or key in seen:
            duplicate_count += 1
            continue
        batch_seen.add(key)
        emp_type = classify_employment_type(job)
        channel = classify_channel(job)
        english = classify_english(job)
        job.update({'link': link, 'employment_type': emp_type, 'channel': channel,
                    'english_requirement': english, 'source_rank': source_rank})
        if is_closed(job):
            job['screen_status'] = 'closed'
            excluded.append(job)
            continue
        if emp_type == 'unknown':
            job['screen_status'] = 'needs_review'
            job['review_reasons'] = ['招聘类型无法从职位信息确认']
            review.append(job)
            continue
        if target_types and emp_type not in target_types:
            job['screen_status'] = 'not_selected'
            excluded.append(job)
            continue
        city = value(job, '城市', 'city').lower()
        if allowed_cities and city not in allowed_cities:
            job['screen_status'] = 'not_selected'
            job['review_reasons'] = ['城市不在本次求职档案范围内']
            excluded.append(job)
            continue
        if no_cet4 and english == 'hard_required':
            job['screen_status'] = 'not_selected'
            job['review_reasons'] = ['JD 明确要求 CET-4，档案显示未通过/没有证书']
            excluded.append(job)
            continue
        jd = value(job, '岗位要求和职责', '岗位职责和要求', 'jd', 'description', 'job_description')
        if not jd:
            job['screen_status'] = 'needs_review'
            job['review_reasons'] = ['缺少完整 JD，无法核对硬性条件']
            review.append(job)
            continue
        if emp_type == 'internship' and minimum_months:
            months = re.search(r'(?:至少|不少于|连续|满)\s*(\d+)\s*个?月', jd)
            if months and int(months.group(1)) > int(minimum_months):
                job['screen_status'] = 'not_selected'
                job['review_reasons'] = ['JD 要求实习 %s 个月，超过可实习时长 %s 个月' %
                                         (months.group(1), minimum_months)]
                excluded.append(job)
                continue
        if emp_type == 'internship' and days_per_week:
            days = re.search(r'(?:每周|一周)(?:至少|不少于)?\s*(\d+)\s*天', jd)
            if days and isinstance(days_per_week, int) and int(days.group(1)) > days_per_week:
                job['screen_status'] = 'not_selected'
                job['review_reasons'] = ['JD 要求每周到岗 %s 天，超过可到岗 %s 天' %
                                         (days.group(1), days_per_week)]
                excluded.append(job)
                continue
        job['screen_status'] = 'screened'
        job['review_reasons'] = []
        selected.append(job)

    recommended = selected[:target]
    overflow = selected[target:]
    for job in overflow:
        job['screen_status'] = 'not_selected'
    return {
        'summary': {
            'target': target, 'input_count': len(jobs), 'recommended_count': len(recommended),
            'review_count': len(review), 'excluded_count': len(excluded),
            'over_target_count': len(overflow), 'duplicates_skipped': duplicate_count,
            'shortage': max(0, target - len(recommended)),
        },
        'recommended': recommended, 'review': review, 'excluded': excluded,
        'over_target': overflow,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir', required=True)
    parser.add_argument('--input', help='默认读取 <run-dir>/state/qualified_jobs.json')
    parser.add_argument('--profile', default='assets/offer_profile.json')
    parser.add_argument('--target', type=int, help='最多输出多少个岗位；上限 50')
    parser.add_argument('--output', help='默认写入 <run-dir>/deliver/offer_screen.json')
    args = parser.parse_args()
    if args.target is not None and not 1 <= args.target <= 50:
        parser.error('--target 必须在 1 到 50 之间')
    run_dir = Path(args.run_dir)
    input_path = Path(args.input) if args.input else run_dir / 'state' / 'qualified_jobs.json'
    profile_path = Path(args.profile)
    if not input_path.exists():
        parser.error('岗位文件不存在：%s' % input_path)
    if not profile_path.exists():
        parser.error('档案不存在：复制 assets/offer_profile.example.json 为 assets/offer_profile.json 后填写')
    profile = json.loads(profile_path.read_text(encoding='utf-8-sig'))
    target = args.target or int(profile.get('daily_target', 50))
    if not 1 <= target <= 50:
        parser.error('档案 daily_target 必须在 1 到 50 之间')
    output = Path(args.output) if args.output else run_dir / 'deliver' / 'offer_screen.json'
    manifest = output.with_suffix('.source.json')
    digest = hashlib.sha256(input_path.read_bytes() + profile_path.read_bytes()).hexdigest()
    if output.exists() or manifest.exists():
        if not output.exists() or not manifest.exists():
            parser.error('本批已有不完整产物。请检查后使用新的 run-dir，避免覆盖记录')
        previous = json.loads(manifest.read_text(encoding='utf-8'))
        if previous.get('sha256') != digest:
            parser.error('本批输入已变化。请使用新的 run-dir 保留旧报告和去重记录')
        print('本批报告已存在且输入未变化，保留原报告：%s' % output)
        return 0
    result = screen(load_jobs(input_path), profile, target, seen_job_ids())
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    manifest.write_text(json.dumps({'sha256': digest}, indent=2), encoding='utf-8')
    register_screened(result['recommended'] + result['review'], str(run_dir))
    csv_path = output.with_suffix('.csv')
    fields = ['rank', '公司', '职位', '城市', 'employment_type', 'channel',
              'english_requirement', 'match_score', 'link']
    with csv_path.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        for rank, job in enumerate(result['recommended'], 1):
            writer.writerow({'rank': rank, **job})
    print(json.dumps(result['summary'], ensure_ascii=False))
    print('推荐岗位：%s' % output)
    print('CSV：%s' % csv_path)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
