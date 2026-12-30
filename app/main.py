
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv

from .database import Base, engine
from . import models, quality_models, document_models
from .routes import router as pv_router
from .quality_routes import router as quality_router
from .document_routes import router as document_router

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(
    title="PharmaFlow - Pharmaceutical POC",
    description=(
        "Demonstration application for Pharmacovigilance, "
        "Deviation/CAPA Quality Management, and Document Intelligence. "
        "Use fictional data only."
    ),
    version="3.0.0",
)


@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)


app.include_router(pv_router)
app.include_router(quality_router)
app.include_router(document_router)

app.mount(
    "/static",
    StaticFiles(directory=BASE_DIR / "static"),
    name="static",
)


@app.get("/", include_in_schema=False)
def frontend():
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.get("/health", tags=["Health"])
def health():
    return {
        "status": "ok",
        "application": "PharmaFlow",
        "modules": [
            "Pharmacovigilance",
            "Deviation and CAPA Quality Management",
            "Document Intelligence",
        ],
    }
