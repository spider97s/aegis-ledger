import re
from typing import Annotated

from pydantic import AfterValidator, Field


def validate_password(password: str) -> str:
    if not re.search(r"[a-z]", password):
        raise ValueError("A senha deve conter uma letra minúscula")

    if not re.search(r"[A-Z]", password):
        raise ValueError("A senha deve conter uma letra maiúscula")

    if not re.search(r"\d", password):
        raise ValueError("A senha deve conter um número")

    if not re.search(r"[!@#$%^&*(),.?\":{}|<>_\-+=/\\[\];'`~]", password):
        raise ValueError("A senha deve conter um caractere especial")

    return password


Password = Annotated[
    str, Field(min_length=5, max_length=10), AfterValidator(validate_password)
]
PasswordOnDb = Annotated[str, AfterValidator(validate_password)]
