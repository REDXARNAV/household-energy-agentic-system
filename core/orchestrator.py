"""
Multi-Agent Orchestrator and Deliberation State Machine.
Coordinates the execution flow, state transitions, thought streaming,
and iterative reflection loop across all four specialized energy agents.
"""

import json
import asyncio
from typing import AsyncGenerator, Dict, Any, List, Optional
from core.models import (
    HouseholdInput,
    FullWorkflowResult,
    DeliberationRound,
    AgentLog
)
from core.agents.profiling_agent import ProfilingAgent
from core.agents.forecasting_agent import ForecastingAgent
from core.agents.strategy_agent import StrategyAgent
from core.agents.critic_agent import CriticAgent
from core.llm_engine import LLMEngine, default_llm_engine


class EnergyMultiAgentOrchestrator:
    """
    Stateful orchestrator for the Household Energy Multi-Agent System.
    Executes collaborative agent loops and streams intermediate thoughts and artifacts.
    """

    def __init__(self, llm_engine: Optional[LLMEngine] = None):
        self.llm = llm_engine or default_llm_engine
        self.profiling_agent = ProfilingAgent(self.llm)
        self.forecasting_agent = ForecastingAgent(self.llm)
        self.strategy_agent = StrategyAgent(self.llm)
        self.critic_agent = CriticAgent(self.llm)

    def run_sync(self, household_input: HouseholdInput) -> FullWorkflowResult:
        """
        Executes complete multi-agent workflow synchronously.
        """
        all_logs: List[AgentLog] = []
        deliberation_history: List[DeliberationRound] = []

        # Phase 1: Data Intake & Profiling Agent
        profile, prof_logs = self.profiling_agent.execute(household_input)
        all_logs.extend(prof_logs)

        # Phase 2: Forecasting & Anomaly Detection Agent
        forecast, fore_logs = self.forecasting_agent.execute(profile, household_input)
        all_logs.extend(fore_logs)

        # Phase 3: Strategy & Optimization Agent (Round 1 Initial Proposal)
        initial_actions, solar_feasibility, strat_logs_r1 = self.strategy_agent.execute(
            profile=profile,
            forecast=forecast,
            household_input=household_input,
            round_number=1
        )
        all_logs.extend(strat_logs_r1)

        # Phase 4: User Simulation & Verification Agent (Round 1 Audit)
        feedback_r1, cert_r1, crit_logs_r1 = self.critic_agent.audit_and_verify(
            actions=initial_actions,
            household_input=household_input,
            round_number=1
        )
        all_logs.extend(crit_logs_r1)

        deliberation_history.append(
            DeliberationRound(
                round_number=1,
                strategy_summary=f"Formulated {len(initial_actions)} multi-tiered interventions totaling ₹{sum(a.upfront_cost_inr for a in initial_actions):,.0f} CapEx.",
                actions_count=len(initial_actions),
                critic_verdict=feedback_r1.overall_verdict,
                critic_score=feedback_r1.compliance_score,
                critique_feedback=feedback_r1,
                strategy_response=None
            )
        )

        final_actions = initial_actions
        final_certificate = cert_r1

        # Phase 5: Iterative Deliberation Loop (If Critic demanded revision)
        if feedback_r1.overall_verdict == "REVISE_REQUIRED":
            revised_actions, _, strat_logs_r2 = self.strategy_agent.execute(
                profile=profile,
                forecast=forecast,
                household_input=household_input,
                critic_feedback=feedback_r1,
                round_number=2
            )
            all_logs.extend(strat_logs_r2)

            feedback_r2, cert_r2, crit_logs_r2 = self.critic_agent.audit_and_verify(
                actions=revised_actions,
                household_input=household_input,
                round_number=2
            )
            all_logs.extend(crit_logs_r2)

            deliberation_history.append(
                DeliberationRound(
                    round_number=2,
                    strategy_summary=f"Refined plan to {len(revised_actions)} verified interventions respecting ₹{household_input.constraints.capital_budget_inr:,.0f} budget.",
                    actions_count=len(revised_actions),
                    critic_verdict=feedback_r2.overall_verdict,
                    critic_score=feedback_r2.compliance_score,
                    critique_feedback=feedback_r2,
                    strategy_response="Approved: Capital expenditure brought strictly within budget envelope and tenant constraints."
                )
            )

            final_actions = revised_actions
            final_certificate = cert_r2

        return FullWorkflowResult(
            profile=profile,
            forecast=forecast,
            initial_action_plan=initial_actions,
            deliberation_history=deliberation_history,
            final_action_plan=final_actions,
            solar_feasibility=solar_feasibility,
            verification=final_certificate,
            agent_logs=all_logs
        )

    async def stream_workflow(
        self,
        household_input: HouseholdInput
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Asynchronous generator for Server-Sent Events (SSE).
        Streams agent transitions, inner monologue thoughts, and intermediate payloads.
        """
        all_logs: List[AgentLog] = []
        deliberation_history: List[DeliberationRound] = []

        yield {
            "event": "state_change",
            "data": {"current_agent": "ProfilingAgent", "step": 1, "total_steps": 4, "status": "active"}
        }
        await asyncio.sleep(0.3)

        # 1. Profiling Agent
        profile, prof_logs = self.profiling_agent.execute(household_input)
        all_logs.extend(prof_logs)
        for log in prof_logs:
            yield {"event": "agent_thought", "data": log.model_dump()}
            await asyncio.sleep(0.2)

        yield {"event": "profile_ready", "data": profile.model_dump()}
        await asyncio.sleep(0.3)

        # 2. Forecasting Agent
        yield {
            "event": "state_change",
            "data": {"current_agent": "ForecastingAgent", "step": 2, "total_steps": 4, "status": "active"}
        }
        await asyncio.sleep(0.3)

        forecast, fore_logs = self.forecasting_agent.execute(profile, household_input)
        all_logs.extend(fore_logs)
        for log in fore_logs:
            yield {"event": "agent_thought", "data": log.model_dump()}
            await asyncio.sleep(0.2)

        yield {"event": "forecast_ready", "data": forecast.model_dump()}
        await asyncio.sleep(0.3)

        # 3. Strategy Agent (Round 1)
        yield {
            "event": "state_change",
            "data": {"current_agent": "StrategyAgent", "step": 3, "total_steps": 4, "status": "active"}
        }
        await asyncio.sleep(0.3)

        initial_actions, solar_feasibility, strat_logs_r1 = self.strategy_agent.execute(
            profile=profile,
            forecast=forecast,
            household_input=household_input,
            round_number=1
        )
        all_logs.extend(strat_logs_r1)
        for log in strat_logs_r1:
            yield {"event": "agent_thought", "data": log.model_dump()}
            await asyncio.sleep(0.2)

        yield {
            "event": "initial_strategy_ready",
            "data": {
                "actions": [a.model_dump() for a in initial_actions],
                "solar": solar_feasibility.model_dump() if solar_feasibility else None
            }
        }
        await asyncio.sleep(0.3)

        # 4. Critic Agent (Round 1)
        yield {
            "event": "state_change",
            "data": {"current_agent": "CriticAgent", "step": 4, "total_steps": 4, "status": "active"}
        }
        await asyncio.sleep(0.3)

        feedback_r1, cert_r1, crit_logs_r1 = self.critic_agent.audit_and_verify(
            actions=initial_actions,
            household_input=household_input,
            round_number=1
        )
        all_logs.extend(crit_logs_r1)
        for log in crit_logs_r1:
            yield {"event": "agent_thought", "data": log.model_dump()}
            await asyncio.sleep(0.2)

        delib_r1 = DeliberationRound(
            round_number=1,
            strategy_summary=f"Formulated {len(initial_actions)} actions totaling ₹{sum(a.upfront_cost_inr for a in initial_actions):,.0f} CapEx.",
            actions_count=len(initial_actions),
            critic_verdict=feedback_r1.overall_verdict,
            critic_score=feedback_r1.compliance_score,
            critique_feedback=feedback_r1
        )
        deliberation_history.append(delib_r1)
        yield {"event": "deliberation_round", "data": delib_r1.model_dump()}
        await asyncio.sleep(0.3)

        final_actions = initial_actions
        final_certificate = cert_r1

        # Deliberation Reflection Loop if revision needed
        if feedback_r1.overall_verdict == "REVISE_REQUIRED":
            yield {
                "event": "critic_revision_triggered",
                "data": {
                    "reason": "Critic requested revision based on constraints",
                    "rejected_actions": feedback_r1.rejected_action_ids,
                    "budget_overrun": feedback_r1.budget_overrun_inr
                }
            }
            await asyncio.sleep(0.4)

            yield {
                "event": "state_change",
                "data": {"current_agent": "StrategyAgent", "step": 3, "total_steps": 4, "status": "refining"}
            }
            revised_actions, _, strat_logs_r2 = self.strategy_agent.execute(
                profile=profile,
                forecast=forecast,
                household_input=household_input,
                critic_feedback=feedback_r1,
                round_number=2
            )
            all_logs.extend(strat_logs_r2)
            for log in strat_logs_r2:
                yield {"event": "agent_thought", "data": log.model_dump()}
                await asyncio.sleep(0.2)

            yield {
                "event": "state_change",
                "data": {"current_agent": "CriticAgent", "step": 4, "total_steps": 4, "status": "verifying"}
            }
            feedback_r2, cert_r2, crit_logs_r2 = self.critic_agent.audit_and_verify(
                actions=revised_actions,
                household_input=household_input,
                round_number=2
            )
            all_logs.extend(crit_logs_r2)
            for log in crit_logs_r2:
                yield {"event": "agent_thought", "data": log.model_dump()}
                await asyncio.sleep(0.2)

            delib_r2 = DeliberationRound(
                round_number=2,
                strategy_summary=f"Refined plan to {len(revised_actions)} verified interventions within budget limit.",
                actions_count=len(revised_actions),
                critic_verdict=feedback_r2.overall_verdict,
                critic_score=feedback_r2.compliance_score,
                critique_feedback=feedback_r2,
                strategy_response="Approved: Capital expenditure reconciled with budget and tenant guardrails."
            )
            deliberation_history.append(delib_r2)
            yield {"event": "deliberation_round", "data": delib_r2.model_dump()}

            final_actions = revised_actions
            final_certificate = cert_r2

        result = FullWorkflowResult(
            profile=profile,
            forecast=forecast,
            initial_action_plan=initial_actions,
            deliberation_history=deliberation_history,
            final_action_plan=final_actions,
            solar_feasibility=solar_feasibility,
            verification=final_certificate,
            agent_logs=all_logs
        )

        yield {
            "event": "state_change",
            "data": {"current_agent": "Completed", "step": 4, "total_steps": 4, "status": "completed"}
        }
        yield {"event": "workflow_complete", "data": result.model_dump()}
