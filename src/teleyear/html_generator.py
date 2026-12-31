import json, os, re
from pathlib import Path

SCHEMA = Path(__file__).with_name("schema.json")

_TYPES = {
    "object": lambda value: isinstance(value, dict),
    "array": lambda value: isinstance(value, list),
    "string": lambda value: isinstance(value, str),
    "integer": lambda value: isinstance(value, int) and not isinstance(value, bool),
    "number": lambda value: isinstance(value, (int, float)) and not isinstance(value, bool),
    "boolean": lambda value: isinstance(value, bool),
    "null": lambda value: value is None,
}


class ValidationError(ValueError):
    pass


def _resolve(ref, root):
    if not ref.startswith("#/"):
        raise ValidationError(f"Неподдерживаемая ссылка схемы: {ref}")
    node = root
    for part in ref[2:].split("/"):
        node = node[part.replace("~1", "/").replace("~0", "~")]
    return node


def _validate(value, schema, root, path="$"):
    if isinstance(schema, bool):
        if not schema:
            raise ValidationError(f"{path}: значение запрещено схемой")
        return
    if "$ref" in schema:
        _validate(value, _resolve(schema["$ref"], root), root, path)
        return
    if "anyOf" in schema:
        for option in schema["anyOf"]:
            try:
                _validate(value, option, root, path)
                break
            except ValidationError:
                continue
        else:
            raise ValidationError(f"{path}: значение не подходит ни под один вариант")
    if "type" in schema:
        expected = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_TYPES[t](value) for t in expected):
            raise ValidationError(f"{path}: неверный тип данных")
    if "const" in schema and value != schema["const"]:
        raise ValidationError(f"{path}: ожидается {schema['const']!r}")
    if "enum" in schema and not any(value == item for item in schema["enum"]):
        raise ValidationError(f"{path}: недопустимое значение")
    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            raise ValidationError(f"{path}: слишком короткая строка")
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            raise ValidationError(f"{path}: слишком длинная строка")
        if "pattern" in schema and re.search(schema["pattern"], value) is None:
            raise ValidationError(f"{path}: строка не соответствует шаблону")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            raise ValidationError(f"{path}: значение меньше минимума")
        if "maximum" in schema and value > schema["maximum"]:
            raise ValidationError(f"{path}: значение больше максимума")
    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            raise ValidationError(f"{path}: слишком мало элементов")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            raise ValidationError(f"{path}: слишком много элементов")
        if "items" in schema:
            for i, item in enumerate(value):
                _validate(item, schema["items"], root, f"{path}[{i}]")
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                raise ValidationError(f"{path}: отсутствует поле {key}")
        properties = schema.get("properties", {})
        additional = schema.get("additionalProperties", True)
        for key, item in value.items():
            if key in properties:
                _validate(item, properties[key], root, f"{path}.{key}")
            elif additional is False:
                raise ValidationError(f"{path}: лишнее поле {key}")
            elif isinstance(additional, dict):
                _validate(item, additional, root, f"{path}.{key}")


def validate(data):
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    _validate(data, schema, schema)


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
