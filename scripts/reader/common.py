"""讲义阅读器与流水线共用的路径与课程发现。

项目根目录（下称 ROOT）按顺序取：环境变量 LECTURE_ROOT → 当前目录或其上级中第一个含 project.json 或 制作记录/构建/ 的目录 → iCloud 默认位置。
支持两种布局：
  - v2 现代布局（存在 ROOT/project.json）：按 project.json["paths"] 解析 docs/、content/、pipeline/、checks/、archive/ 等路径
  - v1 兼容布局（无 project.json）：自动回退至 ROOT/制作记录/{正文,构建,核验,概念关系,词语荧光,智慧,归档}/
"""
import json, os, shutil
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2]
ASSETS = SKILL / 'assets' / 'reader'
_default = Path('~/Library/Mobile Documents/com~apple~CloudDocs/Academic/高效讲义').expanduser()


def _find_root():
    if os.environ.get('LECTURE_ROOT'):
        return Path(os.environ['LECTURE_ROOT']).expanduser()
    for d in [Path.cwd(), *Path.cwd().parents]:
        if (d / 'project.json').is_file() or (d / '制作记录' / '构建').is_dir():
            return d
    if _default.exists():
        return _default
    raise SystemExit('找不到讲义项目：在项目目录里运行，或设 LECTURE_ROOT；新项目用 new_project.py 创建')


ROOT = _find_root().resolve()
PROJECT_FILE = ROOT / 'project.json'
IS_V2 = PROJECT_FILE.is_file()
PROJECT_CFG = json.loads(PROJECT_FILE.read_text(encoding='utf-8')) if IS_V2 else {}
_P = PROJECT_CFG.get('paths', {}) if IS_V2 else {}


def _rel(key, v2_default, v1_default):
    rel = _P.get(key, v2_default) if IS_V2 else v1_default
    return ROOT / rel


REC = ROOT / '制作记录'
DOCS = _rel('docs', 'docs', '制作记录')
COURSE_DOCS = _rel('course_docs', 'docs/courses', '制作记录')
PLANS = _rel('plans', 'plans', '制作记录/工作资料')
LECTURES = _rel('lectures', 'content/lectures', '制作记录/正文')
CONCEPT_MAPS = _rel('concept_maps', 'content/reader-data/concept-maps', '制作记录/概念关系')
KEYWORDS = _rel('keywords', 'content/reader-data/keywords', '制作记录/词语荧光')
WISDOM = _rel('wisdom', 'content/reader-data/wisdom', '制作记录/智慧')
HIGHLIGHT_OVERRIDES = _rel('highlight_overrides', 'content/reader-data/highlight-overrides.json', '制作记录/荧光标注修订.json')
EXAM_BANKS = _rel('exam_banks', 'content/exam-banks', '制作记录/工作资料')
CONFIGS = _rel('configs', 'pipeline/configs', '制作记录/构建')
BUILD_DIR = _rel('build_dir', 'pipeline/.build', '制作记录/构建')
BASE = _rel('drafts', 'pipeline/.build/drafts', '制作记录/构建/底稿')
HIGHLIGHT_REPORT = _rel('highlight_report', 'pipeline/.build/highlight-report.json', '制作记录/构建/荧光标注报告.json')
SCRIPTS_DIR = _rel('scripts', 'pipeline/scripts', '制作记录/核验')
STATE = _rel('state', 'pipeline/state', '制作记录')
FINGERPRINTS = _rel('fingerprints', 'pipeline/state/material-fingerprints.json', '制作记录/材料指纹.json')
CHECKS = _rel('checks', 'checks', '制作记录/核验')
VALIDATORS = _rel('validators', 'checks/validators', '制作记录/核验')
CHECK_REPORTS = _rel('check_reports', 'checks/reports', '制作记录/核验')
BACKUPS = _rel('backups', 'archive/backups', '制作记录/修订前备份')
ARCHIVE = _rel('archive', 'archive', '制作记录/归档')
ASSETS_ROOT = _rel('assets', '资源', '资源')
TOOLS = ASSETS_ROOT / '阅读器'


def base(course):
    return BASE / f'{course}.html'


def courses():
    if not BASE.is_dir():
        return []
    return [p.stem for p in sorted(BASE.glob('[0-9][0-9] *.html')) if 'practice-' in p.read_text()]


COURSES = courses()


def sync_assets():
    """把 Skill 里的 css/js 复制到 ROOT/资源/阅读器/（内容相同则不动）。"""
    TOOLS.mkdir(parents=True, exist_ok=True)
    for f in ASSETS.iterdir():
        dst = TOOLS / f.name
        if not dst.exists() or dst.read_bytes() != f.read_bytes():
            shutil.copy2(f, dst)
            print('同步', dst.relative_to(ROOT))
