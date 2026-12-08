"""Run the CPU submission workflow in a new output directory, protecting data/."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
# 教师目录中的源文件映射为沙盒历史名；冻结清洗脚本与保护清单保持原字节。
SOURCE_FILES = {
    'scripts/prepare_part02.py': 'part01_data/prepare.py',
    'scripts/complete_part02.py': 'part01_data/standardize.py',
}

STAGES = ['part02', 'part03', 'core', 'deduplicated', 'ot', 'survey', 'knlpmeans', 'report']


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def command(args, out, name):
    """Capture each command and its full log; stop immediately on failure."""
    env = dict(os.environ)
    for key in ['OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS']:
        env[key] = '1'
    env['PYTHONIOENCODING'] = 'utf-8'
    env['MPLCONFIGDIR'] = str(out / '.mplconfig')
    env.pop('PYTHONPATH', None)
    cmd = [sys.executable, '-B', *map(str, args)]
    start = time.perf_counter()
    with (out / 'logs' / f'{name}.log').open('wb') as log:
        process = subprocess.run(cmd, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
    record = {'command': ['python', *[os.path.relpath(v, ROOT) if isinstance(v, Path) else str(v) for v in args]],
              'returncode': process.returncode, 'elapsed_seconds': time.perf_counter() - start}
    (out / 'logs' / f'{name}.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
    if process.returncode:
        raise RuntimeError(f'{name} failed; see {out / "logs" / (name + ".log")}')
    print(f'{name}: OK ({record["elapsed_seconds"]:.1f}s)', flush=True)


def prepare(root, out):
    """Regenerate Part02 on raw copies; compare every data product to the frozen inputs."""
    import numpy as np
    import pandas as pd
    from scipy import sparse
    work = out / 'workspace'
    for folder in ['data/raw', 'scripts', 'outputs']:
        (work / folder).mkdir(parents=True, exist_ok=True)
    raw_hashes = json.loads((root / 'outputs/part02_manifest.json').read_text())['raw_sha256_before']
    for p in (root / 'data/raw').glob('*'):
        raw = p.read_bytes()
        expected = raw_hashes[p.stem]
        if hashlib.sha256(raw).hexdigest() != expected:
            raw = raw.replace(b'\r\n', b'\n')
            assert hashlib.sha256(raw).hexdigest() == expected, p.name
        (work / 'data/raw' / p.name).write_bytes(raw)
    for name in ['prepare_part02.py', 'complete_part02.py']:
        shutil.copyfile(root / SOURCE_FILES['scripts/' + name], work / 'scripts' / name)
    shutil.copyfile(root / 'outputs/column_inspection_report.md', work / 'outputs/column_inspection_report.md')
    command([work / 'scripts/prepare_part02.py', '--overwrite'], out, 'part02_prepare')
    command([work / 'scripts/complete_part02.py', '--overwrite-new'], out, 'part02_complete')
    checked = []
    for old in sorted((root / 'data/processed').glob('*')):
        new = work / 'data/processed' / old.name
        if old.suffix == '.csv':
            # Read strings to compare all fields without dtype inference or numeric rounding.
            left, right = [pd.read_csv(p, dtype=str, keep_default_na=False).replace('\r\n', '\n', regex=True) for p in [old, new]]
            pd.testing.assert_frame_equal(left, right)
        elif old.suffix == '.npz':
            left, right = [sparse.load_npz(p) for p in [old, new]]
            assert left.shape == right.shape
            error = left - right
            assert not error.nnz or np.max(np.abs(error.data)) < 1e-12
        checked.append({'file': old.relative_to(root).as_posix(), 'semantic_match': True})
    (out / 'part02_verification.json').write_text(json.dumps(checked, indent=2), encoding='utf-8')
    # Part03 checks historical byte hashes, including original manifests. Only after
    # successful regeneration comparison, supply canonical copies of frozen inputs.
    protected = json.loads((root / 'part02_market/protected_inputs.json').read_text())
    files = set(protected) | {p.relative_to(root).as_posix() for p in (root / 'data/processed').glob('*')}
    files |= {'outputs/part02_manifest.json', 'outputs/part02_completion_manifest.json'}
    for rel in files:
        raw = (root / SOURCE_FILES.get(rel, rel)).read_bytes()
        if rel in protected and hashlib.sha256(raw).hexdigest() != protected[rel]:
            raw = raw.replace(b'\r\n', b'\n')
            assert hashlib.sha256(raw).hexdigest() == protected[rel], rel
        target = work / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    shutil.copytree(root / 'data/curriculum', work / 'data/curriculum', dirs_exist_ok=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, default=Path('outputs/reproduction'))
    p.add_argument('--stages', nargs='+', choices=STAGES, default=STAGES)
    p.add_argument('--resume', action='store_true', help='Continue only stages without a successful marker')
    args = p.parse_args()
    out = (ROOT / args.output).resolve()
    if not out.is_relative_to(ROOT / 'outputs'):
        raise ValueError('Choose an output directory under outputs/')
    if out.exists() and any(out.iterdir()) and not args.resume:
        raise ValueError('Choose a new empty output directory, or use --resume')
    (out / 'logs').mkdir(parents=True, exist_ok=True)
    before = {p: digest(p) for p in (ROOT / 'data').rglob('*') if p.is_file()}
    commands = {
        'part03': ['part02_market/run_all.py', '--project-root', out / 'workspace', '--output-root', out / 'part03'],
        'core': ['scripts/audit_core.py', '--output', out / 'core'],
        'deduplicated': ['part02_market/clustering_deduplicated.py', '--output', out / 'deduplicated'],
        'ot': ['-m', 'part04_bonus.ot_alignment.slide_analysis', '--output', out / 'ot'],
        'survey': ['-m', 'part04_bonus.survey.run', '--ot', out / 'ot', '--output', out / 'survey'],
        'knlpmeans': ['-m', 'part04_bonus.knlpmeans.cached', '--output', out / 'knlpmeans'],
        'report': ['scripts/build_cleanup_report.py', '--run', out],
    }
    for stage in args.stages:
        marker = out / f'{stage}.complete'
        if args.resume and marker.exists():
            print(f'{stage}: already complete', flush=True)
            continue
        print(f'Running {stage}', flush=True)
        if stage == 'part02':
            prepare(ROOT, out)
        else:
            command(commands[stage], out, stage)
        marker.write_text('complete\n', encoding='utf-8')
    assert all(digest(p) == sha for p, sha in before.items()), 'Protected source data changed'
    (out / 'data_integrity.json').write_text(json.dumps({'unchanged': True, 'files': len(before)}, indent=2), encoding='utf-8')
    command(['-m', 'pip', 'freeze'], out, 'environment')


if __name__ == '__main__':
    main()
