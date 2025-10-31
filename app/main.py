from fastapi import FastAPI, UploadFile, File, Depends, HTTPException, Request, BackgroundTasks
from fastapi.responses import StreamingResponse, JSONResponse
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy import create_engine
from datetime import datetime
from typing import List, Dict, Any
import asyncio, os, io, json, time
from PyPDF2 import PdfReader

from models import Base, ContractDoc, ExtractFieldsResponse, AskResponse, AuditFinding, DocIdRequest, AskRequest
from llm import extract_fields_with_llm, audit_risks_with_llm, answer_question_with_llm
from vector_store import ingest_contract, search_chunks

DATABASE_URL = "sqlite:///./contract_data.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
Base.metadata.create_all(bind=engine)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)

app = FastAPI(title="Contract Intelligence API", version="1.0.0")

METRICS = {"requests_total": 0, "ingest_total": 0, "extract_total": 0, "ask_total": 0, "audit_total": 0, "errors_total": 0}

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def _extract_text(file_bytes: bytes, limit_pages: int = 30) -> str:
    reader = PdfReader(io.BytesIO(file_bytes))
    text = []
    for i, page in enumerate(reader.pages[:limit_pages]):
        t = page.extract_text()
        if t:
            text.append(t)
    return "\n".join(text)

# --- 1. Ingest ---
@app.post("/ingest")
async def ingest(files: List[UploadFile] = File(...), db: Session = Depends(get_db)):
    METRICS["requests_total"] += 1
    METRICS["ingest_total"] += 1

    document_ids = []
    for f in files:
        ext = os.path.splitext(f.filename)[1].lower()
        data = await f.read()
        if ext == ".pdf":
            text = await asyncio.to_thread(_extract_text, data)
        elif ext == ".txt":
            text = data.decode("utf-8", errors="ignore")
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported file: {f.filename}")

        doc_id = f"doc_{int(time.time() * 1000)}"
        doc = ContractDoc(
            document_id=doc_id,
            filename=f.filename,
            text=text,
            created_at=datetime.utcnow()
        )
        db.add(doc)
        db.commit()
        document_ids.append(doc.document_id)
        # RAG: index chunks and embeddings
        ingest_contract(doc_id, text)
    return {"document_ids": document_ids}

# --- 2. Extract ---
@app.post("/extract", response_model=ExtractFieldsResponse)
async def extract(req: DocIdRequest, db: Session = Depends(get_db)):
    METRICS["requests_total"] += 1
    METRICS["extract_total"] += 1
    doc = db.query(ContractDoc).filter_by(document_id=req.document_id).first()
    if not doc:
        METRICS["errors_total"] += 1
        raise HTTPException(status_code=404, detail="document_id not found")
    try:
        fields = extract_fields_with_llm(doc.text)
        doc.fields = fields
        doc.last_prompt_type = "extract"
        db.commit()
        return ExtractFieldsResponse(**fields)
    except Exception as e:
        METRICS["errors_total"] += 1
        raise HTTPException(status_code=500, detail=str(e))

# --- 3. Ask (RAG) ---
@app.post("/ask", response_model=AskResponse)
async def ask(req: AskRequest, db: Session = Depends(get_db)):
    METRICS["requests_total"] += 1
    METRICS["ask_total"] += 1
    doc = db.query(ContractDoc).filter_by(document_id=req.document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="document_id not found")

    # --- RAG: retrieve top semantic chunks ---
    top_chunks = search_chunks(req.document_id, req.question, top_k=3)
    context = "\n\n".join([chunk["text"] for chunk in top_chunks])
    answer, _ = answer_question_with_llm(context, req.question)
    citations = [
    {
        "document_id": req.document_id,
        "chunk_id": chunk["chunk_id"],
        "char_range": [chunk["start_char"], chunk["end_char"]],
        "page": 1  # or derive from chunk index if you want
    } for chunk in top_chunks
]

    return AskResponse(answer=answer, citations=citations)

# --- 4. Audit ---
@app.post("/audit")
async def audit(req: DocIdRequest, db: Session = Depends(get_db)):
    METRICS["requests_total"] += 1
    METRICS["audit_total"] += 1
    doc = db.query(ContractDoc).filter_by(document_id=req.document_id).first()
    if not doc:
        METRICS["errors_total"] += 1
        raise HTTPException(status_code=404, detail="document_id not found")
    findings = audit_risks_with_llm(doc.text)
    return {"findings": [AuditFinding(**f) for f in findings]}

# --- 5. Ask Stream (SSE) ---
@app.get("/ask/stream")
async def ask_stream(request: Request, document_id: str, question: str, db: Session = Depends(get_db)):
    doc = db.query(ContractDoc).filter_by(document_id=document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="document_id not found")

    # RAG streaming
    top_chunks = search_chunks(document_id, question, top_k=3)
    context = "\n\n".join([chunk["text"] for chunk in top_chunks])
    answer, _ = answer_question_with_llm(context, question)

    async def token_stream():
        for token in answer.split():
            yield f"data: {token}\n\n"
            await asyncio.sleep(0.05)
        yield "data: [DONE]\n\n"

    return StreamingResponse(token_stream(), media_type="text/event-stream")

# --- 6. Webhook (Receiver) ---
@app.post("/webhook/events")
async def webhook_events(payload: Dict[str, Any]):
    print(f"📩 Webhook event received: {payload}")
    return {"status": "ok"}

# --- 7. Admin ---
@app.get("/healthz")
def healthz():
    return {"status": "ok", "uptime": datetime.utcnow().isoformat()}

@app.get("/metrics")
def metrics():
    return JSONResponse(METRICS)

@app.on_event("startup")
async def startup_log():
    print("✅ FastAPI Contract Intelligence API Ready!")
    for route in app.routes:
        if hasattr(route, "path"):
            print(f" - {route.path}")
