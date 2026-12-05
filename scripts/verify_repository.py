"""Check protected inputs, preregistration ancestry and survey data in Git objects."""
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PREREG = 'e8f5618b2e47e6a3db0e03d98636e569a1f63aba'


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def main():
    path = 'docs/survey_prediction_preregistration.md'
    old = git('show', PREREG + ':' + path)
    current = (ROOT / path).read_bytes().replace(b'\r\n', b'\n')
    assert old.replace(b'\r\n', b'\n') == current, 'Preregistration edited'
    subprocess.run(['git', 'merge-base', '--is-ancestor', PREREG, 'main'], cwd=ROOT, check=True)
    # Include unreachable objects as well as every branch/reflog. Small textual
    # blobs can contain questionnaires under arbitrary filenames.
    objects = git('cat-file', '--batch-all-objects', '--batch-check=%(objectname) %(objecttype) %(objectsize)').decode().splitlines()
    suspects, checked = [], 0
    for line in objects:
        oid, kind, size = line.split()
        if kind != 'blob' or int(size) > 1000000:
            continue
        blob = git('cat-file', 'blob', oid)
        try:
            text = blob.decode('utf-8-sig')
        except UnicodeDecodeError:
            continue
        first = text.splitlines()[0] if text else ''
        is_survey = any(token in first.lower() for token in ['response_id,', 'respondent', 'nnr', '你的专业', '提交答卷时间'])
        if is_survey and ',' in first:
            rows = list(csv.reader(io.StringIO(text)))
            checked += 1
            if len(rows) - 1 == 92:
                suspects.append(oid)
    assert not suspects, '92-row survey objects found: ' + str(suspects)
    # No original workbook or identifiable intermediate export may enter the index.
    tracked = git('ls-files', '-z').decode('utf-8').split('\0')
    forbidden = [p for p in tracked if p.endswith('.xlsx')
                 or (p.endswith('survey_first36.json') and p != 'inputs/survey_first36.json')
                 or 'ppt_number_audit/' in p]
    assert not forbidden, 'Private/unreviewed files staged: ' + str(forbidden)
    with (ROOT / 'inputs/survey_first36.csv').open(encoding='utf-8', newline='') as f:
        reader = csv.DictReader(f)
        assert len(list(reader)) == 36
        assert set(reader.fieldnames) == {'response_id','seconds','major','year','market_top3','target_role',
            'python','sql','r','excel','tableau','aws','spark','machine_learning','deep_learning','statistics',
            'nnr','course_skills','internship'}
    protected = json.loads((ROOT / 'docs/data_manifest.json').read_text())
    for rel, sha in protected.items():
        b = (ROOT / rel).read_bytes()
        if rel.endswith('.csv'):
            b = b.replace(b'\r\n', b'\n')
        assert hashlib.sha256(b).hexdigest() == sha, rel
    result = {'preregistration_commit': PREREG, 'original_file_unchanged': True,
              'ancestor_of_main': True, 'all_git_objects_examined': len(objects),
              'survey_like_csv_blobs_checked': checked, 'synthetic_92_row_survey_objects': suspects,
              'protected_data_files': len(protected), 'sanitized_responses': 36,
              'scope': 'All Git object blobs <=1 MB decoded as UTF-8; questionnaire CSV header signatures and 92-row count; all index paths for raw XLSX. Original Git has no survey XLSX.'}
    (ROOT / 'docs/repository_verification.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
