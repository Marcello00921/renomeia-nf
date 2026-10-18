import re

import pytest


def parsed(path):
    from renomeia_nf.extract import extract_text
    from renomeia_nf.parse import parse_text

    return parse_text(extract_text(path))


@pytest.mark.parametrize("fixture,expected", [
    ("nfe", ("NFe", "2026-10-18", "000123", "EMPRESA-EXEMPLO")),
    ("nfse", ("NFSe", "2026-10-17", "000045", "EMPRESA-MODELO")),
    ("boleto", ("Boleto", "2026-10-20", "123456789", "EMPRESA-EXEMPLO")),
    ("missing", ("NFe", "SEM-DATA", "SEM-NUMERO", "SEM-EMITENTE")),
    ("accents", ("NFe", "2026-10-18", "000009", "EMPRESA-EXEMPLO-ACUCAR")),
])
def test_document_fixtures(request, fixture, expected):
    doc = parsed(request.getfixturevalue(fixture))
    assert (doc.kind, doc.date, doc.number, doc.issuer) == expected


@pytest.mark.parametrize("marker,kind", [
    ("DANFE", "NFe"), ("NF-e", "NFe"), ("Nota Fiscal Eletrônica", "NFe"),
    ("NFS-e", "NFSe"), ("Nota Fiscal de Serviço", "NFSe"),
    ("Nota Fiscal de Serviços Eletrônica", "NFSe"),
    ("1" * 47, "Boleto"),
    ("11111.11111 11111.111111 11111.111111 1 11111111111111", "Boleto"),
    ("Beneficiário: EMPRESA EXEMPLO\nVencimento: 20/10/2026", "Boleto"),
])
def test_kind_markers(make_pdf, marker, kind):
    assert parsed(make_pdf(marker)).kind == kind


@pytest.mark.parametrize("label", ["Data de Emissão", "Emissão", "Data e Hora de Emissão"])
@pytest.mark.parametrize("value", ["18/10/2026", "2026-10-18"])
def test_issue_dates_ignore_other_dates(make_pdf, label, value):
    doc = parsed(make_pdf(f"DANFE\nVencimento: 01/01/2027\n{label}: {value}"))
    assert doc.date == "2026-10-18"


@pytest.mark.parametrize("label", ["Número", "Nº", "N°", "Número da Nota"])
def test_invoice_number_labels(make_pdf, label):
    assert parsed(make_pdf(f"DANFE\n{label}: 42")).number == "000042"


@pytest.mark.parametrize("label", ["Razão Social", "Prestador de Serviços", "Emitente", "Beneficiário"])
@pytest.mark.parametrize("suffix", ["LTDA", "ME", "EIRELI", "S/A", "SA", "LTDA ME"])
def test_issuer_labels_and_suffixes(make_pdf, label, suffix):
    assert parsed(make_pdf(f"DANFE\n{label}: EMPRESA EXEMPLO {suffix}")).issuer == "EMPRESA-EXEMPLO"


def test_boleto_amount_fallback_and_due_date(make_pdf):
    doc = parsed(make_pdf("Beneficiário: EMPRESA EXEMPLO\nEmissão: 01/10/2026\n"
                          "Vencimento: 2026-10-20\nValor do Documento: R$ 1.234,56"))
    assert (doc.date, doc.number) == ("2026-10-20", "R$1234,56")


def test_boleto_amount_with_currency_without_label(make_pdf):
    doc = parsed(make_pdf("1" * 47 + "\nVencimento: 20/10/2026\nR$ 1.234,56"))
    assert doc.number == "R$1234,56"


@pytest.mark.parametrize("digits", ["1" * 46, "1" * 48, "1 " + "1" * 47])
def test_digit_line_requires_exactly_47_digits(make_pdf, digits):
    assert parsed(make_pdf(digits)).kind is None


def test_boleto_without_due_date_does_not_use_issue_date(make_pdf):
    doc = parsed(make_pdf("1" * 47 + "\nEmissão: 18/10/2026"))
    assert (doc.date, doc.number, doc.issuer) == ("SEM-DATA", "SEM-NUMERO", "SEM-EMITENTE")


def test_multiline_fields(make_pdf):
    doc = parsed(make_pdf("DANFE\nData de Emissão\n18/10/2026\nNúmero\n12\n"
                          "Razão Social\nEMPRESA EXEMPLO LTDA\nCNPJ: 11.222.333/0001-00"))
    assert (doc.date, doc.number, doc.issuer, doc.cnpj) == (
        "2026-10-18", "000012", "EMPRESA-EXEMPLO", "11.222.333/0001-00")


def test_invalid_dates_and_empty_labels_are_not_guessed(make_pdf):
    doc = parsed(make_pdf("DANFE\nData de Emissão: 31/02/2026\nNúmero:\nRazão Social:\n"
                          "CNPJ: 11.222.333/0001-00\nVencimento: 18/10/2026"))
    assert (doc.date, doc.number, doc.issuer) == ("SEM-DATA", "SEM-NUMERO", "SEM-EMITENTE")


def test_filename_limits_and_characters(make_pdf):
    from renomeia_nf.naming import build_name

    doc = parsed(make_pdf('DANFE\nNúmero: ' + '1' * 150 + '\nEmitente: EMPRESA EXEMPLO / : * ? " < > | ' + 'Á' * 80))
    name = build_name(doc)
    assert len(doc.issuer) <= 40
    assert len(name) <= 120
    assert name.isascii()
    assert not re.search(r'[\\/:*?"<>|]', name)
    assert not name.rstrip(".pdf").endswith((".", " "))


def test_empty_fields_fall_through_to_later_occurrences(make_pdf):
    doc = parsed(make_pdf("NFS-e\nEmissao:\nNumero da Nota:\nRazao Social:\n"
                          "Emissao: 18/10/2026\nNumero da Nota: 42\n"
                          "Razao Social: EMPRESA EXEMPLO LTDA"))
    assert (doc.date, doc.number, doc.issuer) == (
        "2026-10-18", "000042", "EMPRESA-EXEMPLO")


def test_specific_invoice_number_precedes_generic_number(make_pdf):
    doc = parsed(make_pdf("NFS-e\nNumero: 77\nNumero da Nota: 456"))
    assert doc.number == "000456"


@pytest.mark.parametrize("rps_label", ["RPS Numero", "Numero do RPS", "RPS Nº"])
@pytest.mark.parametrize("invoice", ["", "\nNumero: 42"])
def test_rps_labels_are_ignored(make_pdf, rps_label, invoice):
    doc = parsed(make_pdf(f"NFS-e\n{rps_label}: 77{invoice}"))
    assert doc.number == ("000042" if invoice else "SEM-NUMERO")


@pytest.mark.parametrize("issuer", ["PRESTADOR DE SERVICOS", "EMITENTE", "BENEFICIARIO"])
@pytest.mark.parametrize("recipient", ["TOMADOR DE SERVICOS", "DESTINATARIO", "PAGADOR"])
@pytest.mark.parametrize("name_label", ["Razao Social", "Nome"])
def test_names_are_scoped_to_issuer_sections(make_pdf, issuer, recipient, name_label):
    doc = parsed(make_pdf(f"DANFE\n{recipient}\n{name_label}: CLIENTE FICTICIO LTDA\n"
                          f"{issuer}\n{name_label}: EMPRESA EXEMPLO LTDA\n"
                          f"{recipient}\n{name_label}: OUTRO CLIENTE FICTICIO LTDA"))
    assert doc.issuer == "EMPRESA-EXEMPLO"


@pytest.mark.parametrize("issuer", ["", "PRESTADOR DE SERVICOS\n"])
def test_recipient_is_not_used_when_issuer_is_missing(make_pdf, issuer):
    doc = parsed(make_pdf(f"NFS-e\n{issuer}TOMADOR DE SERVICOS\n"
                          "Razao Social: CLIENTE FICTICIO LTDA"))
    assert doc.issuer == "SEM-EMITENTE"
