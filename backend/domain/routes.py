from fastapi import APIRouter

from domain.round_routes import router as rounds
from domain.season_routes import router as seasons

router = APIRouter()
router.include_router(seasons)
router.include_router(rounds)
