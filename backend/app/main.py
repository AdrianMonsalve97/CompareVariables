from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.compare import router as compare_router

app = FastAPI(
    title="Lambda Env Compare",
    version="1.0.0",
)

# Ajusta orígenes según tu Vite/React (normalmente 5173)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(compare_router, prefix="/compare", tags=["compare"])
