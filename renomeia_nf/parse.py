"""Recognize document types and explicitly labeled fields."""

from dataclasses import dataclass
from datetime import datetime
import re
from typing import Optional
import unicodedata


@dataclass(frozen=True)
class Document:
    kind: Optional[str]
    date: str = "SEM-DATA"
    number: str = "SEM-NUMERO"
    issuer: str = "SEM-EMITENTE"
    cnpj: Optional[str] = None


DATE_LABEL = r"(?:data\s+e\s+hora\s+de\s+emissao|data\s+de\s+emissao|emissao)"
NUMBER_LABEL = r"(?:numero\s+da\s+nota|numero|n[º°])"
ISSUER_SECTION = r"(?:prestador(?:\s+de\s+servicos)?|emitente|beneficiario)"
RECIPIENT_SECTION = r"(?:tomador(?:\s+de\s+servicos)?|destinatario|pagador)"
ISSUER_LABEL = rf"(?:razao\s+social|{ISSUER_SECTION})"
PARTY_SECTION = rf"(?:{ISSUER_SECTION}|{RECIPIENT_SECTION})"
ALL_LABELS = (
    rf"{DATE_LABEL}|{NUMBER_LABEL}|{ISSUER_LABEL}|{RECIPIENT_SECTION}|nome|cnpj|cpf|vencimento|"
    r"nosso\s+numero|valor(?:\s+do\s+documento)?|endereco|inscricao\s+municipal"
)


def _fold(text: str) -> str:
    return "".join(char for char in unicodedata.normalize("NFD", text)
                   if not unicodedata.combining(char))


def _field(text: str, label: str, exclude_rps: bool = False) -> Optional[str]:
    """Read a label's line or its immediate following nonempty line."""
    # Look ahead for values so an empty field cannot consume the next label.
    pattern = rf"(?<!\w)(?:{label})(?!\w)(?=[ \t]*:?[ \t]*(?:\n[ \t]*)?([^\n]*))"
    for match in re.finditer(pattern, text, re.IGNORECASE):
        if exclude_rps and (
            re.search(r"\brps[ \t:.-]*$", text[:match.start()], re.IGNORECASE)
            or re.match(r"[ \t]*(?:(?:do|de)[ \t]+)?rps\b",
                        text[match.end():], re.IGNORECASE)
        ):
            continue
        value = match.group(1).strip()
        # Do not mistake the following field's label for this field's value.
        value = re.split(rf"(?<!\w)(?:{ALL_LABELS})(?!\w)[ \t]*:", value,
                         maxsplit=1, flags=re.IGNORECASE)[0].strip()
        if value and not re.match(rf"^(?:{ALL_LABELS})(?!\w)", value, re.IGNORECASE):
            return value
    return None


def _issuer_field(text: str) -> Optional[str]:
    """Read issuer fields only within issuer sections when parties are labeled."""
    sections = list(re.finditer(rf"^[ \t]*({PARTY_SECTION})(?!\w)", text,
                                re.IGNORECASE | re.MULTILINE))
    if not sections:
        return _field(text, ISSUER_LABEL)
    for index, section in enumerate(sections):
        if not re.fullmatch(ISSUER_SECTION, section.group(1), re.IGNORECASE):
            continue
        end = sections[index + 1].start() if index + 1 < len(sections) else len(text)
        value = _field(text[section.start():end], rf"{ISSUER_LABEL}|nome")
        if value:
            return value
    return None


def _kind(text: str) -> Optional[str]:
    if re.search(r"\bnfs\s*-\s*e\b|nota\s+fiscal\s+de\s+servicos?\b", text, re.IGNORECASE):
        return "NFSe"
    if re.search(r"\bdanfe\b|\bnf\s*-\s*e\b|nota\s+fiscal\s+eletronica\b", text, re.IGNORECASE):
        return "NFe"
    # Match the complete digit line, never a substring of a longer identifier.
    digit_line = any(len(re.sub(r"\D", "", run.group())) == 47
                     for run in re.finditer(r"\d[\d. \t]*", text))
    if digit_line or (re.search(r"\bbeneficiario\b", text, re.IGNORECASE)
                      and re.search(r"\bvencimento\b", text, re.IGNORECASE)):
        return "Boleto"
    return None


def _date(value: Optional[str]) -> str:
    if value:
        match = re.match(r"(\d{2}/\d{2}/\d{4}|\d{4}-\d{2}-\d{2})(?!\d)", value)
        if match:
            raw = match.group(1)
            try:
                return datetime.strptime(raw, "%d/%m/%Y" if "/" in raw else "%Y-%m-%d").date().isoformat()
            except ValueError:
                pass
    return "SEM-DATA"


def _number(text: str, kind: Optional[str]) -> str:
    if kind == "Boleto":
        value = _field(text, r"nosso\s+numero")
        if value:
            match = re.match(r"\d[\d./-]*", value)
            if match:
                return re.sub(r"\D", "", match.group())
        amount = _field(text, r"valor\s+do\s+documento|valor")
        amount_pattern = r"((?:\d{1,3}(?:\.\d{3})+|\d+),\d{2})"
        if amount:
            match = re.fullmatch(r"(?:R\$\s*)?" + amount_pattern, amount, re.IGNORECASE)
            if match:
                return "R$" + match.group(1).replace(".", "")
        # Without a label, accept only a single explicit currency amount.
        amounts = re.findall(r"R\$[ \t]*" + amount_pattern + r"(?!\d)", text, re.IGNORECASE)
        if not amount and len(amounts) == 1:
            return "R$" + amounts[0].replace(".", "")
        return "SEM-NUMERO"
    for label in (r"numero\s+da\s+nota", r"numero", r"n[º°]"):
        value = _field(text, label, exclude_rps=True)
        if not value:
            continue
        match = re.match(r"\d+(?:\.\d{3})*(?!\d)", value)
        if match:
            return match.group().replace(".", "").zfill(6)
    return "SEM-NUMERO"


def _issuer(value: Optional[str]) -> str:
    if not value:
        return "SEM-EMITENTE"
    value = value.upper().strip()
    value = re.sub(r"(?:[\s,.-]+(?:LTDA|ME|EIRELI|S\s*/\s*A|SA)[\s.,]*)+$", "", value)
    value = re.sub(r"[^A-Z0-9]+", "-", value).strip("-")[:40].rstrip("-")
    return value or "SEM-EMITENTE"


def parse_text(text: str) -> Document:
    """Extract fields without inventing values or validating CNPJ digits."""
    text = _fold(text).replace("\r\n", "\n").replace("\r", "\n")
    kind = _kind(text)
    cnpj = _field(text, "cnpj")
    match = re.match(r"\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}|\d{14}", cnpj or "")
    return Document(
        kind=kind,
        date=_date(_field(text, "vencimento" if kind == "Boleto" else DATE_LABEL)),
        number=_number(text, kind),
        issuer=_issuer(_issuer_field(text)),
        cnpj=match.group() if match else None,
    )
