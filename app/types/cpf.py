import re
from typing import Annotated

from pydantic import AfterValidator


def is_valid_cpf(cpf: str) -> bool:
    cpf = re.sub(r"\D", "", cpf)

    if len(cpf) != 11:
        return False

    if cpf == cpf[0] * 11:
        return False

    total = sum(int(cpf[i]) * (10 - i) for i in range(9))
    digit = (total * 10) % 11
    digit = 0 if digit == 10 else digit

    if digit != int(cpf[9]):
        return False

    total = sum(int(cpf[i]) * (11 - i) for i in range(10))
    digit = (total * 10) % 11
    digit = 0 if digit == 10 else digit

    return digit == int(cpf[10])


def validate_cpf(cpf: str) -> str:
    if not is_valid_cpf(cpf):
        raise ValueError("CPF inválido")

    return cpf


CPF = Annotated[str, AfterValidator(validate_cpf)]
