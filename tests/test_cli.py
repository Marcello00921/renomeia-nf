import json
from pathlib import Path
import subprocess
import sys

import pytest


def run(*args):
    from renomeia_nf.cli import main

    return main([str(arg) for arg in args])


def test_dry_run_preserves_files(nfe, capsys):
    before = nfe.read_bytes()
    assert run(nfe) == 0
    output = capsys.readouterr().out
    assert "input.pdf -> 2026-10-18_NFe_000123_EMPRESA-EXEMPLO.pdf" in output
    assert "planned" in output and "skipped" in output
    assert nfe.read_bytes() == before
    assert list(nfe.parent.iterdir()) == [nfe]


def test_apply_renames_and_second_run_is_noop(nfe, capsys):
    content = nfe.read_bytes()
    target = nfe.with_name("2026-10-18_NFe_000123_EMPRESA-EXEMPLO.pdf")
    assert run(nfe, "--apply") == 0
    assert not nfe.exists()
    assert target.read_bytes() == content
    assert run(target, "--apply", "--json") == 0
    output = capsys.readouterr().out.splitlines()[-1]
    assert json.loads(output)["files"][0]["status"] == "unchanged"
    assert list(target.parent.iterdir()) == [target]


def test_collision_reservations_and_existing_destination(collision, capsys):
    first, second = collision
    existing = first.with_name("2026-10-18_NFe_000123_EMPRESA-EXEMPLO.pdf")
    existing.write_bytes(b"existing destination")
    contents = [p.read_bytes() for p in collision]
    assert run(first, second, "--json") == 0
    dry = json.loads(capsys.readouterr().out)
    assert [Path(row["new"]).name for row in dry["files"]] == [
        existing.stem + "_2.pdf", existing.stem + "_3.pdf"]
    assert all(p.exists() for p in collision)
    assert run(first, second, "--apply") == 0
    assert existing.read_bytes() == b"existing destination"
    assert existing.with_name(existing.stem + "_2.pdf").read_bytes() == contents[0]
    assert existing.with_name(existing.stem + "_3.pdf").read_bytes() == contents[1]


def test_json_plan(nfse, capsys):
    assert run(nfse, "--json") == 0
    result = json.loads(capsys.readouterr().out)
    assert result["dry_run"] is True
    assert result["summary"] == {"planned": 1, "renamed": 0, "unchanged": 0, "skipped": 0}
    assert Path(result["files"][0]["new"]).name == "2026-10-17_NFSe_000045_EMPRESA-MODELO.pdf"


def test_no_text_skipped(image_only, nfe, capsys):
    assert run(image_only, nfe, "--apply", "--json") == 1
    result = json.loads(capsys.readouterr().out)
    assert result["files"][0]["status"] == "skipped"
    assert "no text" in result["files"][0]["reason"].lower()
    assert image_only.exists()
    assert result["summary"]["renamed"] == 1


@pytest.mark.parametrize("content", [b"not a PDF", b""])
def test_broken_pdf_skipped(tmp_path, content, capsys):
    path = tmp_path / "broken.pdf"
    path.write_bytes(content)
    assert run(path, "--json") == 1
    assert json.loads(capsys.readouterr().out)["summary"]["skipped"] == 1
    assert path.read_bytes() == content


def test_unknown_document_skipped(make_pdf, capsys):
    path = make_pdf("Documento de exemplo sem tipo reconhecido")
    assert run(path, "--apply", "--json") == 1
    assert "unrecognized" in json.loads(capsys.readouterr().out)["files"][0]["reason"].lower()
    assert path.exists()


def test_folders_recursion_and_deduplication(make_pdf, tmp_path, capsys):
    make_pdf("DANFE", "top.PDF")
    make_pdf("NFS-e", "nested/child.pdf")
    (tmp_path / "ignored.txt").write_text("example", encoding="utf-8")
    assert run(tmp_path, "--json") == 0
    assert len(json.loads(capsys.readouterr().out)["files"]) == 1
    assert run(tmp_path, tmp_path / "top.PDF", "--recursive", "--json") == 0
    assert len(json.loads(capsys.readouterr().out)["files"]) == 2


@pytest.mark.parametrize("arguments", [[], ["--unknown"]])
def test_bad_usage(arguments):
    with pytest.raises(SystemExit) as exc:
        run(*arguments)
    assert exc.value.code == 2


def test_missing_path_is_bad_usage(tmp_path):
    with pytest.raises(SystemExit) as exc:
        run(tmp_path / "absent.pdf")
    assert exc.value.code == 2


def test_explicit_non_pdf_is_bad_usage(tmp_path):
    path = tmp_path / "example.txt"
    path.write_text("example", encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        run(path)
    assert exc.value.code == 2


def test_module_entry_point(nfe):
    result = subprocess.run([sys.executable, "-m", "renomeia_nf.cli", str(nfe), "--json"],
                            cwd=Path(__file__).resolve().parents[1],
                            capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["summary"]["planned"] == 1


def test_destination_created_after_plan_is_not_overwritten(nfe, monkeypatch, capsys):
    import renomeia_nf.cli as cli

    original = cli.apply_rename
    target = nfe.with_name("2026-10-18_NFe_000123_EMPRESA-EXEMPLO.pdf")
    content = nfe.read_bytes()

    def competing_writer(source, destination):
        destination.write_bytes(b"concurrent destination")
        return original(source, destination)

    monkeypatch.setattr(cli, "apply_rename", competing_writer)
    assert run(nfe, "--apply", "--json") == 1
    assert target.read_bytes() == b"concurrent destination"
    assert nfe.read_bytes() == content
    assert json.loads(capsys.readouterr().out)["summary"]["skipped"] == 1


def test_long_names_stay_bounded_after_collision(make_pdf, capsys):
    from renomeia_nf.naming import build_name
    from renomeia_nf.parse import parse_text

    text = "DANFE\nNúmero: " + "1" * 150 + "\nEmitente: EMPRESA EXEMPLO " + "A" * 50
    first = make_pdf(text, "first.pdf")
    second = make_pdf(text, "second.pdf")
    target = first.with_name(build_name(parse_text(text)))
    target.write_bytes(b"existing destination")
    assert run(first, second, "--apply", "--json") == 0
    result = json.loads(capsys.readouterr().out)
    for row in result["files"]:
        destination = Path(row["new"])
        assert len(destination.name) <= 120
        assert destination.exists()
    assert target.read_bytes() == b"existing destination"


def test_bad_usage_is_checked_before_any_rename(nfe, tmp_path):
    with pytest.raises(SystemExit) as exc:
        run(nfe, tmp_path / "absent.pdf", "--apply")
    assert exc.value.code == 2
    assert nfe.exists()
