"""Publish reviewable numeric evidence from a successful CPU reproduction run."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]


def publish(run, dest):
    required = ['part02', 'part03', 'core', 'deduplicated', 'ot', 'survey', 'knlpmeans', 'report']
    if not all((run / f'{stage}.complete').exists() for stage in required):
        raise ValueError('Every stage must complete before publishing evidence')
    dest.mkdir(parents=True, exist_ok=True)
    for name in ['core', 'deduplicated', 'ot', 'survey', 'knlpmeans', 'part03']:
        for source in (run / name).rglob('*'):
            if source.is_file() and source.suffix in {'.csv', '.json', '.md', '.png'}:
                target = dest / source.relative_to(run)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
    for name in ['slide_ledger.csv', 'slide_ledger.json', 'part02_verification.json', 'data_integrity.json']:
        shutil.copyfile(run / name, dest / name)
    steps = {p.stem: json.loads(p.read_text(encoding='utf-8')) for p in sorted((run / 'logs').glob('*.json'))}
    (dest / 'execution.json').write_text(json.dumps(steps, ensure_ascii=False, indent=2), encoding='utf-8')
    shutil.copyfile(run / 'logs/environment.log', dest / 'environment.txt')
    manifest = {p.relative_to(dest).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(dest.rglob('*')) if p.is_file() and p.name != 'manifest.json'}
    (dest / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print(f'Published {len(manifest)} evidence files')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, default=Path('outputs/reproduction'))
    p.add_argument('--output', type=Path, default=Path('outputs/submission'))
    args = p.parse_args()
    publish(args.run, args.output)
