from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import receipts, round_reads, rounds
from domain.contracts import Code, ResultRequest

router = APIRouter(prefix="/seasons/{code}/rounds", tags=["Round boards"])


@router.post("", status_code=202)
def schedule_round(code: Code, _user=Depends(allow("admin", "operator"))):
    with transaction() as conn:
        return rounds.schedule(conn, code)


@router.get("/{number}")
def read_round(code: Code, number: int, _user=Depends(allow())):
    with transaction() as conn:
        return round_reads.detail(conn, code, number)


@router.post("/{number}/lock")
def lock_round(code: Code, number: int, _user=Depends(allow("admin", "operator"))):
    with transaction() as conn:
        return rounds.lock_tables(conn, code, number)


@router.delete("/{number}/rejection")
def discard_round(code: Code, number: int, _user=Depends(allow("admin", "operator"))):
    with transaction() as conn:
        return rounds.discard(conn, code, number)


@router.post("/{number}/boards/{board}/winner", status_code=201)
def add_receipt(code: Code, number: int, board: int, body: ResultRequest, user=Depends(allow("admin", "operator"))):
    with transaction() as conn:
        return receipts.record(conn, code, number, board, body.winner, user["id"])


@router.post("/{number}/finish")
def finish_round(code: Code, number: int, _user=Depends(allow("admin", "operator"))):
    with transaction() as conn:
        return rounds.finish(conn, code, number)
