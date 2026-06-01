from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from pathlib import Path
from app.api.routes import router

# Load .env from backend folder explicitly
load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env")

app = FastAPI(title="BRAHMO Citation Safety Engine")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")

@app.get("/")
def root():
    return {"status": "BRAHMO Citation Safety Engine running"}