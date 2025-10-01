from fastapi import FastAPI
from app.routers import system

app = FastAPI()

app.include_router(system.router)

@app.get("/")
def read_root():
    return {"message": "Welcome to the System Information API"}