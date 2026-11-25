from fastapi import FastAPI

from app.api.analyses import router as analyses_router
from app.api.cover_letters import router as cover_letters_router
from app.api.cvs import router as cvs_router
from app.api.jobs import router as jobs_router
from app.api.skills import router as skills_router
from app.api.users import router as users_router

app = FastAPI()

app.include_router(users_router)
app.include_router(jobs_router)
app.include_router(cvs_router)
app.include_router(skills_router)
app.include_router(analyses_router)
app.include_router(cover_letters_router)

@app.get("/test")
def test():
    return {"Inżynierka" : "Aplikacja do rekrutacji"}