from __future__ import annotations
import argparse, json, shutil, tempfile
from pathlib import Path
from .generator import DATA_ROOT
from .validator import validate_dataset


def required_files(manifest: dict) -> list[str]:
    names = [f'{name}.{suffix}' for name in manifest['counts'] for suffix in ('csv', 'json')]
    return list(dict.fromkeys(names + ['validation-summary.json', 'data-dictionary.json', 'schema.sql', 'README.txt', 'export-manifest.json']))


def is_complete(target: Path, source_manifest: dict) -> bool:
    manifest_path = target / 'export-manifest.json'
    if not manifest_path.exists(): return False
    try:
        current = json.loads(manifest_path.read_text())
        required = required_files(source_manifest)
        return current.get('seed') == source_manifest.get('seed') and current.get('checksums') == source_manifest.get('checksums') and current.get('files') == required and all((target / name).is_file() for name in required)
    except (OSError, json.JSONDecodeError):
        return False


def export_bundle(mode: str) -> dict:
    source = DATA_ROOT / mode; source_manifest_path = source / 'manifest.json'
    if not source_manifest_path.exists(): raise FileNotFoundError(f'Source manifest not found: {source_manifest_path}')
    manifest = json.loads(source_manifest_path.read_text())
    target = DATA_ROOT / f'{mode}-export'
    if is_complete(target, manifest):
        return {**json.loads((target / 'export-manifest.json').read_text()), 'status': 'succeeded', 'reused': True, 'files': required_files(manifest)}
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = Path(tempfile.mkdtemp(prefix=f'.{mode}-export-', dir=target.parent))
    try:
        for name in manifest['counts']:
            for suffix in ('csv', 'json'):
                shutil.copy2(source / f'{name}.{suffix}', temp / f'{name}.{suffix}')
        shutil.copy2(source / 'ground_truth.csv', temp / 'ground_truth.csv'); shutil.copy2(source / 'ground_truth.json', temp / 'ground_truth.json')
        (temp / 'validation-summary.json').write_text(json.dumps(validate_dataset(source), indent=2))
        (temp / 'data-dictionary.json').write_text(json.dumps({name: {'rows': count, 'source': f'{name}.json'} for name, count in manifest['counts'].items()}, indent=2))
        (temp / 'schema.sql').write_text('-- Exported schema reference; apply the Supabase migration before loading data.\\n-- Entity tables include learning_path_items for ordered path membership.\\n')
        (temp / 'README.txt').write_text('Synthetic Skill Issue export. Ground truth is kept in ground_truth.json and is not recommendation input.\\n')
        export_manifest = {**manifest, 'status': 'succeeded', 'exported_to': str(target), 'validation': 'included', 'ground_truth_separate': True, 'reused': False, 'files': required_files(manifest)}
        (temp / 'export-manifest.json').write_text(json.dumps(export_manifest, indent=2))
        if target.exists(): shutil.rmtree(target)
        temp.replace(target)
        return export_manifest
    except Exception:
        shutil.rmtree(temp, ignore_errors=True)
        raise

if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--mode', default='starter'); print(json.dumps(export_bundle(parser.parse_args().mode), indent=2))
