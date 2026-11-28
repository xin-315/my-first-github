"""Run with the isolated document Python. Download public weights, never documents."""

import json
import os
import sys
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / '.local/documents'
os.umask(0o077)
STATE.mkdir(parents=True, exist_ok=True)
os.environ['HF_HOME'] = str(STATE / 'models')
os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN'] = '1'
os.environ['DO_NOT_TRACK'] = '1'
os.environ['HF_HUB_DISABLE_XET'] = '1'

from docling.utils.model_downloader import download_models

download_models(output_dir=STATE / 'artifacts', with_picture_classifier=False,
                with_layout=True, with_tableformer=True, with_code_formula=True,
                with_rapidocr=True, rapidocr_models=['onnxruntime:ch'])
# The app enables the runtime only after an actual local PDF smoke check.
runtime_path = STATE / 'runtime.json'
config = json.loads(runtime_path.read_text()) if runtime_path.exists() else {}
config.update(python=sys.executable, version=version('docling'), ready=False)
runtime_path.write_text(json.dumps(config, indent=2))
print('Public document models downloaded. Run the local smoke check before enabling.')
