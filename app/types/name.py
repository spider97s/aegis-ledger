from typing import Annotated
from pydantic import Field
from app.config.regex import NAME_RE


Name = Annotated[str,Field(min_length=5,max_length=100,pattern=NAME_RE)]