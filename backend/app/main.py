from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.deps import reset_context
from app.routers import accounts, analysis, data, health, simulation

DESCRIPTION = """
API de détection de blanchiment d'argent par analyse de graphe
(comptes = sommets, transactions = arêtes).

Guide d'utilisation pour le frontend : voir `docs/API.md`.
"""


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    reset_context()


app = FastAPI(title="AML Graph Backend", version="1.0.0", description=DESCRIPTION, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_list,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (health.router, data.router, accounts.router, analysis.router, simulation.router):
    app.include_router(r, prefix="/api")
