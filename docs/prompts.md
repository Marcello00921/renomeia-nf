# Prompts given to Codex

Every prompt sent to Codex CLI (`codex exec`, sandbox `workspace-write`) to build this repository, verbatim and in order. Codex also read [AGENTS.md](../AGENTS.md) on every run.

## Prompt 1

First build, from an empty folder (only AGENTS.md and LICENSE). Codex wrote the package, the CLI and 74 tests in about 4 minutes.

```text
Read AGENTS.md first and follow it.

Build renomeia-nf from scratch in this folder:

1. `pyproject.toml` (setuptools, Python >= 3.9, dependency `pypdf`, optional
   extra `test = ["pytest", "reportlab"]`, console script `renomeia-nf =
   renomeia_nf.cli:main`).
2. The package `renomeia_nf/` with `extract.py`, `parse.py`, `naming.py`,
   `cli.py`, as described in AGENTS.md.
3. What the parser must recognize in the extracted text:
   - kind: NF-e (text contains "DANFE" or "NF-e" / "Nota Fiscal Eletrônica"),
     NFS-e ("NFS-e" or "Nota Fiscal de Serviço"), boleto (a 47-digit
     "linha digitável", with or without dots and spaces, or the words
     "Beneficiário" plus "Vencimento"). Output tag: `NFe`, `NFSe`, `Boleto`.
   - date: for invoices the issue date ("Data de Emissão", "Emissão",
     "Data e Hora de Emissão"); for boletos the due date ("Vencimento").
     Accept dd/mm/yyyy and yyyy-mm-dd. Output ISO yyyy-mm-dd.
   - number: invoice number ("Número", "Nº", "N°", "Número da Nota"),
     zero-padded to 6 digits; for boletos use "Nosso Número" if present,
     else the amount as `R$1234,56`.
   - issuer: the name after "Razão Social", "Prestador de Serviços",
     "Emitente" or "Beneficiário"; uppercase, accents stripped, spaces to
     `-`, only A-Z 0-9 and `-`, max 40 characters, common suffixes
     (LTDA, ME, EIRELI, S/A, SA) removed.
4. CLI: `renomeia-nf PATH [PATH ...]` (files or folders, folders not
   recursive unless `--recursive`), default dry run printing
   `old -> new` per file and a summary line; `--apply` renames;
   `--json` prints the plan as JSON; exit code 0 when all good, 1 when at
   least one file was skipped, 2 on bad usage.
5. Tests in `tests/` with pytest. `conftest.py` builds fake PDFs with
   reportlab in `tmp_path`: one NF-e, one NFS-e, one boleto, one with
   missing fields, one image-only PDF with no text, two that would get the
   same name (collision), one with accents in the issuer name. Cover dry run
   (nothing renamed), `--apply`, collisions, `--json`, and the exit codes.

Run `python -m pytest -q` and fix until it passes. Do not create a README
yet. Do not commit.
```

## Prompt 2

Fixes after I ran the tests from another folder (74 failed with ModuleNotFoundError), plus CI and the README drafts.

```text
Read AGENTS.md again. Three fixes and the docs:

1. The tests only pass when pytest runs from the repository root. Running
   `python -m pytest -q /path/to/renomeia-nf` from another folder fails with
   `ModuleNotFoundError: No module named 'renomeia_nf'`, and
   `--basetemp=.pytest_tmp` creates a `.pytest_tmp` folder in whatever the
   current directory is. Make the tests work from any directory: add
   `pythonpath = ["."]` and `testpaths = ["tests"]` to the pytest config and
   drop the custom `--basetemp` (use pytest's default `tmp_path`). If the
   default temp folder fails on Windows, tell me why instead of hiding it.
2. Delete `WORK_STATE.md`. It is a note for you, not part of the project.
3. Add `.github/workflows/tests.yml`: run `pip install -e ".[test]"` and
   `python -m pytest -q` on ubuntu-latest and windows-latest, Python 3.9 and
   3.12.
4. Write `README.md` in English and `README.pt-BR.md` in Brazilian
   Portuguese, same content: what it does (with an example of the dry-run
   output, copied from a real run against a synthetic PDF), install
   (`pip install git+https://github.com/Marcello00921/renomeia-nf`), usage
   with every flag, the naming rules and placeholders, exit codes, how to run
   the tests, and a link between the two languages at the top. Leave a section
   titled `## Built with Codex` (pt-BR: `## Feito com o Codex`) with only the
   line `TODO` inside; I will write it myself. License: MIT, see LICENSE.

Run `python -m pytest -q` from the repository root AND from its parent
folder, and show me both results. Do not commit.
```

## Prompt 3

After a review of the parser (done with Claude Code), tests/test_layouts.py was written outside Codex. Its 3 tests failed on the Codex code (SEM-EMITENTE, 000077, CLIENTE-FICTICIO). Codex fixed the parser without touching that file (checked by hash); 105 tests pass.

```text
I reviewed the parser and wrote `tests/test_layouts.py` by hand. Its 3 tests
fail today:

- `test_nfse_section_header_then_razao_social`: got `SEM-EMITENTE`. The label
  `PRESTADOR DE SERVICOS` matches the section header, the next line is
  `Razao Social: ...`, the value is cut at that label and becomes empty, and
  the parser never tries the next occurrence.
- `test_nfse_rps_number_does_not_win`: got `000077`. `Numero` matched inside
  `RPS Numero` before `Numero da Nota`.
- `test_tomador_block_first_still_picks_prestador`: got `CLIENTE-FICTICIO`.
  The issuer is the prestador/emitente/beneficiario, never the tomador,
  destinatario or pagador.

Fix the parser, not the tests. Rules:
- A label with an empty value falls through to the next occurrence.
- Prefer the most specific label (`Numero da Nota` over `Numero`); ignore a
  number label that is part of `RPS`.
- When the document has party sections, read `Razao Social` / `Nome` inside
  the PRESTADOR / EMITENTE / BENEFICIARIO section and ignore the TOMADOR /
  DESTINATARIO / PAGADOR section.

Do not edit `tests/test_layouts.py`. Keep every existing test passing. Run
`python -m pytest -q` and show the result. Do not commit.
```
