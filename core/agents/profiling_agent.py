"""
Agent 1: Data Intake & Profiling Agent
Responsible for ingesting raw household utility inputs, appliance manifests,
and regional context. Normalizes duty cycles, computes vampire/phantom loads,
and produces a standardized HouseholdProfile.
"""

from typing import List, Dict, Tuple
from core.models import (
    HouseholdInput,
    HouseholdProfile,
    ApplianceNormalizedProfile,
    AgentLog
)
from core.data.appliance_catalog import (
    STAR_RATING_EFFICIENCY_MAP,
    INVERTER_EFFICIENCY_BONUS,
    UNSERVICED_ANNUAL_DEGRADATION,
    SERVICED_ANNUAL_DEGRADATION,
    SEASONAL_WEATHER_FACTORS
)
from core.llm_engine import default_llm_engine


class ProfilingAgent:
    """
    Data Intake & Profiling Agent.
    Normalizes appliance metrics, assesses phantom power, and structures household baselines.
    """

    def __init__(self, llm_engine=None):
        self.name = "Data Intake & Profiling Agent"
        self.llm = llm_engine or default_llm_engine

    def execute(self, household_input: HouseholdInput) -> Tuple[HouseholdProfile, List[AgentLog]]:
        logs: List[AgentLog] = []

        # Step 1: Ingestion
        logs.append(
            AgentLog(
                agent_name=self.name,
                phase="Ingestion",
                thought=f"Received manifest for '{household_input.name}' in {household_input.city}. "
                        f"Occupants: {household_input.occupants_count}, Area: {household_input.square_feet} sq ft, "
                        f"Season: {household_input.season.upper()}, Tariff: {household_input.tariff_provider}.",
                status="thinking",
                metadata={"household_id": household_input.household_id}
            )
        )

        total_connected_load_w = 0.0
        normalized_appliances: List[ApplianceNormalizedProfile] = []
        category_kwh_map: Dict[str, float] = {}
        total_monthly_vampire_kwh = 0.0

        season = household_input.season.lower()
        season_multipliers = SEASONAL_WEATHER_FACTORS.get(season, SEASONAL_WEATHER_FACTORS["summer"])

        # Step 2: Appliance Normalization
        for app in household_input.appliances:
            total_connected_load_w += app.rated_watts * app.count

            # Base star rating multiplier
            star_factor = STAR_RATING_EFFICIENCY_MAP.get(app.star_rating, 1.0)

            # Inverter technology discount
            inverter_factor = INVERTER_EFFICIENCY_BONUS if app.is_inverter else 1.0

            # Maintenance & Age degradation
            deg_rate = SERVICED_ANNUAL_DEGRADATION if app.is_serviced_regularly else UNSERVICED_ANNUAL_DEGRADATION
            age_factor = 1.0 + (app.age_years * deg_rate)

            # Seasonal category climate multiplier
            season_factor = season_multipliers.get(app.category, 1.0)

            # Combined efficiency factor
            effective_efficiency = star_factor * inverter_factor * age_factor * season_factor

            # Active operating consumption (kWh/day)
            active_daily_kwh = (app.count * app.rated_watts * app.daily_hours * effective_efficiency) / 1000.0

            # Standby / Phantom draw (kWh/day)
            standby_daily_kwh = (app.count * app.standby_watts * app.standby_hours) / 1000.0
            total_monthly_vampire_kwh += standby_daily_kwh * 30.5

            total_app_daily_kwh = active_daily_kwh + standby_daily_kwh
            total_app_monthly_kwh = total_app_daily_kwh * 30.5

            # Benchmark comparison (ideal 5-star maintained unit)
            ideal_efficiency = STAR_RATING_EFFICIENCY_MAP.get(5, 0.76) * (INVERTER_EFFICIENCY_BONUS if "AC" in app.name or "Fridge" in app.name else 1.0)
            benchmark_daily_kwh = (app.count * app.rated_watts * app.daily_hours * ideal_efficiency) / 1000.0
            benchmark_monthly_kwh = benchmark_daily_kwh * 30.5
            excess_kwh = max(0.0, total_app_monthly_kwh - benchmark_monthly_kwh)

            # Efficiency score (0-100)
            ratio = benchmark_monthly_kwh / total_app_monthly_kwh if total_app_monthly_kwh > 0 else 1.0
            efficiency_score = round(min(100.0, max(20.0, ratio * 100.0)), 1)

            # Peak consumption (during 18:00 - 22:00)
            peak_daily_kwh = (app.count * app.rated_watts * app.peak_hours_usage * effective_efficiency) / 1000.0

            # Approximate cost (average baseline ~₹11.5/unit)
            estimated_monthly_cost = total_app_monthly_kwh * 11.50

            category_kwh_map[app.category] = category_kwh_map.get(app.category, 0.0) + total_app_monthly_kwh

            normalized_appliances.append(
                ApplianceNormalizedProfile(
                    id=app.id,
                    name=app.name,
                    category=app.category,
                    daily_kwh=round(total_app_daily_kwh, 2),
                    monthly_kwh=round(total_app_monthly_kwh, 2),
                    monthly_cost_inr=round(estimated_monthly_cost, 2),
                    peak_kwh=round(peak_daily_kwh * 30.5, 2),
                    standby_kwh=round(standby_daily_kwh * 30.5, 2),
                    percentage_of_total=0.0,  # Will be normalized below
                    efficiency_score=efficiency_score,
                    benchmark_kwh_month=round(benchmark_monthly_kwh, 2),
                    excess_kwh_month=round(excess_kwh, 2)
                )
            )

        # Step 3: Household Aggregation
        total_monthly_kwh = sum(app.monthly_kwh for app in normalized_appliances)
        total_daily_kwh = total_monthly_kwh / 30.5 if total_monthly_kwh > 0 else 0.0

        # Calculate percentages
        for app in normalized_appliances:
            if total_monthly_kwh > 0:
                app.percentage_of_total = round((app.monthly_kwh / total_monthly_kwh) * 100.0, 1)

        category_breakdown_kwh = {k: round(v, 2) for k, v in category_kwh_map.items()}
        category_breakdown_cost = {k: round(v * 11.50, 2) for k, v in category_kwh_map.items()}

        vampire_percentage = (
            round((total_monthly_vampire_kwh / total_monthly_kwh) * 100.0, 1)
            if total_monthly_kwh > 0 else 0.0
        )

        profile = HouseholdProfile(
            household_id=household_input.household_id,
            name=household_input.name,
            city=household_input.city,
            property_type=household_input.property_type,
            occupants_count=household_input.occupants_count,
            square_feet=household_input.square_feet,
            season=household_input.season,
            total_connected_load_kw=round(total_connected_load_w / 1000.0, 2),
            total_daily_kwh=round(total_daily_kwh, 2),
            total_monthly_kwh=round(total_monthly_kwh, 2),
            vampire_load_kwh_month=round(total_monthly_vampire_kwh, 2),
            vampire_load_percentage=vampire_percentage,
            category_breakdown_kwh=category_breakdown_kwh,
            category_breakdown_cost_inr=category_breakdown_cost,
            appliances=normalized_appliances
        )

        # Agent Reasoning Log
        thought = self.llm.generate_agent_thought(
            agent_role=self.name,
            task_context=f"Normalized energy profile for {household_input.name}",
            data_payload={
                "name": household_input.name,
                "appliance_count": len(household_input.appliances),
                "total_monthly_kwh": profile.total_monthly_kwh,
                "vampire_pct": profile.vampire_load_percentage,
                "connected_load_kw": profile.total_connected_load_kw
            }
        )

        logs.append(
            AgentLog(
                agent_name=self.name,
                phase="Profiling Complete",
                thought=thought,
                status="success",
                metadata={
                    "total_monthly_kwh": profile.total_monthly_kwh,
                    "connected_load_kw": profile.total_connected_load_kw,
                    "vampire_percentage": profile.vampire_load_percentage
                }
            )
        )

        return profile, logs
