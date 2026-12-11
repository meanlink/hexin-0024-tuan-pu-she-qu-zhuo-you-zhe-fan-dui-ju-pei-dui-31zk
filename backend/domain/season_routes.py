from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import registration, seasons
from domain.contracts import Code, Nickname, Registration, SeasonRequest
from domain.round_reads import leaderboard

router = APIRouter(tags=["Season registry"])


@router.get("/seasons")
def list_seasons(_user=Depends(allow())):
    with transaction() as conn:
        return {"seasons": seasons.overview(conn)}


@router.post("/seasons", status_code=201)
def create(body: SeasonRequest, _user=Depends(allow("admin"))):
    with transaction() as conn:
        return seasons.open_season(conn, body)


@router.post("/seasons/{code}/close")
def close(code: Code, _user=Depends(allow("admin"))):
    with transaction() as conn:
        return seasons.close_season(conn, code)


@router.get("/seasons/{code}/entrants")
def entrants(code: Code, _user=Depends(allow())):
    with transaction() as conn:
        return {"season": code, "entrants": registration.list_entrants(conn, code)}


@router.post("/seasons/{code}/entrants", status_code=201)
def enter(code: Code, body: Registration, _user=Depends(allow("admin", "operator"))):
    with transaction() as conn:
        return registration.register(conn, code, body)


@router.post("/seasons/{code}/entrants/{nickname}/withdraw")
def withdraw(code: Code, nickname: Nickname, _user=Depends(allow("admin", "operator"))):
    with transaction() as conn:
        return registration.withdraw(conn, code, nickname)


@router.get("/seasons/{code}/leaderboard")
def strengths(code: Code, _user=Depends(allow())):
    with transaction() as conn:
        return leaderboard(conn, code)
