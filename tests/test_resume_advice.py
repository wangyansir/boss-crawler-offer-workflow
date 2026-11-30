import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts' / 'offer'))
from resume_advice import analyze, render


class ResumeAdviceTests(unittest.TestCase):
    def test_clusters_requirements_and_quotes_resume_evidence(self):
        jobs = [
            {'公司': '甲', '职位': '嵌入式实习生', 'link': 'https://jobs/1',
             '岗位要求和职责': '熟悉 STM32 和 C语言开发'},
            {'公司': '乙', '职位': '嵌入式实习生', 'link': 'https://jobs/2',
             '岗位要求和职责': '负责 STM32 驱动开发，要求 C语言'},
            {'公司': '丙', '职位': '电子硬件实习生', 'link': 'https://jobs/3',
             '岗位要求和职责': '负责 PCB 和原理图设计'},
            {'公司': '丁', '职位': '硬件实习生', 'link': 'https://jobs/4',
             '岗位要求和职责': '使用 PCB 完成电路设计'},
        ]
        result = analyze(jobs, '项目经历：使用 STM32 完成电机控制板调试')
        clusters = {item['cluster']: item for item in result['clusters']}
        embedded = {item['requirement']: item for item in clusters['嵌入式软件']['trends']}
        hardware = {item['requirement']: item for item in clusters['电子硬件']['trends']}
        self.assertIn('STM32', embedded)
        self.assertIn('STM32', embedded['STM32']['resume_evidence'])
        self.assertIn('核实', embedded['C语言']['advice'])
        self.assertIn('PCB', hardware)
        output = render(result)
        self.assertIn('https://jobs/1', output)
        self.assertIn('STM32 完成电机控制板调试', output)


if __name__ == '__main__':
    unittest.main()
