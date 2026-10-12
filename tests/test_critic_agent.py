"""
Unit tests for Agent 4: User Simulation & Verification Agent (Critic Loop).
"""

import pytest
from core.models import HouseholdInput, ApplianceInput, HouseholdConstraints, ActionRecommendation
from core.agents.critic_agent import CriticAgent


def test_critic_enforces_budget_limit():
    critic = CriticAgent()
    hh = HouseholdInput(
        household_id="TEST-BUDGET",
        name="Budget Constrained User",
        constraints=HouseholdConstraints(
            capital_budget_inr=5000.0,  # Very small budget
            is_tenant=False
        )
    )

    actions = [
        ActionRecommendation(
            id="ACT-EXPENSIVE",
            tier="Tier 3: Strategic/Solar",
            title="Costly Upgrade",
            category="HVAC/Cooling",
            description="High cost",
            action_steps=["Buy new AC"],
            monthly_kwh_saved=100.0,
            monthly_inr_saved=1200.0,
            upfront_cost_inr=35000.0,  # 35k exceeds 5k budget
            payback_period_months=29.0,
            co2_saved_kg_month=82.0,
            difficulty="Complex"
        )
    ]

    feedback, cert, _ = critic.audit_and_verify(actions, hh, round_number=1)

    assert feedback.overall_verdict == "REVISE_REQUIRED"
    assert not feedback.budget_check_passed
    assert feedback.budget_overrun_inr == 30000.0
    assert "ACT-EXPENSIVE" in feedback.rejected_action_ids


def test_critic_protects_tenant_rights():
    critic = CriticAgent()
    hh = HouseholdInput(
        household_id="TEST-TENANT",
        name="Tenant User",
        constraints=HouseholdConstraints(
            capital_budget_inr=50000.0,
            is_tenant=True  # Renter cannot make permanent structural replacements
        )
    )

    actions = [
        ActionRecommendation(
            id="ACT-T3-AC-UPGRADE",
            tier="Tier 3: Strategic/Solar",
            title="Inverter AC Upgrade",
            category="HVAC/Cooling",
            description="Replace wall mounted AC",
            action_steps=["Replace AC"],
            monthly_kwh_saved=80.0,
            monthly_inr_saved=1000.0,
            upfront_cost_inr=30000.0,
            payback_period_months=30.0,
            co2_saved_kg_month=65.0,
            difficulty="Complex"
        )
    ]

    feedback, cert, _ = critic.audit_and_verify(actions, hh, round_number=1)

    assert not feedback.tenancy_check_passed
    assert "ACT-T3-AC-UPGRADE" in feedback.rejected_action_ids
    assert any("TENANCY" in c for c in feedback.critique_comments)
