"""Thin FastAPI layer over the same pipeline used by main.py's CLI.

Two ways to run the pipeline:
- POST /run — blocking, returns the full PipelineRun when done. Simple,
  but the frontend would just show a spinner for 2-5 minutes.
- POST /run/start + GET /run/stream/{job_id} — the live-progress pattern
  the UI actually uses. Browsers' native EventSource only supports GET (no
  request body), so starting a job and streaming its events are two
  separate calls: start kicks off the pipeline in a background thread and
  returns a job_id immediately, stream reads events off an in-memory queue
  that pipeline.py's `on_event` callback feeds as the run progresses.
  In-memory is fine for a single-process demo server; there's no need for
  a job queue/broker at this scale.
"""
import json
import queue
import threading
import uuid

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from agents import direction_proposer, pipeline
from core.llm_client import verify_ready
from core.schemas import DirectionProposalWithSpecialists, PipelineRun, ResearchDirection

app = FastAPI(title="AscendantAgents API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup_check() -> None:
    # Fail loudly at boot rather than on the first (expensive) request.
    verify_ready()


class TopicRequest(BaseModel):
    topic: str


class RunRequest(BaseModel):
    topic: str
    direction: ResearchDirection
    mode: str  # "paper" | "study"


@app.post("/directions", response_model=DirectionProposalWithSpecialists)
def propose_directions(req: TopicRequest) -> DirectionProposalWithSpecialists:
    proposal, specialists = direction_proposer.propose_directions(req.topic)
    return DirectionProposalWithSpecialists(directions=proposal.directions, specialists=specialists)


@app.post("/run", response_model=PipelineRun)
def run(req: RunRequest) -> PipelineRun:
    if req.mode == "paper":
        return pipeline.run_paper_mode(req.topic, req.direction)
    return pipeline.run_study_mode(req.topic, req.direction)


# ---------------------------------------------------------------------------
# Streaming (live progress) variant
# ---------------------------------------------------------------------------

_jobs: dict[str, "queue.Queue"] = {}


def _run_job(job_id: str, topic: str, direction: ResearchDirection, mode: str) -> None:
    q = _jobs[job_id]

    def on_event(event: dict) -> None:
        q.put({"type": "progress", **event})

    try:
        run = (
            pipeline.run_paper_mode(topic, direction, on_event)
            if mode == "paper"
            else pipeline.run_study_mode(topic, direction, on_event)
        )
        q.put({"type": "done", "data": run.model_dump(mode="json")})
    except Exception as e:
        q.put({"type": "error", "message": str(e)})
    finally:
        q.put(None)  # sentinel — closes the stream


@app.post("/run/start")
def start_run(req: RunRequest) -> dict:
    job_id = str(uuid.uuid4())
    _jobs[job_id] = queue.Queue()
    threading.Thread(target=_run_job, args=(job_id, req.topic, req.direction, req.mode), daemon=True).start()
    return {"job_id": job_id}


@app.get("/run/stream/{job_id}")
def stream_run(job_id: str) -> StreamingResponse:
    q = _jobs.get(job_id)
    if q is None:
        raise HTTPException(status_code=404, detail="job not found")

    def event_gen():
        try:
            while True:
                event = q.get()
                if event is None:
                    break
                yield f"data: {json.dumps(event)}\n\n"
        finally:
            _jobs.pop(job_id, None)

    return StreamingResponse(event_gen(), media_type="text/event-stream")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
