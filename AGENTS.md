# AGENTS.md — renomeia-nf

Guidance for coding agents (Codex) working in this repository.

## What this project is
A small command-line tool, in Python, that renames Brazilian invoice PDFs
(NF-e, NFS-e) and payment slips (boleto) by their content:
`<date>_<kind>_<number>_<ISSUER>.pdf`, for example
`2026-10-18_NFSe_000123_EMPRESA-X.pdf`.

## Hard rules
- **Dry run is the default.** The tool only prints the plan
  (`old name -> new name`). Files change only with `--apply`.
- **Never overwrite.** If the target name exists, add `_2`, `_3`, ...
- **No network.** No HTTP calls, no telemetry, no AI at runtime.
- **Light dependencies.** Runtime: `pypdf` only. Tests: `pytest` and
  `reportlab` (to build fake PDFs). Nothing else without asking.
- **Python 3.9+**, standard library first. Type hints, small functions.
- **Synthetic data only.** Every PDF in the tests is generated inside the
  test with reportlab. Never commit a real PDF. Never use a real company
  name, person name, e-mail, phone, CNPJ or CPF. Tax IDs in fixtures must be
  made-up numbers that FAIL the check-digit test (e.g. `11.222.333/0001-00`),
  and names like `EMPRESA EXEMPLO LTDA`.
- The parser must not require a valid check digit to extract a CNPJ: the
  tool reports, it does not validate the issuer.
- Windows matters: file names must be valid on Windows (no `\ / : * ? " < > |`,
  no trailing dot or space), max 120 characters, ASCII only (strip accents).
- If a field is not found, use a placeholder (`SEM-DATA`, `SEM-NUMERO`,
  `SEM-EMITENTE`) and never guess. A PDF with no text (scanned image) is
  skipped with a clear message, not renamed.

## Layout
- `renomeia_nf/` — package (`extract.py` reads text, `parse.py` finds fields,
  `naming.py` builds names, `cli.py` is the entry point).
- `tests/` — pytest; `tests/conftest.py` builds the fake PDFs.
- `pyproject.toml` — console script `renomeia-nf`.

## Done means
- `python -m pytest -q` passes with zero failures.
- Every new rule in the parser has a test with a synthetic PDF.
- No file outside this folder is read or written.

## Style
- Code, comments, CLI help and commit text in English. Field labels in the
  PDFs are Portuguese (that is what real documents say).
