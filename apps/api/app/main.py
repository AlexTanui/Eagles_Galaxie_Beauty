from fastapi import FastAPI
from app.api.routes.sessions import router as sessions_router
from app.api.routes.analyse import router as analyse_router
from app.api.routes.results import router as results_router

app = FastAPI(title="Eagle Galaxies API", version="0.1.0")

@app.get("/health")
def health():
    return {"status": "ok"}

app.include_router(sessions_router)
app.include_router(analyse_router)
app.include_router(results_router)
