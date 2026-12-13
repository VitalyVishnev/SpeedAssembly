"""Publish a complete UTF-8 file without truncating the previous version."""

from pathlib import Path
from tempfile import NamedTemporaryFile

from .job_control import throw_if_cancelled


def write_text_atomic(path: Path, text: str, *, newline: str | None = None, cancel_event=None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    stream = NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8", newline=newline, delete=False)
    temporary = Path(stream.name)
    try:
        with stream:
            stream.write(text)
        throw_if_cancelled(cancel_event)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
