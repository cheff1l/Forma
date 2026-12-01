"""PDF import extracts selectable text and reports unreadable files clearly."""
import base64
import io

import pytest
from fastapi import HTTPException
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from backend.quiz_api import extract_pdf_material


def pdf_bytes(with_text=True):
    writer = PdfWriter()
    page = writer.add_blank_page(width=612, height=792)
    if with_text:
        font = writer._add_object(DictionaryObject({
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }))
        page[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({NameObject("/F1"): font}),
        })
        stream = DecodedStreamObject()
        stream.set_data(b"BT /F1 12 Tf 40 700 Td (Python supports data analysis and web development. This is a learning example.) Tj ET")
        page[NameObject("/Contents")] = writer._add_object(stream)
    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()


def test_pdf_material_extracts_text():
    result = extract_pdf_material(base64.b64encode(pdf_bytes()).decode())
    assert result["pages"] == 1
    assert "Python supports data analysis" in result["material"]


def test_pdf_material_explains_scanned_or_empty_file():
    with pytest.raises(HTTPException, match="OCR") as error:
        extract_pdf_material(base64.b64encode(pdf_bytes(with_text=False)).decode())
    assert error.value.status_code == 422


def test_pdf_material_rejects_non_pdf():
    with pytest.raises(HTTPException) as error:
        extract_pdf_material(base64.b64encode(b"not a pdf").decode())
    assert error.value.status_code == 400
