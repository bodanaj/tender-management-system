from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(
    title="StateTender API",
    version="0.1.0",
    description="API foundation for the StateTender procurement workspace.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["*"],
)


class TenderPreview(BaseModel):
    id: str
    title: str
    department: str
    state: str
    category: str
    value: str
    deadline: str
    status: str
    portal: str


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "statetender-api", "version": "0.1.0"}


@app.get("/api/tenders", response_model=list[TenderPreview])
async def list_tenders():
    # Deliberately empty until verified official tender-source adapters are connected.
    return []