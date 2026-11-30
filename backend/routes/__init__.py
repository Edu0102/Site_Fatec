import re
from urllib.parse import urlsplit

from flask import request

POP_UNAVAILABLE = {"error": "POP not found or not available."}


def json_body():
    """O corpo JSON como dict; {} se estiver ausente, inválido ou não for um objeto."""
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def json_field(name):
    """Lê um campo de texto do corpo JSON; o que estiver ausente ou não for texto vira ""."""
    value = json_body().get(name)
    if not isinstance(value, str):
        return ""
    try:
        value.encode("utf-8")  # surrogates isolados não podem ter hash nem ser armazenados
    except UnicodeEncodeError:
        return ""
    return value


def json_tags():
    """As "tags" do corpo: nomes sem espaços extras, vazios e repetições sem diferença de maiúsculas removidos; [] se ausentes.
    None quando não for uma lista de textos, quando um nome tiver mais de 40 caracteres ou quando houver mais de 20."""
    value = json_body().get("tags", [])
    if not isinstance(value, list) or not all(isinstance(t, str) for t in value):
        return None
    try:
        for t in value:
            t.encode("utf-8")  # surrogates isolados não podem ser armazenados
    except UnicodeEncodeError:
        return None
    names, seen = [], set()
    for t in (t.strip() for t in value):
        if t and t.lower() not in seen:
            seen.add(t.lower())
            names.append(t)
    if len(names) > 20 or any(len(t) > 40 for t in names):
        return None
    return names


def json_int(name):
    """Lê um campo de número inteiro que caiba no INTEGER do SQLite; None caso contrário (booleanos não contam)."""
    value = json_body().get(name)
    if isinstance(value, bool) or not isinstance(value, int) or not -2**63 <= value < 2**63:
        return None
    return value


def json_bool(name):
    """Lê um campo verdadeiro/falso; None quando for qualquer outra coisa."""
    value = json_body().get(name)
    return value if isinstance(value, bool) else None


def to_http(result, ok_message, not_found_message, conflict_message="Conflict."):
    """Transforma o resultado de escrita do repositório na resposta JSON que o ToHttp do C# gerava."""
    if result == "ok":
        return {"message": ok_message}, 200
    if result == "not_found":
        return {"error": not_found_message}, 404
    if result == "conflict":
        return {"error": conflict_message}, 409
    if result == "forbidden":
        return {"error": "Forbidden."}, 403
    raise ValueError(f"unknown write result: {result}")


def valid_url(url):
    """Um endereço web real: http(s), um host formado por rótulos separados por pontos, sem espaços. Bloqueia links javascript:/data:."""
    if not url or len(url) > 2000 or re.search(r"\s", url):
        return False
    try:
        parts = urlsplit(url)
        host = parts.hostname
        parts.port  # lança ValueError para uma porta inválida
    except ValueError:
        return False
    return parts.scheme.lower() in ("http", "https") and bool(host) and re.fullmatch(r"[\w-]+(\.[\w-]+)*", host) is not None
