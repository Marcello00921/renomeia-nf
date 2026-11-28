# renomeia-nf

English | [Português brasileiro](README.pt-BR.md)

Rename Brazilian invoice PDFs (NF-e and NFS-e) and payment slips (boletos)
using their text content. Python 3.9+ is required. The only runtime dependency
is `pypdf`. Processing is offline: no network calls, telemetry, or AI at runtime.

Dry run is the default: files change only with `--apply`.
This output was copied from a real dry run against a synthetic PDF generated
with ReportLab, containing only fictitious data:

```text
synthetic-readme.pdf -> 2026-10-18_NFe_000123_EMPRESA-EXEMPLO.pdf
1 planned, 0 renamed, 0 unchanged, 0 skipped
```

## Install

With Python and Git installed:

```sh
pip install git+https://github.com/Marcello00921/renomeia-nf
```

## Usage

```sh
renomeia-nf invoice.pdf
renomeia-nf "folder with PDFs" other.pdf
renomeia-nf invoices --recursive
renomeia-nf invoices --apply
renomeia-nf invoices --recursive --apply --json
renomeia-nf --help
```

| Argument or flag | Behavior |
| --- | --- |
| `PATH [PATH ...]` | One or more PDF files or folders. Folders include only their immediate PDFs by default. Quote paths containing spaces. |
| `--recursive` | Also search subfolders. |
| `--apply` | Apply the planned renames in each source file's folder. Without this flag, only print the plan. |
| `--json` | Print JSON containing `dry_run`, `files`, and `summary`. Each file has `old`, `new`, `status`, and a `reason` when skipped. |
| `-h`, `--help` | Show help and exit. |

The summary counts `planned`, `renamed`, `unchanged`, and `skipped` files.
An already correctly named file is `unchanged`. Unreadable, malformed,
encrypted PDFs that cannot be read, unrecognized document types, and symbolic
links are skipped with a reason. Image-only scans are skipped with a message
explaining that OCR is required; this tool does not perform OCR.
Symbolic link folders supplied as inputs are rejected.

## Naming rules

```text
<date>_<kind>_<number>_<ISSUER>.pdf
```

- Kinds are `NFe`, `NFSe`, and `Boleto`, recognized from document labels or,
  for boletos, a 47-digit payment line or beneficiary and due-date labels.
- Dates use `YYYY-MM-DD`: the issue date for invoices, the due date for boletos.
  Labeled dates accept `DD/MM/YYYY` or `YYYY-MM-DD`. Missing or invalid dates
  become `SEM-DATA`; other dates are not guessed.
- Invoice numbers have grouping dots removed and are padded to at least six
  digits. Boletos use the digits of `Nosso Número`; if absent, an explicitly
  labeled amount or a single explicit currency amount may be used, for example
  `R$1234,56`. Otherwise the number is `SEM-NUMERO`.
- Issuers come from labels such as `Razão Social`, `Prestador de Serviços`,
  `Emitente`, or `Beneficiário`. Accents are removed, letters become uppercase,
  common trailing legal suffixes (`LTDA`, `ME`, `EIRELI`, `S/A`, `SA`) are
  removed, and runs of non-alphanumeric characters become hyphens.
  The issuer is limited to 40 characters. Missing issuers become `SEM-EMITENTE`.
- CNPJ extraction does not require valid check digits; CNPJ is not part of the filename.
- Names are ASCII, valid on Windows, with no forbidden characters or trailing
  dots or spaces, and at most 120 characters including `.pdf`. Long numbers
  are truncated to fit.
- Existing targets are never overwritten. Collisions use `_2`, `_3`, and so on,
  keeping the 120-character limit, including collisions within the same batch.
- Applying a rename uses a hard link followed by removal of the source name.
  Filesystems that do not support hard links fail safely and report the file
  as skipped.

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Completed without skipped files, including dry runs and empty folders. |
| `1` | At least one file or folder was skipped or a rename failed; other files may have succeeded. |
| `2` | Invalid command-line arguments or input paths. |

## Tests

From a local checkout, install the test dependencies:

```sh
pip install -e ".[test]"
python -m pytest -q
```

From another directory, pass the checkout path (use quotes if needed):

```sh
python -m pytest -q /path/to/renomeia-nf
```

For example, from its parent folder:

```sh
python -m pytest -q renomeia-nf
```

Tests generate synthetic PDFs with ReportLab and use pytest's default
`tmp_path` temporary directories. A GitHub Actions workflow for Ubuntu and Windows with
Python 3.9 and 3.12 ships in `ci/tests.yml`; move it to `.github/workflows/`
to enable it.

## Built with Codex

This repository was written by [Codex CLI](https://github.com/openai/codex)
(`codex exec`, sandbox `workspace-write`, signed in with a ChatGPT plan), in
three prompts. Nothing here was generated at runtime: the tool itself has no AI.

- [AGENTS.md](AGENTS.md) is the brief Codex read on every run: dry run by
  default, never overwrite, no network, `pypdf` only, synthetic test data,
  Windows-safe names.
- [docs/prompts.md](docs/prompts.md) has the three prompts, verbatim.

What was checked and fixed outside Codex. To be clear about it: the review,
the extra test file and this section were done with a second coding agent
(Claude Code), not by Codex and not by hand:

1. **Tests that only passed in one folder.** Codex reported 74 passing tests.
   Run from another directory, all 74 failed (`ModuleNotFoundError`), and a
   `--basetemp` setting created a temp folder wherever pytest was started.
   Prompt 2 fixed the pytest config.
2. **A parser that read the wrong party.** Reading the code, the review suspected the
   common NFS-e layout (a `PRESTADOR DE SERVICOS` header, then
   `Razao Social:` on the next line) would fail. The review wrote
   [tests/test_layouts.py](tests/test_layouts.py): 3 of 3 failed. The
   issuer came out empty, the RPS number won over the invoice number, and the
   customer (tomador) was taken as the issuer. Prompt 3 gave Codex those
   failing tests and the rule "fix the parser, not the tests"; the file's hash
   was checked after the run. Now 105 tests pass.
3. **Housekeeping.** Codex left a private notes file (`WORK_STATE.md`); prompt
   2 removed it. Two sentences of this README were trimmed and this section added.

Every number above was measured on the run, not taken from Codex's own summary.

Written up in Portuguese for Brazilian developers: [Claude Code field guide (PT-BR)](https://guia.agrodocai.com.br/).

## License

MIT; see [LICENSE](LICENSE).
