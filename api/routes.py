"""
FastAPI route definitions for the Household Energy Multi-Agent System.
Provides synchronous execution, Server-Sent Events (SSE) streaming,
preset retrieval, and system health checks.
"""

import json
import logging
from typing import List
from fastapi import APIRouter, HTTPException, Request
from starlette.responses import StreamingResponse

from core.models import HouseholdInput, FullWorkflowResult
from core.data.presets import get_preset_households
from core.orchestrator import EnergyMultiAgentOrchestrator
from core.llm_engine import default_llm_engine

router = APIRouter(prefix="/api")
logger = logging.getLogger("energy_api.routes")
orchestrator = EnergyMultiAgentOrchestrator()


@router.get("/health")
def get_health():
    """Health check endpoint indicating LLM engine status and active version."""
    return {
        "status": "online",
        "service": "Household Energy Multi-Agent Predictor & Recommender",
        "version": "1.0.0",
        "context": "Bharati Vidyapeeth (DU) COE Pune - B.Tech CSBS (AY 2026-27)",
        "llm_engine_mode": default_llm_engine.mode,
        "supported_tariffs": ["MSEDCL LT-I (Domestic) Pune Circle"]
    }


@router.get("/presets", response_model=List[HouseholdInput])
def get_presets():
    """Returns curated realistic household scenarios for quick demonstration."""
    return get_preset_households()


@router.post("/workflow/run", response_model=FullWorkflowResult)
def run_workflow_sync(household_input: HouseholdInput):
    """
    Synchronously runs the complete 4-agent collaborative workflow
    and returns full analytical output, deliberation history, and certificate.
    """
    try:
        result = orchestrator.run_sync(household_input)
        return result
    except Exception as e:
        logger.error(f"Error executing workflow: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/workflow/stream")
async def stream_workflow_post(household_input: HouseholdInput):
    """
    Asynchronously streams the step-by-step multi-agent execution,
    inner thoughts, state transitions, and critique loop via Server-Sent Events (SSE).
    """
    async def event_generator():
        try:
            async for event_payload in orchestrator.stream_workflow(household_input):
                event_name = event_payload.get("event", "message")
                data_json = json.dumps(event_payload.get("data", {}))
                yield f"event: {event_name}\ndata: {data_json}\n\n"
        except Exception as e:
            logger.error(f"Error in SSE stream: {e}", exc_info=True)
            err_data = json.dumps({"error": str(e)})
            yield f"event: error\ndata: {err_data}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.get("/workflow/stream")
async def stream_workflow_get(preset_id: str = "HH-PUNE-3BHK-TECH"):
    """
    Convenience GET endpoint to initiate SSE stream for a selected preset ID.
    Useful for quick browser debugging and curl inspection.
    """
    presets = get_preset_households()
    match = next((p for p in presets if p.household_id == preset_id), presets[0])
    return await stream_workflow_post(match)
