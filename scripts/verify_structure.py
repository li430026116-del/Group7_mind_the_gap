"""离线核验目录迁移、111条证据、输入保护与文档链接。"""
import argparse
import hashlib
import io
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote

import pandas as pd

from evidence_paths import PUBLISH_DIRS, published_source

ROOT = Path(__file__).resolve().parents[1]
STAGES = ['part02', 'part03', 'core', 'deduplicated', 'ot', 'survey', 'knlpmeans', 'report']
PREREG = 'e8f5618b2e47e6a3db0e03d98636e569a1f63aba'


def git(*args, root=ROOT):
    """读取完整历史；不更改分支、索引或对象。"""
    return subprocess.check_output(['git', *args], cwd=root)


def load(path):
    """读取 UTF-8 JSON 验收材料。"""
    return json.loads(path.read_text(encoding='utf-8'))


def local_links():
    """检查所有交付 Markdown 的行内链接、图片和引用式链接。"""
    files = set(git('ls-files', '-c', '-o', '--exclude-standard', '-z', '*.md').decode().split('\0')) - {''}
    count, broken = 0, []
    for rel in sorted(files):
        path = ROOT / rel
        content = path.read_text(encoding='utf-8-sig')
        links = re.findall(r'\[[^\]]*\]\(([^)]+)\)', content)
        links += re.findall(r'^\s*\[[^\]]+\]:\s*(\S+)', content, flags=re.M)
        for target in links:
            target = target.strip().split(' "', 1)[0].strip('<>')
            if re.match(r'^(?:[a-zA-Z][a-zA-Z0-9+.-]*:|#)', target):
                continue
            count += 1
            dest = unquote(target.split('#', 1)[0])
            if not (path.parent / dest).exists():
                broken.append({'document': rel, 'target': target})
    assert not broken, broken
    return {'markdown_files': len(files), 'local_links_checked': count, 'broken_local_links': broken,
            'external_http_checks': 'not_requested',
            'scope': 'Local Markdown navigation and image targets; historical paths in code spans are provenance, not links.'}


def verify(run, baseline, pytest_log=None, external_links=None):
    """对实际完成的运行及唯一发布快照执行结构方案第8节验收。"""
    def old_json(rel):
        return json.loads(git('show', baseline + ':' + rel))

    assert all((run / (stage + '.complete')).is_file() for stage in STAGES)
    logs = {p.stem: load(p) for p in sorted((run / 'logs').glob('*.json'))}
    assert len(logs) == 10 and all(row['returncode'] == 0 for row in logs.values())
    environment = (run / 'logs/environment.log').read_text(encoding='utf-8')
    normalize = lambda name: name.lower().replace('-', '_')
    installed = {normalize(line.split('==', 1)[0]): line.split('==', 1)[1]
                 for line in environment.splitlines() if '==' in line}
    locked = {normalize(line.split('==', 1)[0]): line.split('==', 1)[1]
              for line in (ROOT / 'requirements-lock.txt').read_text(encoding='utf-8-sig').splitlines() if '==' in line}
    assert all(installed.get(name) == version for name, version in locked.items())
    assert sys.prefix != sys.base_prefix
    ledger = load(run / 'slide_ledger.json')
    old_ledger = old_json('outputs/submission/slide_ledger.json')
    assert len(ledger) == len(old_ledger) == 111
    # 原有七个字段逐字比较，不能靠舍入或删除差异条目通过迁移验收。
    for before, after in zip(old_ledger, ledger, strict=True):
        assert all(after[key] == value for key, value in before.items()), (before, after)
        assert after['run_source'] == before['source']
        assert after['published_source'] == published_source(before['source'])
        assert (run / after['run_source']).is_file()

    market = load(run / 'part03/audit/acceptance_summary.json')
    assert market['technical_checks'] == market['passed'] == 1780 and market['failed'] == 0
    assert load(run / 'part03/input/input_audit.json')['nonzero_jobs'] == 12069
    assert load(run / 'part03/classification/classification_summary.json')['test_jobs'] == 1116
    assert load(run / 'ot/metadata.json')['cohorts']['deduplicated'] == 9656
    table_checks = []
    tables = ['association/overall_itemsets', 'association/overall_rules', 'association/subgroup_rules',
              'classification/test_predictions', 'classification/split_manifest', 'classification/test_metrics',
              'clustering/k_summary', 'clustering/cluster_assignments']
    for name in tables:
        before = pd.read_csv(io.BytesIO(git('show', baseline + ':outputs/submission/part03/' + name + '.csv')))
        after = pd.read_csv(run / 'part03' / (name + '.csv'))
        # 支持度相同的规则展示顺序可受集合迭代影响；按语义键对齐后逐值精确比较。
        if name.startswith('association/'):
            keys = [column for column in ['group_type', 'group', 'itemsets', 'antecedents', 'consequents'] if column in before]
            before = before.sort_values(keys).reset_index(drop=True)
            after = after.sort_values(keys).reset_index(drop=True)
        for column in ['fit_predict_seconds']:
            if column in before:
                before, after = before.drop(columns=column), after.drop(columns=column)
        pd.testing.assert_frame_equal(before, after, check_exact=True)
        table_checks.append({'table': name, 'rows': len(after), 'exact_values_match': True,
                             'comparison': 'semantic-key order for association tables; measured timing excluded'})

    survey = load(run / 'survey/survey_results.json')
    old_survey = old_json('outputs/submission/survey/survey_results.json')
    assert survey['n'] == 36 and survey['main_n'] == 18
    assert survey['tests'] == old_survey['tests']
    assert survey['tests']['main']['p'] == 0.0015998400159984002
    assert survey['random_profiles']['DS_closer_percent'] == 83.7
    cached = load(run / 'knlpmeans/cached_results.json')
    assert cached == old_json('outputs/submission/knlpmeans/cached_results.json')
    for form in ['skills', 'descriptions']:
        assert cached[form]['n'] == 9548 and cached[form]['seeds'] == [0, 1, 2, 3, 4]
    for case in ['baseline', 'spark_required']:
        assert len(pd.read_csv(run / 'ot' / ('course_candidates_' + case + '.csv'))) == 2925
    assert all(row['semantic_match'] for row in load(run / 'part02_verification.json'))
    assert load(run / 'data_integrity.json')['unchanged']

    # 缓存和匿名输入按原字节；Git文本文件仅允许既有checkout换行差异。
    frozen = git('ls-tree', '-r', '-z', baseline, '--', 'data', 'inputs', 'cache').split(b'\0')
    frozen_count = 0
    for entry in filter(None, frozen):
        meta, raw_path = entry.split(b'\t', 1)
        rel = raw_path.decode('utf-8')
        expected = meta.decode().split()[2]
        raw = (ROOT / rel).read_bytes()
        text_file = Path(rel).suffix in {'.csv', '.json', '.md', '.txt'}
        candidates = [raw, raw.replace(b'\r\n', b'\n')] if text_file and rel.startswith('data/') else [raw]
        assert any(hashlib.sha1(b'blob ' + str(len(value)).encode() + b'\0' + value).hexdigest() == expected
                   for value in candidates), rel
        frozen_count += 1
    for new, old in [('part01_data/prepare.py', 'scripts/prepare_part02.py'),
                     ('part01_data/standardize.py', 'scripts/complete_part02.py')]:
        assert (ROOT / new).read_bytes().replace(b'\r\n', b'\n') == git('show', baseline + ':' + old).replace(b'\r\n', b'\n')
    code_root = run.parents[1]
    analysis_files = [path for folder in ['part01_data', 'part02_market', 'part03_fit']
                      for path in (ROOT / folder).rglob('*.py')]
    analysis_files += [ROOT / 'scripts' / name for name in
                       ['reproduce.py', 'audit_core.py', 'publish_results.py', 'evidence_paths.py']]
    for path in analysis_files:
        assert path.read_text(encoding='utf-8') == (code_root / path.relative_to(ROOT)).read_text(encoding='utf-8'), path
    # 主流程结束后允许更新说明文字；数字计算部分必须仍与干净运行代码一致。
    report_source = 'scripts/build_cleanup_report.py'
    assert (ROOT / report_source).read_text(encoding='utf-8').split('    intro = ')[0] == (code_root / report_source).read_text(encoding='utf-8').split('    intro = ')[0]
    prereg = 'docs/survey_prediction_preregistration.md'
    assert (ROOT / prereg).read_bytes().replace(b'\r\n', b'\n') == git('show', PREREG + ':' + prereg).replace(b'\r\n', b'\n')
    for ancestor, branch in [(baseline, 'HEAD'), (PREREG, 'HEAD'), (PREREG, 'main')]:
        subprocess.run(['git', 'merge-base', '--is-ancestor', ancestor, branch], cwd=ROOT, check=True)

    dest = ROOT / 'outputs/submission'
    manifest = load(dest / 'manifest.json')
    actual = {p.relative_to(dest).as_posix() for p in dest.rglob('*') if p.is_file() and p.name != 'manifest.json'}
    assert set(manifest) == actual and len(manifest) == 149
    for rel, sha in manifest.items():
        assert hashlib.sha256((dest / rel).read_bytes()).hexdigest() == sha, rel
    assert load(dest / 'slide_ledger.json') == ledger
    assert not any((dest / name).exists() for name in PUBLISH_DIRS)
    assert all((dest / row['published_source']).is_file() for row in ledger)

    tests = {'status': 'not_supplied'}
    if pytest_log:
        raw = pytest_log.read_bytes()
        text = raw.decode('utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig')
        match = re.search(r'\b40 passed in ([\d.]+)s', text)
        assert match and float(match[1]) < 120, text
        tests = {'passed': 40, 'seconds': float(match[1]), 'log_sha256': hashlib.sha256(raw).hexdigest()}
    report = {'status': 'passed' if pytest_log else 'structure_passed',
              'baseline_commit': baseline, 'verified_code_commit': git('rev-parse', 'HEAD', root=run.parents[1]).decode().strip(),
              'python': sys.version.split()[0], 'fresh_venv': sys.prefix != sys.base_prefix,
              'locked_package_versions': installed, 'all_locked_versions_match': True,
              'sentence_transformers_available': importlib.util.find_spec('sentence_transformers') is not None,
              'all_eight_stages_passed': True, 'execution': logs,
              'stage_seconds_total': sum(row['elapsed_seconds'] for name, row in logs.items() if name != 'environment'),
              'ledger': {'rows': 111, 'original_fields_checked': list(old_ledger[0]), 'all_original_fields_exactly_equal': True},
              'market_checks': market, 'deterministic_tables': table_checks, 'pytest': tests,
              'survey': {'n': 36, 'main_n': 18, 'all_four_tests_exactly_equal': True,
                         'p_values': {name: row['p'] for name, row in survey['tests'].items()}},
              'qwen': {'original_summary_exactly_equal': True, 'n': 9548, 'seeds': [0, 1, 2, 3, 4], 'offline_environment': True},
              'frozen_git_files_checked': frozen_count, 'cleaning_sources_equal_except_checkout_eol': True,
              'analysis_source_files_matching_clean_checkout': len(analysis_files), 'ledger_calculation_source_matches_clean_checkout': True,
              'run_source_data_unchanged': True, 'preregistration_unchanged_and_ancestor_of_main_and_HEAD': True,
              'published_manifest': {'entries': 149, 'all_sha256_valid': True, 'all_111_sources_exist': True},
              'documentation': local_links()}
    if external_links:
        report['documentation']['external_http_checks'] = load(external_links)
        report['documentation']['external_limitations'] = 'Anonymous HTTP 404 does not distinguish a private repository or access filtering from a removed resource. Kaggle public API confirms the original dataset exists. Truncated historical job URLs in frozen tables are examples, excluded from navigation checks.'
    return report


def main():
    """从命令行保存可核查的迁移验收记录。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, default=Path('outputs/reproduction'))
    parser.add_argument('--baseline', default='ef43a9e')
    parser.add_argument('--pytest-log', type=Path)
    parser.add_argument('--external-links', type=Path)
    parser.add_argument('--output', type=Path, default=Path('docs/restructure_verification.json'))
    args = parser.parse_args()
    result = verify(args.run.resolve(), args.baseline, args.pytest_log, args.external_links)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Structure verification:', result['status'], '; 111 exact ledger rows; 149 published hashes; local links valid')


if __name__ == '__main__':
    main()
