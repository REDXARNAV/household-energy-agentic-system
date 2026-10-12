"""
Unit tests for Agent 2: Forecasting & Anomaly Detection Agent.
"""

import pytest
from core.models import HouseholdInput, ApplianceInput
from core.agents.profiling_agent import ProfilingAgent
from core.agents.forecasting_agent import ForecastingAgent
from core.tariffs import calculate_msedcl_bill


def test_msedcl_tariff_slabs():
    # Test 250 units: 100 @ 4.71 + 150 @ 10.29
    bill_250 = calculate_msedcl_bill(250.0)
    assert bill_250.total_kwh == 250.0
    assert len(bill_250.slabs) == 4
    assert bill_250.slabs[0].units_in_slab == 100.0
    assert bill_250.slabs[1].units_in_slab == 150.0
    assert bill_250.gross_monthly_bill_inr > bill_250.energy_charges_inr  # includes duties + fixed


def test_forecasting_and_anomaly_detection():
    profiling_agent = ProfilingAgent()
    forecasting_agent = ForecastingAgent()

    hh = HouseholdInput(
        household_id="TEST-ANOM",
        name="Anomaly Residence",
        appliances=[
            ApplianceInput(
                id="ac-bad",
                name="Defective AC",
                category="HVAC/Cooling",
                rated_watts=1600.0,
                daily_hours=10.0,
                star_rating=1,  # 1-star inefficient
                age_years=7.0,
                is_serviced_regularly=False  # Heavy degradation
            ),
            ApplianceInput(
                id="ev-peak",
                name="EV Fast Charger",
                category="EV Charging",
                rated_watts=2000.0,
                daily_hours=3.0,
                peak_hours_usage=3.0  # Run fully during peak 18-22h
            )
        ]
    )

    profile, _ = profiling_agent.execute(hh)
    forecast, logs = forecasting_agent.execute(profile, hh)

    assert forecast.predicted_monthly_kwh > 0
    assert len(forecast.hourly_load_curve) == 24
    assert forecast.anomaly_report.total_anomalies_detected >= 1
    # EV charging during peak should be flagged
    assert any("EV" in a.title or "Peak" in a.title for a in forecast.anomaly_report.anomalies)
