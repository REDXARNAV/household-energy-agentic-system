"""
Unit tests for Agent 1: Data Intake & Profiling Agent.
"""

import pytest
from core.models import HouseholdInput, ApplianceInput, HouseholdConstraints
from core.agents.profiling_agent import ProfilingAgent


def test_profiling_agent_normalizes_appliances():
    agent = ProfilingAgent()
    household = HouseholdInput(
        household_id="TEST-HH-1",
        name="Test Residence",
        city="Pune",
        occupants_count=3,
        square_feet=1100.0,
        season="summer",
        constraints=HouseholdConstraints(capital_budget_inr=20000.0),
        appliances=[
            ApplianceInput(
                id="app-ac",
                name="1.5T AC",
                category="HVAC/Cooling",
                rated_watts=1500.0,
                daily_hours=8.0,
                star_rating=3,
                standby_hours=16.0,
                standby_watts=10.0,
                age_years=2.0
            ),
            ApplianceInput(
                id="app-geyser",
                name="25L Geyser",
                category="Water Heating",
                rated_watts=2000.0,
                daily_hours=2.0,
                star_rating=3,
                standby_hours=22.0,
                standby_watts=5.0,
                age_years=1.0
            )
        ]
    )

    profile, logs = agent.execute(household)

    assert profile.household_id == "TEST-HH-1"
    assert profile.total_connected_load_kw == 3.5  # 1500W + 2000W
    assert profile.total_monthly_kwh > 0
    assert profile.vampire_load_kwh_month > 0
    assert profile.vampire_load_percentage > 0
    assert len(profile.appliances) == 2
    assert len(logs) >= 2


def test_profiling_agent_derates_unserviced_appliance():
    agent = ProfilingAgent()
    app_serviced = ApplianceInput(
        id="serviced",
        name="Serviced AC",
        category="HVAC/Cooling",
        rated_watts=1500.0,
        daily_hours=6.0,
        star_rating=3,
        age_years=5.0,
        is_serviced_regularly=True
    )
    app_unserviced = ApplianceInput(
        id="unserviced",
        name="Unserviced AC",
        category="HVAC/Cooling",
        rated_watts=1500.0,
        daily_hours=6.0,
        star_rating=3,
        age_years=5.0,
        is_serviced_regularly=False
    )

    hh = HouseholdInput(
        household_id="TEST-DEG",
        name="Degradation Test",
        appliances=[app_serviced, app_unserviced]
    )

    profile, _ = agent.execute(hh)
    p_serviced = next(a for a in profile.appliances if a.id == "serviced")
    p_unserviced = next(a for a in profile.appliances if a.id == "unserviced")

    # Unserviced appliance should have degraded and consume more power
    assert p_unserviced.monthly_kwh > p_serviced.monthly_kwh
