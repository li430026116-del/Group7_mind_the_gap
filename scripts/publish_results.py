"""Publish reviewable numeric evidence from a successful CPU reproduction run."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

from evidence_paths import PUBLISH_DIRS, published_source

ROOT = Path(__file__).resolve().parents[1]


def publish(run, dest):
    required = ['part02', 'part03', 'core', 'deduplicated', 'ot', 'survey', 'knlpmeans', 'report']
    if not all((run / f'{stage}.complete').exists() for stage in required):
        raise ValueError('Every stage must complete before publishing evidence')
    # 拒绝混入旧版布局，确保只有一份权威结果。
    if any((dest / name).exists() for name in PUBLISH_DIRS):
        raise ValueError('Legacy submission layout exists; migrate it before publishing')
    dest.mkdir(parents=True, exist_ok=True)
    for name in PUBLISH_DIRS:
        for source in (run / name).rglob('*'):
            if source.is_file() and source.suffix in {'.csv', '.json', '.md', '.png'}:
                target = dest / published_source(source.relative_to(run).as_posix())
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
    ledger = json.loads((run / 'slide_ledger.json').read_text(encoding='utf-8'))
    assert len(ledger) == 111
    for row in ledger:
        assert row['published_source'] == published_source(row['run_source'])
        assert (dest / row['published_source']).is_file(), row
    for name in ['slide_ledger.csv', 'slide_ledger.json', 'part02_verification.json', 'data_integrity.json']:
        shutil.copyfile(run / name, dest / name)
    steps = {p.stem: json.loads(p.read_text(encoding='utf-8')) for p in sorted((run / 'logs').glob('*.json'))}
    (dest / 'execution.json').write_text(json.dumps(steps, ensure_ascii=False, indent=2), encoding='utf-8', newline='\n')
    shutil.copyfile(run / 'logs/environment.log', dest / 'environment.txt')
    manifest = {p.relative_to(dest).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(dest.rglob('*')) if p.is_file() and p.name != 'manifest.json'}
    (dest / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8', newline='\n')
    print(f'Published {len(manifest)} evidence files')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, default=Path('outputs/reproduction'))
    p.add_argument('--output', type=Path, default=Path('outputs/submission'))
    args = p.parse_args()
    publish(args.run, args.output)
