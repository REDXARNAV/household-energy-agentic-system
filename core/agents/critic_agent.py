"""
Agent 4: User Simulation & Verification Agent (Critic Loop)
Simulates realistic user constraint checks (budget limits, tenancy rules, comfort thresholds),
critiques the Strategy Agent's recommendations, and forces iterative refinement
before issuing the final Verification Certificate.
"""

from typing import List, Tuple
from core.models import (
    ActionRecommendation,
    HouseholdInput,
    CriticFeedback,
    VerificationCertificate,
    AgentLog
)
from core.llm_engine import default_llm_engine


class CriticAgent:
    """
    User Simulation & Verification Agent.
    Audits recommendations against user constraints and closes the reflection loop.
    """

    def __init__(self, llm_engine=None):
        self.name = "User Simulation & Verification Agent"
        self.llm = llm_engine or default_llm_engine

    def audit_and_verify(
        self,
        actions: List[ActionRecommendation],
        household_input: HouseholdInput,
        round_number: int = 1
    ) -> Tuple[CriticFeedback, VerificationCertificate, List[AgentLog]]:
        logs: List[AgentLog] = []

        logs.append(
            AgentLog(
                agent_name=self.name,
                phase=f"User Constraint Verification (Round {round_number})",
                thought=(
                    f"Auditing proposed action plan against user constraints for '{household_input.name}'. "
                    f"Budget Limit: ₹{household_input.constraints.capital_budget_inr:,.0f}, "
                    f"Tenant: {household_input.constraints.is_tenant}, "
                    f"Min Cooling Temp: {household_input.constraints.min_cooling_temp_c}°C."
                ),
                status="thinking",
                metadata={"round": round_number}
            )
        )

        constraints = household_input.constraints
        critique_comments: List[str] = []
        rejected_action_ids: List[str] = []
        required_modifications: List[str] = []

        total_capex = sum(act.upfront_cost_inr for act in actions)
        compliance_score = 100.0

        # Check 1: Upfront Budget Envelope
        budget_passed = True
        budget_overrun = 0.0
        if total_capex > constraints.capital_budget_inr:
            budget_passed = False
            budget_overrun = total_capex - constraints.capital_budget_inr
            penalty = min(40.0, (budget_overrun / constraints.capital_budget_inr) * 30.0)
            compliance_score -= penalty

            critique_comments.append(
                f"BUDGET OVERRUN: Cumulative upfront CapEx is ₹{total_capex:,.0f}, which exceeds the user's "
                f"declared budget limit of ₹{constraints.capital_budget_inr:,.0f} by ₹{budget_overrun:,.0f}."
            )
            required_modifications.append(
                "Filter out high-CapEx Tier 3 items or relegate to long-term optional roadmap."
            )

            # Mark highest CapEx item for rejection if over budget
            high_capex_actions = sorted(
                [a for a in actions if a.tier == "Tier 3: Strategic/Solar" and a.upfront_cost_inr > 0],
                key=lambda x: x.upfront_cost_inr,
                reverse=True
            )
            for act in high_capex_actions:
                if total_capex - act.upfront_cost_inr <= constraints.capital_budget_inr or len(rejected_action_ids) == 0:
                    rejected_action_ids.append(act.id)
                    total_capex -= act.upfront_cost_inr
                    if total_capex <= constraints.capital_budget_inr:
                        break

        # Check 2: Tenancy & Property Modification Rights
        tenancy_passed = True
        if constraints.is_tenant:
            for act in actions:
                # Upgrades like AC replacement or heavy wiring are prohibited for tenants
                if "AC-UPGRADE" in act.id or (act.tier == "Tier 3: Strategic/Solar" and act.upfront_cost_inr > 10000):
                    tenancy_passed = False
                    compliance_score -= 25.0
                    if act.id not in rejected_action_ids:
                        rejected_action_ids.append(act.id)
                    critique_comments.append(
                        f"TENANCY CONFLICT ({act.title}): User is a tenant/renter. Major appliance replacements "
                        f"or structural alterations are landlord responsibilities and not viable for tenant CapEx."
                    )
                    required_modifications.append(
                        f"Replace {act.title} with tenant-friendly portable measures (maintenance servicing or smart plugs)."
                    )

        # Check 3: Comfort & Thermal Health Guardrails
        comfort_passed = True
        for act in actions:
            if "ACT-T1-AC-TEMP" in act.id:
                # Verify that recommendation doesn't violate minimum temperature tolerance
                if constraints.min_cooling_temp_c > 26.0:
                    # User needs lower temp
                    comfort_passed = False
                    compliance_score -= 10.0
                    critique_comments.append(
                        f"COMFORT GUARDRAIL: Calibrating AC to 26°C may cause thermal discomfort based on user preference."
                    )

        # Check 4: Lifestyle & Disruption Guardrails
        lifestyle_passed = True
        if constraints.max_lifestyle_disruption_tolerance == "low":
            peak_shift_act = next((a for a in actions if "PEAK-SHIFT" in a.id), None)
            if peak_shift_act and constraints.wfh_occupants > 2:
                critique_comments.append(
                    "LIFESTYLE NOTE: Ensure night load shift does not interrupt essential home office tasks."
                )

        # Overall Verdict
        compliance_score = max(10.0, min(100.0, round(compliance_score, 1)))

        # In Round 1, if there are critical budget or tenancy flaws, trigger revision
        needs_revision = (
            round_number == 1 and
            (not budget_passed or not tenancy_passed or compliance_score < 80.0)
        )

        overall_verdict = "REVISE_REQUIRED" if needs_revision else "APPROVED"

        feedback = CriticFeedback(
            round_number=round_number,
            overall_verdict=overall_verdict,
            compliance_score=compliance_score,
            budget_check_passed=budget_passed,
            tenancy_check_passed=tenancy_passed,
            comfort_check_passed=comfort_passed,
            lifestyle_check_passed=lifestyle_passed,
            budget_overrun_inr=round(budget_overrun, 2),
            critique_comments=critique_comments,
            rejected_action_ids=rejected_action_ids,
            required_modifications=required_modifications
        )

        # Compute Verification Certificate Metrics
        approved_actions = [a for a in actions if a.id not in rejected_action_ids]
        total_kwh_reduction = sum(a.monthly_kwh_saved for a in approved_actions)
        total_monthly_savings = sum(a.monthly_inr_saved for a in approved_actions)
        final_capex = sum(a.upfront_cost_inr for a in approved_actions)
        annual_savings = total_monthly_savings * 12.0
        roi_pct = (annual_savings / final_capex * 100.0) if final_capex > 0 else 999.0

        certificate = VerificationCertificate(
            is_certified=(overall_verdict == "APPROVED"),
            compliance_score=compliance_score if overall_verdict == "APPROVED" else min(75.0, compliance_score),
            total_actions_approved=len(approved_actions),
            total_monthly_kwh_reduction=round(total_kwh_reduction, 1),
            total_monthly_savings_inr=round(total_monthly_savings, 2),
            total_upfront_capex_inr=round(final_capex, 2),
            net_first_year_roi_pct=round(min(999.0, roi_pct), 1),
            tenant_compliance_verified=tenancy_passed or not constraints.is_tenant,
            budget_compliance_verified=budget_passed or final_capex <= constraints.capital_budget_inr,
            comfort_guardrails_verified=comfort_passed
        )

        thought = self.llm.generate_agent_thought(
            agent_role=self.name,
            task_context=f"Audit Round {round_number} for {household_input.name}",
            data_payload={
                "verdict": overall_verdict,
                "score": compliance_score,
                "budget": constraints.capital_budget_inr,
                "is_tenant": constraints.is_tenant,
                "min_temp": constraints.min_cooling_temp_c,
                "rejected_count": len(rejected_action_ids)
            }
        )

        logs.append(
            AgentLog(
                agent_name=self.name,
                phase=f"Audit Decision: {overall_verdict}",
                thought=thought,
                status="success" if overall_verdict == "APPROVED" else "critique",
                metadata={
                    "verdict": overall_verdict,
                    "compliance_score": compliance_score,
                    "budget_overrun_inr": budget_overrun,
                    "rejected_actions": rejected_action_ids
                }
            )
        )

        return feedback, certificate, logs
