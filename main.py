from fastapi import FastAPI
from fastapi.responses import JSONResponse

from src.infrastructure.database import init_db
from src.api.routes import users, spaces, reservations

app = FastAPI(
    title="Système de Réservation d'Espaces de Co-working",
    description=(
        "API REST de réservation d'espaces co-working avec tarification dynamique, "
        "politique d'annulation et gestion des crédits mensuels. "
        "Réalisé dans le cadre du cours Architectures Applicatives — EPSI M1 EISI."
    ),
    version="1.0.0",
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


app.include_router(users.router)
app.include_router(spaces.router)
app.include_router(reservations.router)


@app.get("/", tags=["Santé"])
def root():
    return {"status": "ok", "message": "Bienvenue sur l'API Co-working Réservation"}


@app.get("/health", tags=["Santé"])
def health():
    return {"status": "healthy"}
