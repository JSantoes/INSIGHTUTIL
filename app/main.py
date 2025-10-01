from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import system

app = FastAPI(
    title="InsightUtil API",
    description="API para monitoramento de sistema em tempo real",
    version="1.0.0"
)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(system.router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)