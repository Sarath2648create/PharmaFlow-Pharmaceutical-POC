from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from .database import Base, engine
from . import models
from .routes import router

load_dotenv()
BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(
    title="PharmaFlow – Pharmacovigilance POC",
    description="Demonstration-only adverse event case management API. Use fictional data.",
    version="1.0.0",
)

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)

app.include_router(router)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

@app.get("/", include_in_schema=False)
def frontend():
    return FileResponse(BASE_DIR / "static" / "index.html")

@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok", "application": "PharmaFlow"}
