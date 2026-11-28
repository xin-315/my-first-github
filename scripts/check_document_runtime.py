"""Exercise a real local PDF, then enable only the engine that actually succeeded."""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.app.services.document_understanding import STATE, worker_environment

parser = argparse.ArgumentParser()
parser.add_argument('--engine', choices=['docling', 'mineru'], required=True)
parser.add_argument('--source', type=Path, required=True)
parser.add_argument('--first-page', type=int, default=1)
parser.add_argument('--last-page', type=int, default=1)
parser.add_argument('--enable', action='store_true')
args = parser.parse_args()
os.umask(0o077)
STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
python = ROOT / ('.local/document-runtime/bin/python' if args.engine == 'docling' else '.local/mineru-runtime/bin/python')
worker = ROOT / ('scripts/document_worker.py' if args.engine == 'docling' else 'scripts/mineru_worker.py')
output = STATE / f'{args.engine}-smoke.json'
subprocess.run([str(python), str(worker), str(args.source.resolve()), str(output), str(args.first_page), str(args.last_page)],
               env=worker_environment(), cwd=ROOT, check=True, timeout=900)
result = json.loads(output.read_text())
if not result.get('pages') or not any(page['blocks'] for page in result['pages']):
    raise SystemExit('No source content returned; engine stays disabled.')
if args.enable:
    path = STATE / 'runtime.json'
    config = json.loads(path.read_text()) if path.exists() else {}
    engine_config = dict(python=str(python), version=result['version'], ready=True)
    if args.engine == 'docling':
        config.update(engine_config)
    else:
        config['mineru'] = engine_config
    config['default_engine'] = args.engine
    path.write_text(json.dumps(config, indent=2))
    path.chmod(0o600)
print(f'{args.engine}: parsed {len(result["pages"])} pages. Enabled: {args.enable}')
