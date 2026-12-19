"""Run from the checkout: python3 scripts/test_qiyan.py"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from bs4 import BeautifulSoup

from format_check import check_transfer
from qiyan import REFS, brief, slice_text, teaching_pack
from section_check import check_section


class HandoffTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_heading_boundaries_and_stale_copy(self):
        p = self.root / 'local.md'
        approved = (REFS / 'qiyan/approved.md').read_text().strip()
        before = '导言\n```markdown\n### 伪标题 {#loss}\n```\n<!--\n### 注释 {#best}\n-->\n'
        after = '\n#### 后一节 {#best}\n必须排除'
        p.write_text(before + approved + after)
        cat = {'teaching_styles': {'qiyan-v1': {'local': p.name, 'start': 'loss', 'stop': 'best'}}}
        self.assertEqual(slice_text(p, 'loss', 'best'), approved)
        self.assertIn(approved, brief(teaching_pack(self.root, cat, 'math'), True))
        for start, end in [('missing', 'best'), ('best', 'loss')]:
            with self.assertRaises(SystemExit):
                slice_text(p, start, end)
        for addition in ('\n### 冲突 {#loss}', '\n换掉已认可的结论'):
            p.write_text(approved + addition + after)
            with self.assertRaises(SystemExit):
                teaching_pack(self.root, cat, 'math')

    def test_offline_handoff_and_continuation(self):
        for domain in ('math', 'physics', 'circuits', 'prob', 'research'):
            with self.subTest(domain=domain):
                text = brief(teaching_pack(self.root, {}, domain), True)
                self.assertNotIn(str(REFS), text)
                self.assertIn((REFS / f'qiyan/{domain}.md').read_text().strip(), text)
                if domain == 'research':
                    self.assertNotIn('data-role=', text)
                else:
                    self.assertIn('data-role="blind"', text)
                    self.assertFalse(check_section((REFS / f'qiyan/{domain}.md').read_text()))
        with self.assertRaises(SystemExit):
            teaching_pack(self.root, {}, 'prob', 'unit.md')
        (self.root / 'unit.md').write_text('本课以 v 记方差。')
        self.assertIn('本课以 v 记方差。', brief(teaching_pack(self.root, {}, 'prob', 'unit.md'), True))

    def test_reject_unnamed_law_and_unanswered_problem(self):
        source = (REFS / 'qiyan/physics.md').read_text()
        for kind in ('.law', '.answer', '.given'):
            with self.subTest(kind=kind):
                self.assertTrue(check_section(source.replace(kind, '')))

    def test_unseen_answer_stays_hidden(self):
        tasks = ''.join(f'<div class="transfer-task" id="t-{role}" data-skills="first" data-role="{role}">'
                        f'<h4 id="practice-{role}">习题</h4><p>求出温度。</p>'
                        + ('' if role == 'blind' else '<details><summary>提示</summary>先列方程。</details>')
                        + '<details><summary>解答</summary>温度为零摄氏度。</details></div>'
                        for role in ('drill', 'mix', 'blind'))
        doc = BeautifulSoup('<main><h2 id="lesson">热</h2><h3 class="transfer-core" id="first">热量</h3>'
                            '<h2 id="exam-map">考试地图</h2><nav id="study-routes"><a href="#first">讲</a>'
                            '<a href="#t-mix">练</a><a href="#t-blind">验</a></nav>' + tasks + '</main>', 'html.parser')
        self.assertEqual(check_transfer(doc.main), [])
        blind = doc.select_one('#t-blind')
        blind.details['open'] = ''
        self.assertTrue(check_transfer(doc.main))
        del blind.details['open']
        blind['data-skills'] = 'unrelated'
        self.assertTrue(check_transfer(doc.main))
        blind.decompose()
        self.assertTrue(check_transfer(doc.main))

    def test_init_preserves_existing_course(self):
        cli = Path(__file__).with_name('lecture.py')
        cmd = [sys.executable, str(cli), '--root', str(self.root)]
        init = ['init', '01', '入门', '入门', '--domain', 'circuits', '--mainline', '真题驱动', '--input', '教材']
        subprocess.run(cmd + init, check=True, capture_output=True)
        cfg = self.root / 'pipeline/configs/入门构建配置.json'
        data = json.loads(cfg.read_text())
        self.assertTrue(data['transfer'])
        self.assertEqual(data['reference_anchor']['teaching_style'], data['teaching_style'])
        data.pop('teaching_style')
        data.pop('transfer')
        data['reference_anchor'].pop('teaching_style')
        cfg.write_text(json.dumps(data))
        subprocess.run(cmd + init, check=True, capture_output=True)
        self.assertEqual(json.loads(cfg.read_text()), data)


if __name__ == '__main__':
    unittest.main()
