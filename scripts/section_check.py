"""题眼单节检查。Markdown 围栏和成品 DOM 共用同一套分区规则。"""
import re
from bs4 import BeautifulSoup


if __package__:
    from .qiyan import markdown_lines
else:
    from qiyan import markdown_lines


def has_content(text):
    words = re.sub(r'[\W_]+', '', text)
    return bool(words) and words.lower() not in {
        'todo', 'tbd', 'xxx', '待补', '待填', '待写', '略', '解略', '占位', '名称',
        '题设', '题干', '推演', '解', '解答', '提示', '结论', '答案', '定义', '定理', '回题',
        '例', '例题', '略去', '同上', '待补充', '待完善', '待填写', '提示正文', '解答正文', '题面与第一问',
        '由已知推到新关系', '回题结论与检查', '可单独读懂的完整题干',
    }


def check_zones(main) -> list[str]:
    errors = []
    for ex in main.select('.walk, .block.example:not(.practice-card)'):
        if ex.find_parent(class_='transfer-task'):
            continue
        title = ex.find(class_='block-title', recursive=False)
        parts = ex.find_all(class_='zone', recursive=False)
        if (not {'block', 'example', 'walk'} <= set(ex.get('class', []))
                or not title or not has_content(title.get_text()) or ex.find(True) is not title
                or len(parts) < 2 or 'given' not in parts[0]['class']
                or any({'given', 'law', 'answer'} & set(z['class']) for z in parts[1:])
                or ex.find_parent(class_=['block', 'zone', 'walk']) or ex.find_parent('details')):
            errors.append(f'第 {ex.sourceline} 行：例题须用 .block.example.walk，依次放加粗标题、题设、推演；定义和结论放在外面')

    # 同一小节可以连续比较多个目标，也可以先得结论再引出新定理。
    groups = []
    group = None
    for el in main.select('h1, h2, h3, .zone'):
        if el.name in ('h1', 'h2', 'h3'):
            group = None
            if 'transfer-core' not in el.get('class', []):
                continue
        if group is None:
            group = []
            groups.append((el.get('id') or f'第 {el.sourceline} 行', group))
        if 'zone' not in el.get('class', []):
            continue
        loc = f'第 {el.sourceline} 行'
        kinds = set(el['class']) & {'given', 'law', 'answer'}
        kind = next(iter(kinds), '推演')
        group.append(kind)
        if (len(kinds) > 1 or el.find_parent(class_=['zone', 'transfer-task'])
                or el.find_parent('details') or el.find(['h1', 'h2', 'h3', 'h4'])
                or el.find_parent(class_='block') and 'walk' not in el.parent.get('class', [])):
            errors.append(f'{loc}：.zone 分区类型冲突或嵌套错误')
        content = el.get_text('\n', strip=True)
        if kind == 'law':
            title, _, content = content.partition('\n')
            match = re.fullmatch(r'(?:定义|定理|定律)\s*·\s*(.+)', title.strip('* '))
            if not match or not has_content(match[1]):
                errors.append(f'{loc}：.zone.law 首行须写“定义 · 名称”、“定理 · 名称”或“定律 · 名称”')
        if not has_content(content):
            errors.append(f'{loc}：{kind} 缺少正文')

    if not groups:
        errors.append('没有题眼分区：须写 .zone.given、普通 .zone、.zone.law 和 .zone.answer')
    for loc, roles in groups:
        if 'law' not in roles:
            errors.append(f'{loc}：缺少命名的定义或定理 .zone.law')
        # 每次另给题设，都要在下一道题之前完成推演并回题。
        starts = [i for i, role in enumerate(roles) if role == 'given']
        if not starts or starts[0] != 0:
            errors.append(f'{loc}：应从题设 .zone.given 开始')
        for start, end in zip(starts, starts[1:] + [len(roles)]):
            steps = [r for r in roles[start+1:end] if r != 'law']
            if not steps or roles[start+1] != '推演' or steps[-1] != 'answer':
                errors.append(f'{loc}：题设后须有普通 .zone 推演，再用 .zone.answer 回题给出结论')
    return errors


def check_section(text: str) -> list[str]:
    """只解析题眼用到的标题、Pandoc 分区和例题标题，不要求安装 Pandoc。"""
    lines, stack, errors = [], [], []
    for i, line in markdown_lines(text):
        # 避免把 $x<y$ 等不等式当成 HTML 开标签。
        line = re.sub(r'(?<=[\w)}\]])<(?=[A-Za-z])', '&lt;', line)
        if match := re.fullmatch(r' {0,3}(:{3,})\s*(?:\{([^{}]+)\}\s*:*)?\s*', line):
            fence, attrs = match.groups()
            if attrs:
                stack.append((i, fence))
                classes = ' '.join(re.findall(r'(?:^|\s)\.([\w-]+)', attrs))
                line = f'<div class="{classes}">'
            else:
                if not stack or stack.pop()[1] != fence:
                    errors.append(f'第 {i} 行：围栏未成对或层级错误')
                line = '</div>'
        elif match := re.match(r'^(#{1,4})\s+(.+)', line):
            level = len(match[1])
            core = 'transfer-core' if '.transfer-core' in match[2] else ''
            line = f'<h{level} class="{core}">{match[2]}</h{level}>'
        elif match := re.fullmatch(r'\*\*(.+?)\*\*\s*', line):
            line = f'<p class="block-title">{match[1]}</p>'
        lines.append(line)
    errors.extend(f'第 {i} 行：{fence} 围栏未闭合' for i, fence in stack)
    return errors + check_zones(BeautifulSoup('\n'.join(lines), 'html.parser'))
