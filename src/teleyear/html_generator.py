import json, os
from pathlib import Path

from jsonschema import Draft202012Validator

SCHEMA = Path(__file__).with_name("schema.json")

def validate(data):
    Draft202012Validator(json.loads(SCHEMA.read_text(encoding="utf-8"))).validate(data)

MARKER = "__YEAR_REVIEW_DATA_JSON__"

def generate(data, template, output):
    template, output = Path(template), Path(output)
    if not template.is_file():
        raise FileNotFoundError("Не найден HTML-шаблон Year-Review.html")
    html = template.read_text(encoding="utf-8")
    if html.count(MARKER) != 1:
        raise ValueError("HTML-шаблон несовместим с версией TeleYear")
    text = json.dumps(data, ensure_ascii=False, allow_nan=False)
    for ch in "<>&\u2028\u2029":
        text = text.replace(ch, f"\\u{ord(ch):04x}")
    output.parent.mkdir(parents=True, exist_ok=True)
    tmp = output.with_suffix(".tmp")
    tmp.write_text(html.replace(MARKER, text), encoding="utf-8")
    os.replace(tmp, output)
    return str(output.resolve())
