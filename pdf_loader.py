from typing import List, Dict
import fitz  # PyMuPDF
from ..utils.text_cleaning import clean_text

def read_pdf(path: str) -> Dict:
    doc = fitz.open(path)
    texts = []
    for page in doc:
        texts.append(page.get_text("text"))
    text = clean_text("\n".join(texts))
    return {
        "id": path,
        "title": path.split("/")[-1],
        "source": "file",
        "text": text
    }
