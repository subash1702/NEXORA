import re

def clean_text(text: str) -> str:
    if not text:
        return ""
    # normalize whitespace and remove control chars
    text = text.replace("\u00a0", " ")
    text = re.sub(r"[\r\t]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text
