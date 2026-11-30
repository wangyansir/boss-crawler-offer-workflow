#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Create evidence-linked, role-clustered resume improvement suggestions."""
import argparse
import json
import re
import sys
from pathlib import Path

CLUSTERS = {
    '嵌入式软件': ('嵌入式', 'STM32', '单片机', 'MCU', 'FreeRTOS', '驱动开发', 'C语言'),
    '电子硬件': ('硬件', '原理图', 'PCB', '电路设计', '示波器', '焊接'),
    '自动化控制': ('自动化', 'PLC', '控制系统', '传感器', '伺服', '现场调试'),
    '电机控制与仿真': ('电机控制', 'PMSM', 'FOC', 'Simulink', 'MATLAB', '矢量控制'),
}
JD_KEYS = ('岗位要求和职责', '岗位职责和要求', 'jd', 'description', 'job_description')


def flatten(value):
    if isinstance(value, dict):
        return '\n'.join('%s %s' % (key, flatten(item)) for key, item in value.items())
    if isinstance(value, (list, tuple)):
        return '\n'.join(flatten(item) for item in value)
    return '' if value is None else str(value)


def snippet(text, term, radius=36):
    match = re.search(re.escape(term), text, flags=re.IGNORECASE)
    if not match:
        return ''
    return text[max(0, match.start() - radius):min(len(text), match.end() + radius)].replace('\n', ' ')


def analyze(jobs, resume_text):
    reports = []
    for cluster, terms in CLUSTERS.items():
        matches = []
        for job in jobs:
            title = str(job.get('职位') or job.get('position') or '')
            jd = next((str(job.get(key)) for key in JD_KEYS if job.get(key)), '')
            evidence = title + '\n' + jd
            if any(term.lower() in evidence.lower() for term in terms):
                matches.append((job, evidence))
        if not matches:
            continue
        common = []
        for term in terms:
            sources = [(job, evidence) for job, evidence in matches
                       if term.lower() in evidence.lower()]
            if len(sources) < 2:
                continue
            resume_evidence = snippet(resume_text, term)
            job_evidence = [
                {'company': job.get('公司') or job.get('company') or '',
                 'title': job.get('职位') or job.get('position') or '',
                 'link': job.get('link') or '', 'quote': snippet(evidence, term)}
                for job, evidence in sources
            ]
            common.append({
                'requirement': term,
                'job_count': len(sources),
                'resume_evidence': resume_evidence,
                'advice': ('可在该方向简历中突出已有证据：%s' % resume_evidence
                           if resume_evidence else
                           '当前简历文本未找到依据。只有确有经历时再补充，先向用户核实。'),
                'job_evidence': job_evidence,
            })
        reports.append({'cluster': cluster, 'job_count': len(matches), 'trends': common})
    return {'clusters': reports}


def render(report):
    lines = ['# 按岗位方向整理的简历建议', '',
             '以下建议来自筛选岗位与本机结构化简历的逐条证据对照。没有简历证据的项目标为待核实。', '']
    for cluster in report['clusters']:
        lines += ['## %s（%d 个岗位）' % (cluster['cluster'], cluster['job_count']), '']
        if not cluster['trends']:
            lines += ['暂无在多个岗位中重复出现且可稳定对照的技能要求。', '']
            continue
        for trend in cluster['trends']:
            lines += ['- **反复要求**：%s（%d 个岗位）' %
                      (trend['requirement'], trend['job_count']),
                      '  **建议**：%s' % trend['advice']]
            for source in trend['job_evidence']:
                lines.append('  **JD 依据**：%s｜%s｜“%s”｜%s' %
                             (source['company'], source['title'], source['quote'], source['link']))
            if trend['resume_evidence']:
                lines.append('  **简历依据**：“%s”' % trend['resume_evidence'])
        lines.append('')
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir', required=True)
    parser.add_argument('--screen', help='默认读取 deliver/offer_screen.json')
    parser.add_argument('--resume-profile', help='默认读取 state/profile.json')
    parser.add_argument('--output', help='默认写入 deliver/resume_advice.md')
    args = parser.parse_args()
    run_dir = Path(args.run_dir)
    screen_path = Path(args.screen) if args.screen else run_dir / 'deliver' / 'offer_screen.json'
    resume_path = Path(args.resume_profile) if args.resume_profile else run_dir / 'state' / 'profile.json'
    if not screen_path.is_file() or not resume_path.is_file():
        parser.error('筛选报告或结构化简历不存在')
    screened = json.loads(screen_path.read_text(encoding='utf-8-sig'))
    profile = json.loads(resume_path.read_text(encoding='utf-8-sig'))
    report = analyze(screened.get('recommended', []), flatten(profile))
    output = Path(args.output) if args.output else run_dir / 'deliver' / 'resume_advice.md'
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render(report), encoding='utf-8')
    print('方向建议已写入：%s' % output)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
