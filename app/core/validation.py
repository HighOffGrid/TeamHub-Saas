from fastapi import Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

MESSAGES = {
    "missing": "Campo obrigatório",
    "string_type": "Deve ser um texto válido",
    "string_too_short": "Deve ter no mínimo {min_length} caracteres",
    "string_too_long": "Deve ter no máximo {max_length} caracteres",
    "string_pattern_mismatch": "Formato inválido",
    "int_parsing": "Deve ser um número inteiro válido",
    "float_parsing": "Deve ser um número válido",
    "bool_parsing": "Deve ser verdadeiro ou falso",
    "uuid_parsing": "Identificador inválido",
    "greater_than": "Deve ser maior que {gt}",
    "greater_than_equal": "Deve ser maior ou igual a {ge}",
    "less_than": "Deve ser menor que {lt}",
    "less_than_equal": "Deve ser menor ou igual a {le}",
    "enum": "Valor inválido",
    "literal_error": "Valor inválido",
    "json_invalid": "JSON inválido",
    "extra_forbidden": "Campo não permitido",
    "datetime_parsing": "Data e hora inválidas",
    "date_parsing": "Data inválida",
}


def translate_error(error: dict) -> dict:
    error_type = error.get("type", "")
    msg = error.get("msg", "")
    ctx = error.get("ctx") or {}

    if error_type == "value_error":
        if "email" in msg.lower():
            msg = "E-mail inválido"
        else:
            msg = msg.removeprefix("Value error, ")
    elif error_type in MESSAGES:
        try:
            msg = MESSAGES[error_type].format(**ctx)
        except (KeyError, IndexError):
            msg = MESSAGES[error_type]

    return {"type": error_type, "loc": list(error.get("loc", [])), "msg": msg}


async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content=jsonable_encoder({"detail": [translate_error(e) for e in exc.errors()]}),
    )
