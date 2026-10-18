"""Build bounded ASCII filenames and reserve collision-free destinations."""

import os
from pathlib import Path
from typing import Set

from .parse import Document


MAX_NAME = 120


def build_name(document: Document) -> str:
    """Preserve the date, kind and issuer when bounding long identifiers."""
    kind = document.kind or "SEM-TIPO"
    prefix = f"{document.date}_{kind}_"
    suffix = f"_{document.issuer}.pdf"
    number = document.number[:MAX_NAME - len(prefix) - len(suffix)]
    return prefix + number + suffix


def destination_for(source: Path, name: str, reserved: Set[Path]) -> Path:
    candidate = source.with_name(name)
    if candidate == source and candidate not in reserved:
        reserved.add(candidate)
        return candidate
    stem = Path(name).stem
    index = 1
    while os.path.lexists(candidate) or candidate in reserved:
        index += 1
        suffix = f"_{index}.pdf"
        candidate = source.with_name(stem[:MAX_NAME - len(suffix)] + suffix)
    reserved.add(candidate)
    return candidate
