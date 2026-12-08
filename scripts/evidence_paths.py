"""Map internal reproduction paths to the three PPT submission sections."""
from pathlib import PurePosixPath

PUBLISH_DIRS = {
    'core': '01_data/core',
    'part03': '02_market',
    'deduplicated': '02_market/deduplicated',
    'ot': '03_fit/ot',
    'survey': '03_fit/survey',
    'knlpmeans': '03_fit/knlpmeans',
}


def published_source(source):
    """Translate one evidence path; fail on an unknown stage instead of guessing."""
    # 运行沙盒保持历史布局；教师可见路径只在发布层转换。
    path = PurePosixPath(source)
    return str(PurePosixPath(PUBLISH_DIRS[path.parts[0]], *path.parts[1:]))
