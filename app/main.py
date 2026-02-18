from fastapi import FastAPI
from app.database import engine, Base

from app.routes.run_routes import router as run_router

app = FastAPI()

Base.metadata.create_all(bind=engine)

app.include_router(run_router)

@app.get("/")
def health():
    return {"status": "ok"}