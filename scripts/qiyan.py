"""Stable heading slices, reviewed snapshot, and portable author handoff."""
from pathlib import Path
import re

REFS = Path(__file__).resolve().parents[1] / 'references'
STYLE = 'qiyan-v1'


def markdown_lines(text):
    """Keep actual line numbers while ignoring non-prose regions."""
    text = re.sub(r'<!--.*?-->|<(script|style)\b[^>]*>.*?</\1>',
                  lambda m: '\n' * m[0].count('\n'), text, flags=re.S | re.I)
    code = ''
    for i, line in enumerate(text.splitlines(), 1):
        if code:
            if re.fullmatch(r' {0,3}' + code + code[0] + r'*\s*', line):
                code = ''
        elif match := re.match(r' {0,3}(`{3,}|~{3,})', line):
            code = match[1]
        else:
            yield i, line


def slice_text(path, start=None, stop=None):
    text = Path(path).read_text(encoding='utf-8')
    if not start and not stop:
        return text.strip()
    headings = {}
    for i, line in markdown_lines(text):
        h = re.match(r'^#{1,6}\s+\S.*?\s+\{([^{}]+)\}\s*$', line)
        if h and (key := re.search(r'(?:^|\s)#([\w-]+)(?:\s|$)', h[1])):
            headings.setdefault(key[1], []).append(i - 1)
    for key in (start, stop):
        if key and len(headings.get(key, ())) != 1:
            raise SystemExit(f'{path}: 缺少或重复标题 #{key}')
    lines = text.splitlines()
    a = headings[start][0] if start else 0
    b = headings[stop][0] if stop else len(lines)
    if b <= a:
        raise SystemExit(f'{path}: 切片顺序错误 #{start}..{stop}')
    return '\n'.join(lines[a:b]).strip()


def teaching_pack(root, catalog, domain, unit1=None):
    """The same approved prose and discipline examples travel with every install."""
    research = domain == 'research'
    files = {'S2_full_section': f'qiyan/{domain}.md'}
    if not research:
        files = {'S1_architecture': 'qiyan/contract.md', 'approved': 'qiyan/approved.md', **files}
    files['S3_pedagogy_contrasts'] = 'qiyan/review.md'
    items = {k: {'path': str(REFS / v), 'rel': 'skill:' + v, 'source': 'skill',
                 'exists': (REFS / v).is_file()} for k, v in files.items()}
    if unit1:
        path = (root / Path(unit1).expanduser()).resolve()
        if not path.is_file() or not path.read_text().strip():
            raise SystemExit(f'S4 首单元不存在或为空：{path}')
        items['S4_unit1'] = {'path': str(path), 'rel': str(unit1), 'source': 'course', 'exists': True}
    for item in items.values():
        if not item['exists']:
            raise SystemExit('缺少参考：' + item['rel'])
    approved = catalog.get('teaching_styles', {}).get(STYLE, {})
    if not research and approved.get('local'):
        path = root / approved['local']
        if path.is_file():
            local = slice_text(path, approved['start'], approved['stop'])
            if local != slice_text(items['approved']['path']):
                raise SystemExit(f'{path}: {STYLE} 认可段与内置版本不同，须复核后再版本化')
    anchor = {'domain': domain, 'l1': 'skill:' + files.get('S1_architecture', files['S2_full_section']),
              'l2': 'skill:' + files['S2_full_section'], 'l3': 'skill:' + files['S3_pedagogy_contrasts'],
              'l4': 'skill:baseline-profiles.json'}
    if not research:
        anchor.update(teaching_style=STYLE, approved='skill:qiyan/approved.md')
    if unit1:
        anchor['s4_unit1'] = str(unit1)
    return {'domain': domain, 'items': items, 'reference_anchor': anchor,
            'recommended_mainline': '论文精读' if research else '真题驱动',
            's4_unit1': items.get('S4_unit1', {}).get('path')}


def brief(pack, standalone):
    domain = pack['domain']
    lines = [f"独立主笔 · {domain} · {pack['recommended_mainline']}"]
    if domain == 'research':
        lines.append('按研究问题、数据来源、模型条件、独立复算、反例与可证伪实验复核；不套用考试、真题、教学分区或盲卷要求。')
    else:
        lines.append('题眼 v1。认可段承接正态样本第一问，只学数学节奏，不照搬其省略的前置；学科示范不是本课题源。')
    for key, item in pack['items'].items():
        lines.append(f'\n--- {key} ---')
        if standalone:
            lines.append(slice_text(item['path'], item.get('start'), item.get('stop')))
        else:
            lines.append(item['path'])
    return '\n'.join(lines)
