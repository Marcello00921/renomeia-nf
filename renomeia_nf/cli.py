"""Command-line planning and opt-in, no-overwrite application."""

import argparse
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .extract import extract_text
from .naming import build_name, destination_for
from .parse import parse_text


def apply_rename(source: Path, destination: Path) -> None:
    """Create the destination exclusively, then remove the source name.

    Hard links give no-overwrite behavior on both Windows and POSIX, including
    concurrent destination creation. Unsupported filesystems fail safely.
    """
    os.link(source, destination)
    source.unlink()


def _collect(paths: Sequence[Path], recursive: bool) -> Tuple[List[Path], List[Dict[str, Any]]]:
    files: List[Path] = []
    errors: List[Dict[str, Any]] = []
    seen = set()

    def add(path: Path) -> None:
        path = path.absolute()
        if path not in seen:
            seen.add(path)
            files.append(path)

    def walk_error(error: OSError) -> None:
        errors.append({"old": str(error.filename), "new": None,
                       "status": "skipped", "reason": f"Cannot list folder: {error}"})

    for path in paths:
        if path.is_file() or path.is_symlink():
            add(path)
        else:
            for root, directories, names in os.walk(path, onerror=walk_error):
                directories.sort()
                for name in sorted(names):
                    if Path(name).suffix.lower() == ".pdf":
                        add(Path(root) / name)
                if not recursive:
                    break
    return files, errors


def _plan(files: Sequence[Path]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    reserved = set()
    for source in files:
        row: Dict[str, Any] = {"old": str(source), "new": None, "status": "skipped"}
        try:
            if source.is_symlink():
                raise ValueError("Symbolic links are skipped")
            text = extract_text(source)
            if not text.strip():
                raise ValueError("PDF has no text; scanned images require OCR")
            document = parse_text(text)
            if document.kind is None:
                raise ValueError("Unrecognized document kind")
            target = destination_for(source, build_name(document), reserved)
            row.update(new=str(target), status="unchanged" if target == source else "planned")
        except Exception as error:
            # Malformed/encrypted PDFs must not abort other files in the batch.
            row["reason"] = str(error) or type(error).__name__
        rows.append(row)
    return rows


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Rename invoice PDFs offline; dry run by default.")
    parser.add_argument("paths", metavar="PATH", nargs="+", type=Path, help="PDF files or folders")
    parser.add_argument("--recursive", action="store_true", help="Search subfolders")
    parser.add_argument("--apply", action="store_true", help="Apply the planned renames")
    parser.add_argument("--json", action="store_true", help="Print the plan and summary as JSON")
    args = parser.parse_args(argv)
    for path in args.paths:
        if not path.exists():
            parser.error(f"Path does not exist: {path}")
        if path.is_symlink() and path.is_dir():
            parser.error(f"Symbolic link folders are not supported: {path}")
        if not path.is_dir() and (not path.is_file() or path.suffix.lower() != ".pdf"):
            parser.error(f"Expected a PDF file or folder: {path}")

    files, errors = _collect(args.paths, args.recursive)
    rows = _plan(files) + errors
    if args.apply:
        for row in rows:
            if row["status"] == "planned":
                try:
                    apply_rename(Path(row["old"]), Path(row["new"]))
                    row["status"] = "renamed"
                except OSError as error:
                    row.update(status="skipped", reason=f"Cannot rename: {error}")
    summary = {status: sum(row["status"] == status for row in rows)
               for status in ("planned", "renamed", "unchanged", "skipped")}
    if args.json:
        print(json.dumps({"dry_run": not args.apply, "files": rows, "summary": summary}))
    else:
        for row in rows:
            if row["status"] == "skipped":
                print(f"{Path(row['old']).name}: skipped ({row['reason']})")
            else:
                print(f"{Path(row['old']).name} -> {Path(row['new']).name}")
        print(", ".join(f"{count} {status}" for status, count in summary.items()))
    return 1 if summary["skipped"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
