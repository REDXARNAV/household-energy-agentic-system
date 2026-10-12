"""
Unit tests for Agent 3: Strategy & Optimization Agent.
"""

import pytest
from core.models import HouseholdInput, ApplianceInput, HouseholdConstraints
from core.agents.profiling_agent import ProfilingAgent
from core.agents.forecasting_agent import ForecastingAgent
from core.agents.strategy_agent import StrategyAgent


def test_strategy_agent_generates_tiered_actions():
    profiling_agent = ProfilingAgent()
    forecasting_agent = ForecastingAgent()
    strategy_agent = StrategyAgent()

    hh = HouseholdInput(
        household_id="TEST-STRAT",
        name="Strategy Test Household",
        constraints=HouseholdConstraints(
            capital_budget_inr=30000.0,
            is_tenant=False,
            min_cooling_temp_c=24.0
        ),
        appliances=[
            ApplianceInput(
                id="ac-1",
                name="Master AC",
                category="HVAC/Cooling",
                rated_watts=1500.0,
                daily_hours=8.0,
                star_rating=2,
                is_serviced_regularly=False
            ),
            ApplianceInput(
                id="geyser-1",
                name="Storage Geyser",
                category="Water Heating",
                rated_watts=2000.0,
                daily_hours=3.0
            )
        ]
    )

    profile, _ = profiling_agent.execute(hh)
    forecast, _ = forecasting_agent.execute(profile, hh)
    actions, solar, logs = strategy_agent.execute(profile, forecast, hh, round_number=1)

    assert len(actions) > 0
    # Must have Tier 1 zero-cost actions
    assert any(a.tier == "Tier 1: Zero-Cost" for a in actions)
    # Solar feasibility must be computed
    assert solar is not None
    assert solar.recommended_kwp > 0
    assert solar.pm_surya_ghar_subsidy_inr > 0
    assert solar.simple_payback_years > 0
