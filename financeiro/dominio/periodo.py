import re
from datetime import date

FORMATO_PERIODO = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def periodo_de(data: date) -> str:
    return f"{data.year:04d}-{data.month:02d}"


def validar_periodo(periodo: str) -> str:
    if not FORMATO_PERIODO.match(periodo):
        raise ValueError(f"Periodo deve estar no formato AAAA-MM, recebido: {periodo!r}")
    return periodo
