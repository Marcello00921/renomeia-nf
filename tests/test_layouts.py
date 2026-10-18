"""Layouts closer to real documents. Written outside Codex, in a review
of the Codex-generated parser done with Claude Code (see docs/prompts.md,
prompt 3). All data is fake."""

from renomeia_nf.extract import extract_text
from renomeia_nf.parse import parse_text


def parsed(make_pdf, text):
    return parse_text(extract_text(make_pdf(text)))


def test_nfse_section_header_then_razao_social(make_pdf):
    # Most NFS-e layouts print a section header, then the labeled fields.
    doc = parsed(make_pdf, "\n".join([
        "NFS-e - Nota Fiscal de Servicos Eletronica",
        "Numero da Nota: 123",
        "Data de Emissao: 18/10/2026",
        "PRESTADOR DE SERVICOS",
        "Razao Social: EMPRESA EXEMPLO SERVICOS LTDA",
        "CNPJ: 11.222.333/0001-00",
        "TOMADOR DE SERVICOS",
        "Razao Social: CLIENTE FICTICIO LTDA",
    ]))
    assert doc.issuer == "EMPRESA-EXEMPLO-SERVICOS"
    assert doc.number == "000123"


def test_nfse_rps_number_does_not_win(make_pdf):
    # The RPS number is printed near the invoice number; the invoice wins.
    doc = parsed(make_pdf, "\n".join([
        "NFS-e - Nota Fiscal de Servicos Eletronica",
        "RPS Numero: 77",
        "Numero da Nota: 456",
        "Data de Emissao: 18/10/2026",
        "Prestador de Servicos: EMPRESA EXEMPLO LTDA",
    ]))
    assert doc.number == "000456"


def test_tomador_block_first_still_picks_prestador(make_pdf):
    doc = parsed(make_pdf, "\n".join([
        "NFS-e",
        "TOMADOR DE SERVICOS",
        "Razao Social: CLIENTE FICTICIO LTDA",
        "PRESTADOR DE SERVICOS",
        "Razao Social: EMPRESA EXEMPLO SERVICOS LTDA",
        "Numero: 9",
        "Emissao: 01/10/2026",
    ]))
    assert doc.issuer == "EMPRESA-EXEMPLO-SERVICOS"
