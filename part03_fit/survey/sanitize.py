"""Export only the first 36 responses using an explicit non-identifying allowlist.

Excel row 1 is the header; response rows are 2--37. Never read response 37+.
The source workbook is read-only and must remain outside Git.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

import pandas as pd

SKILLS = ['python', 'sql', 'r', 'excel', 'tableau', 'aws', 'spark',
          'machine_learning', 'deep_learning', 'statistics']
SCORES = {'没用过': 0, '没实际用过': 0, '用过，还需要指导': 1, '能独立完成基础任务': 2}


def sanitize(source, output):
    """Retain analysis fields only; replace original identifiers with row ordinals."""
    raw = pd.read_excel(source, nrows=36, dtype=str, keep_default_na=False)
    if len(raw) != 36 or len(raw.columns) != 23:
        raise ValueError('Expected 36 responses and the documented 23-column questionnaire')
    # Validate field identities so a reordered export cannot leak IP/source columns.
    for i, token in {2: '所用时间', 6: '专业', 7: '年级', 8: '猜', 9: '岗位',
                     10: 'Python', 20: 'NNR', 21: '本校课程', 22: '实习'}.items():
        if token not in raw.columns[i]:
            raise ValueError(f'Unexpected column {i}: expected {token}')
    result = pd.DataFrame({'response_id': range(1, 37),
        'seconds': raw.iloc[:, 2].map(lambda v: float(re.search(r'[\d.]+', v)[0])),
        'major': raw.iloc[:, 6], 'year': raw.iloc[:, 7],
        'market_top3': raw.iloc[:, 8], 'target_role': raw.iloc[:, 9]})
    for i, name in enumerate(SKILLS + ['nnr']):
        result[name] = raw.iloc[:, 10 + i].map(SCORES)
        if result[name].isna().any():
            raise ValueError(f'Unknown response in {name}')
    result['course_skills'] = raw.iloc[:, 21]
    result['internship'] = raw.iloc[:, 22]
    output.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(output, index=False, lineterminator='\n')
    output.with_suffix('.json').write_text(json.dumps({
        'responses': 36, 'excel_rows': '2:37 (header excluded)',
        'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'excluded_columns': ['original ID', 'submission time', 'source', 'source detail', 'IP'],
        'attention_check': 'not present in issued questionnaire',
        'csv_sha256': hashlib.sha256(output.read_bytes()).hexdigest()
    }, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--output', type=Path, default=Path('inputs/survey_first36.csv'))
    args = parser.parse_args()
    sanitize(args.source, args.output)
