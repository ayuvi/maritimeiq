"""MaritimeIQ REST API."""

import asyncio
import logging

from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.agents.maritime_agent import ask_maritimeiq

from app.services.serving import (
    get_data_status,
    get_gold_schema,
)

from app.services.glossary import get_business_glossary
from app.services.alerts import get_operational_alerts
from app.pipeline.runner import run_pipeline


logger = logging.getLogger(__name__)


app = FastAPI(
    title="MaritimeIQ API",
    description=(
        "AI-powered Maritime Operations "
        "Intelligence Platform"
    ),
    version="1.0.0",
)


class AgentRequest(BaseModel):

    question: str = Field(
        min_length=1,
        max_length=2000
    )


class PipelineRequest(BaseModel):

    scenario: Literal[
        "normal", "telat", "rusak"
    ] = "normal"


@app.get("/")
def root():

    return {
        "service": "MaritimeIQ API",
        "version": "1.0.0",
        "status": "running",
        "description": (
            "Maritime Operations Intelligence"
        ),
    }


@app.get("/health")
def health():

    try:

        status = get_data_status()

        return {
            "status": "healthy",
            "serving_available": True,
            "data_per": status["data_per"],
            "latest_pipeline_status": (
                status["latest_pipeline_status"]
            ),
        }

    except Exception:

        raise HTTPException(
            status_code=503,
            detail="Serving database unavailable"
        )


@app.get("/status")
def data_status():

    try:
        return get_data_status()

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Data status unavailable"
        )


@app.get("/schema")
def schema():

    try:
        return get_gold_schema()

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Analytical schema unavailable"
        )


@app.get("/glossary")
def glossary():

    return get_business_glossary()


@app.post("/agent")
async def agent(request: AgentRequest):

    if not request.question.strip():
        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty"
        )

    try:

        return await asyncio.wait_for(
            ask_maritimeiq(request.question),
            timeout=120
        )

    except TimeoutError:

        raise HTTPException(
            status_code=504,
            detail="AI Agent request timed out"
        )

    except Exception as error:

        logger.error(
            "Agent request failed: %s",
            type(error).__name__
        )

        raise HTTPException(
            status_code=502,
            detail="AI Agent execution failed"
        )


@app.post("/pipeline/run")
def pipeline(request: PipelineRequest):

    try:

        return run_pipeline(request.scenario)

    except BlockingIOError:

        raise HTTPException(
            status_code=409,
            detail="Another pipeline is running"
        )

    except Exception as error:

        logger.error(
            "Pipeline request failed: %s",
            type(error).__name__
        )

        raise HTTPException(
            status_code=500,
            detail="Pipeline execution failed"
        )


@app.get("/alerts/operasional")
def operational_alerts():

    try:
        return get_operational_alerts()

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Operational alerts unavailable"
        )


@app.get("/dashboard")
def dashboard_data():

    from app.services.dashboard import get_dashboard_data

    try:
        return get_dashboard_data()

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Dashboard data unavailable"
        )
