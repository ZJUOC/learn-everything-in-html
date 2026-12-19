"""Rebuild the five archived submissions or emit an answer-free author brief."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile


CLI = Path(__file__).with_name('lecture.py').resolve()
CASES = CLI.parents[1] / 'references' / 'qiyan' / 'trials'


def run(root, *args):
    subprocess.run([sys.executable, CLI, '--root', root, *args], check=True)


def replay(domain, root, brief, browser):
    task, submission = (CASES / f'{domain}.md').read_text(encoding='utf-8').split('<!-- SUBMISSION -->')
    if brief:
        run(root, 'ref', '--domain', domain, '--print-subagent-brief', '--standalone')
        print('\n\n任务单：' + task.strip(), end='')
        return
    draft, _ = submission.split('<!-- REVIEW -->')
    lesson, record = draft.split('<!-- RECORD -->')
    mainline = '论文精读' if domain == 'research' else '真题驱动'
    run(root, 'init', '01', domain, domain, '--domain', domain, '--mainline', mainline, '--input', '独立试写')
    (root / f'content/lectures/01-{domain}/{domain}正文1.md').write_text(lesson, encoding='utf-8')
    (root / f'docs/courses/01-{domain}.md').write_text(record, encoding='utf-8')
    run(root, 'build', domain, *(['--browser', '--shots', root / 'shots'] if browser else ['--audit']))


if __name__ == '__main__':
    domains = ('math', 'physics', 'prob', 'circuits', 'research')
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--brief', choices=domains, help='只给该领域主笔打印无答案交接包和任务')
    mode.add_argument('--browser', action='store_true', help='在四种视口验收全部五份定稿')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        for domain in [args.brief] if args.brief else domains:
            replay(domain, Path(tmp) / domain, args.brief, args.browser)
