from pathlib import Path
from typing import Callable
import io
import struct
import zlib

import pytest
from reportlab.pdfgen import canvas


@pytest.fixture
def make_pdf(tmp_path: Path) -> Callable[..., Path]:
    def build(text: str = "", name: str = "input.pdf") -> Path:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        pdf = canvas.Canvas(str(path))
        if text:
            block = pdf.beginText(40, 800)
            for line in text.splitlines():
                block.textLine(line)
            pdf.drawText(block)
        else:
            # A raster image, with no text objects or OCR layer.
            from reportlab.lib.utils import ImageReader

            def chunk(kind: bytes, data: bytes) -> bytes:
                return (struct.pack("!I", len(data)) + kind + data
                        + struct.pack("!I", zlib.crc32(kind + data)))

            png = (b"\x89PNG\r\n\x1a\n"
                   + chunk(b"IHDR", struct.pack("!2I5B", 1, 1, 8, 2, 0, 0, 0))
                   + chunk(b"IDAT", zlib.compress(b"\x00\xff\xff\xff"))
                   + chunk(b"IEND", b""))
            pdf.drawImage(ImageReader(io.BytesIO(png)), 40, 700)
        pdf.showPage()
        pdf.save()
        return path

    return build


@pytest.fixture
def nfe(make_pdf):
    return make_pdf("DANFE\nData de Emissão: 18/10/2026\nNúmero: 123\n"
                    "Razão Social: EMPRESA EXEMPLO LTDA\nCNPJ: 11.222.333/0001-00")


@pytest.fixture
def nfse(make_pdf):
    return make_pdf("NFS-e\nData e Hora de Emissão: 2026-10-17 12:30\n"
                    "Número da Nota: 45\nPrestador de Serviços: EMPRESA MODELO ME",
                    "service.pdf")


@pytest.fixture
def boleto(make_pdf):
    return make_pdf("Beneficiário: EMPRESA EXEMPLO S/A\nVencimento: 20/10/2026\n"
                    "Nosso Número: 123456789\nValor do Documento: R$ 1.234,56",
                    "slip.pdf")


@pytest.fixture
def missing(make_pdf):
    return make_pdf("DANFE\nDocumento de exemplo sem campos.", "missing.pdf")


@pytest.fixture
def image_only(make_pdf):
    return make_pdf(name="scan.pdf")


@pytest.fixture
def collision(make_pdf):
    text = "DANFE\nEmissão: 18/10/2026\nNº: 123\nEmitente: EMPRESA EXEMPLO LTDA"
    return make_pdf(text, "first.pdf"), make_pdf(text, "second.pdf")


@pytest.fixture
def accents(make_pdf):
    return make_pdf("NF-e\nEmissão: 18/10/2026\nN°: 9\n"
                    "Emitente: EMPRESA EXEMPLO AÇÚCAR EIRELI", "accents.pdf")
