"""FastAPI backend – REST + SSE endpoints."""
from __future__ import annotations
import asyncio, uuid
from celery.result import AsyncResult
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from tasks.celery_app import celery_app, get_logs, run_research_task
from rag.pipeline import ingest_document

app = FastAPI(title="AI Market Research Agent", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class ResearchReq(BaseModel):
    topic: str
    email: str
    session_id: str | None = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/research")
def submit(req: ResearchReq):
    sid = req.session_id or str(uuid.uuid4())
    task = run_research_task.delay(req.topic, sid, req.email)
    return {"task_id": task.id, "session_id": sid}


@app.get("/tasks/{task_id}")
def task_status(task_id: str):
    r: AsyncResult = celery_app.AsyncResult(task_id)
    if r.state == "SUCCESS":
        return {"state": "SUCCESS", "result": r.result}
    if r.state == "FAILURE":
        return {"state": "FAILURE", "error": str(r.info)}
    meta = r.info or {} if r.state == "PROGRESS" else {}
    return {"state": r.state, "log": meta.get("log", "")}


@app.get("/tasks/{task_id}/logs")
async def stream_logs(task_id: str):
    async def gen():
        sent = 0
        for _ in range(300):  # 5-min max
            logs = get_logs(task_id)
            for entry in logs[sent:]:
                yield {"data": entry["msg"], "event": "log"}
                sent += 1
            ar = celery_app.AsyncResult(task_id)
            if ar.state in ("SUCCESS", "FAILURE", "REVOKED"):
                yield {"data": "__done__", "event": "done"}
                return
            await asyncio.sleep(1)
        yield {"data": "__timeout__", "event": "done"}
    return EventSourceResponse(gen())


@app.post("/documents")
async def upload_doc(file: UploadFile = File(...), session_id: str = Form(...)):
    content = await file.read()
    if not content:
        raise HTTPException(400, "Empty file")
    n = ingest_document(content, file.filename or "upload", session_id)
    return {"chunks": n, "filename": file.filename, "session_id": session_id}
