"""Thin FastAPI layer over the same pipeline used by main.py's CLI.

No frontend consumes this yet — this exists so a future UI just calls these
endpoints instead of requiring backend rework once Node/React is added.
"""
from fastapi import FastAPI
from pydantic import BaseModel

from agents import direction_proposer, pipeline
from core.llm_client import verify_ready
from core.schemas import DirectionProposal, PipelineRun, ResearchDirection

app = FastAPI(title="AscendantAgents API")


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


@app.post("/directions", response_model=DirectionProposal)
def propose_directions(req: TopicRequest) -> DirectionProposal:
    return direction_proposer.propose_directions(req.topic)


@app.post("/run", response_model=PipelineRun)
def run(req: RunRequest) -> PipelineRun:
    if req.mode == "paper":
        return pipeline.run_paper_mode(req.topic, req.direction)
    return pipeline.run_study_mode(req.topic, req.direction)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
