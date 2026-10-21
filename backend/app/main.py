from fastapi import FastAPI

from app.api.jobs import router as jobs_router
from app import models

app = FastAPI()

app.include_router(jobs_router)

@app.get("/test")
def test():
    return {"Inżynierka" : "Aplikacja do rekrutacji"}