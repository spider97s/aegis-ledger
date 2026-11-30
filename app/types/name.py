from typing import Annotated

from pydantic import Field

from app.config.regex import ACCOUNT_NAME_RE, NAME_RE

Name = Annotated[str, Field(min_length=5, max_length=100, pattern=NAME_RE)]

AccountName = Annotated[
    str, Field(min_length=5, max_length=20, pattern=ACCOUNT_NAME_RE)
]
