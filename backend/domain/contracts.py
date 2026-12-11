from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints

Code = Annotated[str, StringConstraints(pattern=r"^[A-Z0-9-]{3,18}$")]
Nickname = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=35)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]
Game = Literal["tiles", "deduction", "abstract"]


class Registration(BaseModel):
    nickname: Nickname
    preferred_game: Game


class SeasonRequest(BaseModel):
    code: Code
    title: Title
    board_limit: Literal[2, 3, 4, 5, 6]


class ResultRequest(BaseModel):
    winner: Nickname
