import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS / 'offer'))
from screen_jobs import screen, classify_employment_type, classify_english


class ScreenJobsTests(unittest.TestCase):
    def job(self, n, title='嵌入式实习生', jd='负责 STM32 控制器调试', **extra):
        return {'link': 'https://www.zhipin.com/job/%s?from=search' % n,
                '公司': '示例科技', '职位': title, '城市': '杭州',
                '岗位要求和职责': jd, **extra}

    def test_caps_new_recommendations_at_50_after_type_check(self):
        data = screen([self.job(i) for i in range(52)],
                      {'recruitment_types': ['internship'], 'english': {'cet4': None}},
                      50, set())
        self.assertEqual(data['summary']['recommended_count'], 50)
        self.assertEqual(data['summary']['over_target_count'], 2)
        self.assertEqual(data['summary']['shortage'], 0)

    def test_deduplicates_current_and_previous_batches(self):
        jobs = [self.job('same'), self.job('same'), self.job('old')]
        data = screen(jobs, {'recruitment_types': ['internship']}, 50,
                      {'https://www.zhipin.com/job/old'})
        self.assertEqual(len(data['recommended']), 1)
        self.assertEqual(data['summary']['duplicates_skipped'], 2)

    def test_unknown_type_and_missing_jd_go_to_review(self):
        data = screen([self.job(1, '硬件工程师', '普通职位描述'),
                       self.job(2, '嵌入式实习生', '')],
                      {'recruitment_types': ['internship']}, 50, set())
        self.assertEqual(len(data['recommended']), 0)
        self.assertEqual(len(data['review']), 2)

    def test_hard_cet4_excludes_but_preferred_does_not(self):
        hard = self.job(1, jd='岗位要求：必须通过英语四级；负责嵌入式开发')
        preferred = self.job(2, jd='英语四级优先；负责嵌入式开发')
        self.assertEqual(classify_english(hard), 'hard_required')
        self.assertEqual(classify_english(preferred), 'preferred')
        data = screen([hard, preferred],
                      {'recruitment_types': ['internship'], 'english': {'cet4': False}},
                      50, set())
        self.assertEqual([x['link'].split('/')[-1].split('?')[0] for x in data['recommended']], ['2'])
        self.assertEqual(len(data['excluded']), 1)

    def test_separates_campus_full_time_from_internship(self):
        job = self.job(1, '校招全职嵌入式工程师', '校园招聘，正式全职岗位，要求本科')
        self.assertEqual(classify_employment_type(job), 'campus_full_time')
        data = screen([job], {'recruitment_types': ['internship']}, 50, set())
        self.assertEqual(len(data['recommended']), 0)
        self.assertEqual(data['excluded'][0]['screen_status'], 'not_selected')

    def test_profile_city_and_internship_duration_are_enforced(self):
        too_long = self.job(1, jd='岗位要求和职责：至少实习 6 个月，每周 5 天到岗')
        eligible = self.job(2, jd='岗位要求和职责：可实习 3 个月，每周 4 天到岗')
        profile = {'recruitment_types': ['internship'], 'cities': ['上海'],
                   'availability': {'minimum_months': 3, 'days_per_week': 4}}
        eligible['城市'] = '上海'
        too_long['城市'] = '上海'
        data = screen([too_long, eligible], profile, 50, set())
        self.assertEqual([job['职位'] for job in data['recommended']], ['嵌入式实习生'])
        self.assertEqual(len(data['excluded']), 1)

    def test_full_time_is_not_inferred_from_internship_preference(self):
        job = self.job(1, '校招全职嵌入式工程师', '校招正式全职，实习生经历优先，技能为 STM32')
        self.assertEqual(classify_employment_type(job), 'campus_full_time')

    def test_english_required_phrase_is_a_hard_requirement(self):
        job = self.job(1, jd='要求英语四级，负责电路调试')
        self.assertEqual(classify_english(job), 'hard_required')


if __name__ == '__main__':
    unittest.main()
