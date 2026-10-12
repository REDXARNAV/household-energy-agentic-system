"""
Data models and schemas for the Household Energy Multi-Agent System.
Defines input parameters, intermediate agent state payloads, and final output contracts.
"""

from typing import List, Dict, Optional, Literal, Any
from pydantic import BaseModel, Field
import time


class ApplianceInput(BaseModel):
    id: str = Field(..., description="Unique identifier for the appliance")
    name: str = Field(..., description="Display name e.g., '1.5T Split AC Master Bedroom'")
    category: Literal[
        "HVAC/Cooling",
        "Water Heating",
        "Refrigeration",
        "Heavy Motor/Pumps",
        "Lighting",
        "Home Office/IT",
        "Kitchen/Cooking",
        "EV Charging",
        "Entertainment",
        "Miscellaneous"
    ] = Field(..., description="Appliance category")
    rated_watts: float = Field(..., gt=0, description="Rated power wattage in Watts")
    count: int = Field(default=1, ge=1, description="Number of identical units")
    daily_hours: float = Field(..., ge=0, le=24, description="Average operating hours per day")
    star_rating: int = Field(default=3, ge=1, le=5, description="BEE Star Rating (1 to 5 stars)")
    is_inverter: bool = Field(default=False, description="Whether appliance features Inverter motor/compressor")
    peak_hours_usage: float = Field(default=0.0, ge=0, le=6, description="Hours used during peak grid window (18:00 - 22:00)")
    standby_hours: float = Field(default=0.0, ge=0, le=24, description="Hours left plugged on standby / phantom draw")
    standby_watts: float = Field(default=5.0, ge=0, description="Standby power draw in Watts")
    age_years: float = Field(default=2.0, ge=0, description="Age of the appliance in years")
    is_serviced_regularly: bool = Field(default=True, description="Whether regularly maintained/serviced")


class HouseholdConstraints(BaseModel):
    capital_budget_inr: float = Field(default=25000.0, ge=0, description="Maximum upfront capital expenditure budget in INR")
    is_tenant: bool = Field(default=False, description="True if renting/tenant (cannot modify roof or drill major fixtures)")
    min_cooling_temp_c: float = Field(default=24.0, ge=16.0, le=30.0, description="Lowest thermostat setting user is willing to tolerate (°C)")
    wfh_occupants: int = Field(default=1, ge=0, description="Number of occupants working from home during day")
    max_lifestyle_disruption_tolerance: Literal["low", "medium", "high"] = Field(
        default="medium",
        description="User willingness to alter daily habits or comfort for bill savings"
    )
    solar_interest: bool = Field(default=True, description="Interested in rooftop solar feasibility analysis")


class HouseholdInput(BaseModel):
    household_id: str = Field(default="HH-PUNE-001", description="Identifier for the household")
    name: str = Field(default="Kulkarni Residence", description="Household reference name")
    city: str = Field(default="Pune, Maharashtra", description="Geographic location")
    property_type: Literal["Apartment", "Row House", "Independent Villa", "Studio"] = Field(
        default="Apartment", description="Structural type of home"
    )
    occupants_count: int = Field(default=4, ge=1, description="Total number of residents")
    square_feet: float = Field(default=1250.0, gt=100.0, description="Total carpet area in sq ft")
    season: Literal["summer", "monsoon", "winter"] = Field(default="summer", description="Current operational season")
    tariff_provider: str = Field(default="MSEDCL LT-I (Domestic)", description="Electricity distribution company & tariff")
    appliances: List[ApplianceInput] = Field(default_factory=list, description="Manifest of household appliances")
    constraints: HouseholdConstraints = Field(default_factory=HouseholdConstraints, description="User constraints and preferences")
    baseline_monthly_bill_inr: Optional[float] = Field(default=None, description="Actual past utility bill amount for validation")


class ApplianceNormalizedProfile(BaseModel):
    id: str
    name: str
    category: str
    daily_kwh: float
    monthly_kwh: float
    monthly_cost_inr: float
    peak_kwh: float
    standby_kwh: float
    percentage_of_total: float
    efficiency_score: float = Field(..., ge=0, le=100, description="0-100 efficiency score based on BEE baselines")
    benchmark_kwh_month: float
    excess_kwh_month: float


class HouseholdProfile(BaseModel):
    household_id: str
    name: str
    city: str
    property_type: str
    occupants_count: int
    square_feet: float
    season: str
    total_connected_load_kw: float
    total_daily_kwh: float
    total_monthly_kwh: float
    vampire_load_kwh_month: float
    vampire_load_percentage: float
    category_breakdown_kwh: Dict[str, float]
    category_breakdown_cost_inr: Dict[str, float]
    appliances: List[ApplianceNormalizedProfile]
    profiling_timestamp: float = Field(default_factory=time.time)


class HourlyLoadPoint(BaseModel):
    hour: int
    hour_label: str
    base_load_kw: float
    cooling_kw: float
    appliance_kw: float
    total_kw: float
    is_peak_hour: bool


class TariffSlabDetail(BaseModel):
    slab_name: str
    units_in_slab: float
    rate_per_unit: float
    amount_inr: float


class MonthlyBillBreakdown(BaseModel):
    total_kwh: float
    energy_charges_inr: float
    fixed_charges_inr: float
    fuel_adjustment_charge_inr: float
    electricity_duty_inr: float
    peak_tod_surcharge_inr: float
    gross_monthly_bill_inr: float
    slabs: List[TariffSlabDetail]
    effective_rate_per_kwh: float


class AnomalyItem(BaseModel):
    id: str
    appliance_id: str
    appliance_name: str
    category: str
    severity: Literal["HIGH", "MEDIUM", "LOW"]
    title: str
    description: str
    root_cause: str
    current_actual_kwh_month: float
    baseline_expected_kwh_month: float
    excess_wasted_kwh_month: float
    monthly_financial_loss_inr: float
    urgency_recommendation: str


class AnomalyReport(BaseModel):
    total_anomalies_detected: int
    critical_anomalies_count: int
    total_excess_kwh_month: float
    total_monthly_financial_loss_inr: float
    annual_potential_loss_inr: float
    anomalies: List[AnomalyItem]
    peak_coincidence_flag: bool
    phantom_leak_severity: Literal["NORMAL", "ELEVATED", "CRITICAL"]


class ForecastReport(BaseModel):
    predicted_monthly_kwh: float
    bill_breakdown: MonthlyBillBreakdown
    hourly_load_curve: List[HourlyLoadPoint]
    co2_emissions_kg_month: float
    daily_average_kwh: float
    cooling_season_surcharge_pct: float
    anomaly_report: AnomalyReport


class ActionRecommendation(BaseModel):
    id: str
    tier: Literal["Tier 1: Zero-Cost", "Tier 2: Low-Cost", "Tier 3: Strategic/Solar"]
    title: str
    category: str
    description: str
    action_steps: List[str]
    monthly_kwh_saved: float
    monthly_inr_saved: float
    upfront_cost_inr: float
    payback_period_months: float
    co2_saved_kg_month: float
    difficulty: Literal["Easy", "Moderate", "Complex"]
    priority: int = Field(default=1, ge=1, le=10)
    is_critic_approved: bool = True
    critique_notes: Optional[str] = None


class SolarFeasibility(BaseModel):
    is_viable: bool
    recommended_kwp: float
    roof_area_sqft_required: float
    monthly_solar_generation_kwh: float
    gross_system_cost_inr: float
    pm_surya_ghar_subsidy_inr: float
    net_investment_inr: float
    monthly_bill_savings_inr: float
    annual_savings_inr: float
    simple_payback_years: float
    co2_offset_tonnes_year: float
    tenant_disclaimer: Optional[str] = None
    notes: List[str]


class CriticFeedback(BaseModel):
    round_number: int
    overall_verdict: Literal["APPROVED", "REVISE_REQUIRED"]
    compliance_score: float = Field(..., ge=0, le=100)
    budget_check_passed: bool
    tenancy_check_passed: bool
    comfort_check_passed: bool
    lifestyle_check_passed: bool
    budget_overrun_inr: float = 0.0
    critique_comments: List[str]
    rejected_action_ids: List[str] = Field(default_factory=list)
    required_modifications: List[str] = Field(default_factory=list)


class DeliberationRound(BaseModel):
    round_number: int
    strategy_summary: str
    actions_count: int
    critic_verdict: Literal["APPROVED", "REVISE_REQUIRED"]
    critic_score: float
    critique_feedback: CriticFeedback
    strategy_response: Optional[str] = None


class VerificationCertificate(BaseModel):
    is_certified: bool
    compliance_score: float
    certification_timestamp: float = Field(default_factory=time.time)
    verified_by: str = "User Simulation & Verification Agent"
    total_actions_approved: int
    total_monthly_kwh_reduction: float
    total_monthly_savings_inr: float
    total_upfront_capex_inr: float
    net_first_year_roi_pct: float
    tenant_compliance_verified: bool
    budget_compliance_verified: bool
    comfort_guardrails_verified: bool


class AgentLog(BaseModel):
    timestamp: float = Field(default_factory=time.time)
    agent_name: str
    phase: str
    thought: str
    status: Literal["info", "thinking", "action", "warning", "success", "critique"]
    metadata: Dict[str, Any] = Field(default_factory=dict)


class FullWorkflowResult(BaseModel):
    profile: HouseholdProfile
    forecast: ForecastReport
    initial_action_plan: List[ActionRecommendation]
    deliberation_history: List[DeliberationRound]
    final_action_plan: List[ActionRecommendation]
    solar_feasibility: Optional[SolarFeasibility]
    verification: VerificationCertificate
    agent_logs: List[AgentLog]
