"""Render a presentation in its original layout for the course reader."""

from functools import lru_cache
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import threading

from fastapi import HTTPException

from backend.app.services.pdf_extraction import render_pdf_page


_conversion_lock = threading.Lock()


@lru_cache(maxsize=4)
def _presentation_pdf(raw: bytes) -> bytes:
    executable = shutil.which(os.getenv("SMARTSTUDY_SOFFICE", "soffice"))
    if not executable and Path("/Applications/LibreOffice.app/Contents/MacOS/soffice").is_file():
        executable = "/Applications/LibreOffice.app/Contents/MacOS/soffice"
    if not executable:
        raise HTTPException(503, "PPTX 原页预览需要本机安装 LibreOffice，也可以将课件另存为 PDF 后上传。")

    with tempfile.TemporaryDirectory(prefix="smartstudy-slide-") as directory:
        folder = Path(directory)
        source = folder / "slides.pptx"
        source.write_bytes(raw)
        output = folder / "slides.pdf"
        env = {key: os.environ[key] for key in ("PATH", "HOME", "TMPDIR", "LANG", "LC_ALL", "SYSTEMROOT")
               if key in os.environ}
        try:
            subprocess.run(
                [executable, "-env:UserInstallation=" + (folder / "profile").as_uri(),
                 "--headless", "--convert-to", 'pdf:impress_pdf_Export:{"ExportHiddenSlides":{"type":"boolean","value":"true"}}',
                 "--outdir", str(folder), str(source)],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                env=env, timeout=40, check=True,
            )
        except (OSError, subprocess.SubprocessError) as error:
            raise HTTPException(422, "暂时无法打开这份 PPTX 的原页。可以将它另存为 PDF 后上传。") from error
        if not output.is_file() or output.stat().st_size > 48 * 1024 * 1024:
            raise HTTPException(422, "暂时无法打开这份 PPTX 的原页。可以将它另存为 PDF 后上传。")
        return output.read_bytes()


def render_slide_preview(filename: str, raw: bytes, number: int) -> bytes:
    if filename.lower().endswith(".pptx"):
        with _conversion_lock:
            raw = _presentation_pdf(raw)
    return render_pdf_page(raw, number)
