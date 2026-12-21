from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.analyse import router as analyse_router
from app.api.routes.assistant import router as assistant_router
from app.api.routes.results import router as results_router
from app.api.routes.sessions import router as sessions_router
from app.core.config import CORS_ORIGINS

app = FastAPI(title="Eagle Galaxies API", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


app.include_router(sessions_router)
app.include_router(analyse_router)
app.include_router(results_router)
app.include_router(assistant_router)
