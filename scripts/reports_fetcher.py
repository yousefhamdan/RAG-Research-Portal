from pathlib import Path

import win32com.client
from docx import Document
from odf.element import Node
from odf.opendocument import load
from odf.text import P
from openpyxl import load_workbook

from db.mongodb import ItcReports


def read_docx(path: str) -> str:
    doc = Document(path)
    full_text = [para.text for para in doc.paragraphs]
    return "\n".join(full_text)


def extract_text(node: Node) -> str:
    text_parts = []
    for child in node.childNodes:
        if child.nodeType == 3:
            text_parts.append(child.data)
        elif child.hasChildNodes():
            text_parts.append(extract_text(child))
    return "".join(text_parts)


def read_odt(path: str) -> str:
    textdoc = load(path)
    paragraphs = textdoc.getElementsByType(P)
    text = [extract_text(p).strip() for p in paragraphs if extract_text(p).strip()]
    return "\n\n".join(text)


def read_doc(path: str) -> str:
    word = win32com.client.Dispatch("Word.Application")
    doc = word.Documents.Open(path)
    text = doc.Content.Text
    doc.Close()
    word.Quit()
    return text.strip()


base_paths = [
    Path(r"\\192.168.1.26\ITC Databank\Reports\Research Reports"),
    Path(r"\\192.168.1.26\ITC Databank\Reports\Categorized News Clips Reports\2023\Monthly conclusion"),
    Path(r"\\192.168.1.26\ITC Databank\Reports\Categorized News Clips Reports\2024\Monthly conclusion"),
    Path(r"\\192.168.1.26\ITC Databank\Reports\Categorized News Clips Reports\2025\Monthly conclusion"),
]

db = ItcReports()
db.connect()

paths_docs = db.fetch_stored_paths(query={"_id": 0, "path": 1})
paths_in_db = [doc["path"] for doc in paths_docs]


for base_path in base_paths:
    for doc_path in base_path.rglob(f"*"):

        doc_path_str = str(doc_path)
        parts = doc_path_str.split("\\")[3:]
        final_doc_path = "\\" + "\\".join(parts)

        if final_doc_path in paths_in_db:
            continue
        title = doc_path.stem

        if doc_path_str.endswith(".docx"):
            content = read_docx(doc_path)
        elif doc_path_str.endswith(".odt"):
            content = read_odt(doc_path)
        elif doc_path_str.endswith(".doc"):
            content = read_doc(str(doc_path))
        else:
            print(f"New extention: {doc_path_str}")
            continue

        year = doc_path.parts[3]
        report_type = doc_path.parts[2]

        db.insert_document(title=title, content=content, year=year, report_type=report_type, path=final_doc_path)

db.disconnect()
