"""
Hybrid LLM and Algorithmic Reasoning Engine.
Supports Google Gemini via google-genai SDK when GEMINI_API_KEY is configured,
with a deterministic, domain-specialized expert reasoning engine fallback
to ensure 100% offline reliability and deterministic evaluation.
"""

import os
import json
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger("energy_agents.llm")

# Try importing google-genai
try:
    from google import genai
    from google.genai import types
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False


class LLMEngine:
    """
    Unified LLM wrapper providing dual-mode reasoning:
    1. Gemini 2.5 Flash / Pro via official google-genai client (when GEMINI_API_KEY is set)
    2. High-precision Algorithmic Energy Expert Engine (deterministic fallback)
    """

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.client = None
        self.mode = "algorithmic_expert"

        if self.api_key and GENAI_AVAILABLE:
            try:
                self.client = genai.Client(api_key=self.api_key)
                self.mode = "gemini_api"
                logger.info("LLMEngine initialized with Google Gemini API (model: gemini-2.5-flash).")
            except Exception as e:
                logger.warning(f"Failed to initialize Gemini client: {e}. Falling back to algorithmic expert.")
                self.client = None
                self.mode = "algorithmic_expert"
        else:
            logger.info("LLMEngine operating in Algorithmic Energy Expert mode.")

    def generate_agent_thought(
        self,
        agent_role: str,
        task_context: str,
        data_payload: Dict[str, Any]
    ) -> str:
        """
        Generates contextual inner monologue and analytical reasoning for an agent.
        """
        if self.mode == "gemini_api" and self.client:
            prompt = (
                f"You are the {agent_role} in an autonomous multi-agent household energy system.\n"
                f"Context: {task_context}\n"
                f"Data: {json.dumps(data_payload, default=str)}\n"
                f"Write a sharp, technical, 2-3 sentence chain-of-thought analysis explaining your deduction, "
                f"quantifying observations, and outlining your next action step."
            )
            try:
                response = self.client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=prompt,
                )
                if response.text:
                    return response.text.strip()
            except Exception as e:
                logger.warning(f"Gemini API call failed ({e}), falling back to algorithmic synthesis.")

        # Algorithmic Expert Monologue Synthesis based on role
        if "Profiling" in agent_role:
            total_kwh = data_payload.get("total_monthly_kwh", 0)
            vampire_pct = data_payload.get("vampire_pct", 0)
            return (
                f"Ingested and normalized {data_payload.get('appliance_count', 0)} appliances for {data_payload.get('name', 'household')}. "
                f"Computed preliminary monthly consumption baseline at {total_kwh:.1f} kWh. "
                f"Identified baseline phantom draw of {vampire_pct:.1f}% of aggregate load. Proceeding to hourly curve modeling."
            )
        elif "Forecasting" in agent_role:
            anomalies = data_payload.get("anomalies_count", 0)
            excess = data_payload.get("excess_kwh", 0)
            return (
                f"Synthesized 24-hour load curve against MSEDCL LT-I domestic telescopic slab tariffs. "
                f"Algorithmic detector flagged {anomalies} operational anomalies with {excess:.1f} kWh/month of identified energy leakage. "
                f"Flagged high peak-hour coincidence requiring demand shifting."
            )
        elif "Strategy" in agent_role:
            round_num = data_payload.get("round", 1)
            if round_num > 1:
                return (
                    f"Critique deliberation received. Addressing critic constraints: adjusting upfront capital investments "
                    f"to respect user budget envelope of ₹{data_payload.get('budget', 0):,.0f} and tenancy guardrails. "
                    f"Recalibrating action prioritization with focus on zero-cost behavioral and high-ROI operational interventions."
                )
            return (
                f"Analyzed anomaly vector and tariff cost drivers. Formulating 3-tiered mitigation plan spanning "
                f"zero-cost behavioral shifting, low-cost maintenance retrofits, and long-term solar PV ROI appraisal."
            )
        elif "Critic" in agent_role:
            verdict = data_payload.get("verdict", "APPROVED")
            score = data_payload.get("score", 90)
            return (
                f"Auditing proposed action plan against user constraints (Budget: ₹{data_payload.get('budget', 0):,.0f}, "
                f"Tenant: {data_payload.get('is_tenant', False)}, Comfort Min: {data_payload.get('min_temp', 24)}°C). "
                f"Evaluation outcome: {verdict} with compliance fidelity score of {score:.1f}/100."
            )

        return f"Executing {agent_role} reasoning pass over {task_context}."


# Singleton instance
default_llm_engine = LLMEngine()
