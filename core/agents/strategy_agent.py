"""
Agent 3: Strategy & Optimization Agent (Energy Consultant)
Synthesizes anomaly reports, tariff structures, and household profiles to formulate
a prioritized, multi-tiered energy-saving action plan and rooftop solar PV feasibility.
Supports iterative reflection and revision when critiqued by the Critic Agent.
"""

import math
from typing import List, Tuple, Optional
from core.models import (
    HouseholdProfile,
    ForecastReport,
    HouseholdInput,
    ActionRecommendation,
    SolarFeasibility,
    CriticFeedback,
    AgentLog
)
from core.tariffs import calculate_marginal_savings
from core.llm_engine import default_llm_engine


INDIA_GRID_EMISSION_FACTOR = 0.82  # kg CO2 per kWh


class StrategyAgent:
    """
    Strategy & Optimization Agent.
    Formulates prioritized energy interventions and refines them in response to critic feedback.
    """

    def __init__(self, llm_engine=None):
        self.name = "Strategy & Optimization Agent"
        self.llm = llm_engine or default_llm_engine

    def execute(
        self,
        profile: HouseholdProfile,
        forecast: ForecastReport,
        household_input: HouseholdInput,
        critic_feedback: Optional[CriticFeedback] = None,
        round_number: int = 1
    ) -> Tuple[List[ActionRecommendation], Optional[SolarFeasibility], List[AgentLog]]:
        logs: List[AgentLog] = []

        is_revision = critic_feedback is not None and round_number > 1
        phase_label = f"Strategy Optimization (Round {round_number})"

        logs.append(
            AgentLog(
                agent_name=self.name,
                phase=phase_label,
                thought=(
                    f"Recalibrating strategy based on Critic feedback. Re-allocating budget within "
                    f"₹{household_input.constraints.capital_budget_inr:,.0f} limit and tenant constraints."
                    if is_revision else
                    f"Consulting on {len(forecast.anomaly_report.anomalies)} diagnosed anomalies. "
                    f"Formulating 3-tiered mitigation roadmap."
                ),
                status="thinking" if not is_revision else "critique",
                metadata={"round": round_number, "is_revision": is_revision}
            )
        )

        actions: List[ActionRecommendation] = []
        user_budget = household_input.constraints.capital_budget_inr
        is_tenant = household_input.constraints.is_tenant
        min_temp = household_input.constraints.min_cooling_temp_c

        # ---------------------------------------------------------
        # TIER 1: ZERO-COST BEHAVIORAL ACTIONS (Always Feasible, ₹0)
        # ---------------------------------------------------------

        # 1. AC Thermostat Optimization
        ac_apps = [a for a in household_input.appliances if a.category == "HVAC/Cooling"]
        if ac_apps:
            # Each degree celsius higher saves ~6% AC electricity
            total_ac_monthly_kwh = sum(
                (next(n.monthly_kwh for n in profile.appliances if n.id == a.id))
                for a in ac_apps
            )
            # Setting to 24°C from typical 20°C (4°C difference = ~24% savings)
            temp_target = max(24.0, min_temp)
            temp_diff = max(1.0, 24.0 - 20.0)
            ac_kwh_saved = round(total_ac_monthly_kwh * (temp_diff * 0.06), 1)
            inr_saved, _ = calculate_marginal_savings(profile.total_monthly_kwh, ac_kwh_saved)

            actions.append(
                ActionRecommendation(
                    id="ACT-T1-AC-TEMP",
                    tier="Tier 1: Zero-Cost",
                    title=f"Thermostat Calibration to {temp_target:.0f}°C with Ceiling Fan Synergy",
                    category="HVAC/Cooling",
                    description=(
                        f"Calibrate AC setpoint to {temp_target:.0f}°C (aligned with BEE standard default). "
                        f"Operating AC at 24°C with a slow ceiling fan generates equivalent comfort to 20°C while "
                        f"cutting compressor run cycles by ~24%."
                    ),
                    action_steps=[
                        f"Set all bedroom and living room AC remotes permanently to {temp_target:.0f}°C.",
                        "Run ceiling fan at low-medium speed (speed 2 or 3) to break thermal room stratification.",
                        "Seal window edge drafts and draw curtains during peak afternoon sunlight."
                    ],
                    monthly_kwh_saved=ac_kwh_saved,
                    monthly_inr_saved=inr_saved,
                    upfront_cost_inr=0.0,
                    payback_period_months=0.0,
                    co2_saved_kg_month=round(ac_kwh_saved * INDIA_GRID_EMISSION_FACTOR, 1),
                    difficulty="Easy",
                    priority=1
                )
            )

        # 2. Peak-Hour Load Shifting (EV / Pumps / Washing)
        peak_heavy_apps = [
            a for a in household_input.appliances
            if a.peak_hours_usage > 0 and a.category in ["EV Charging", "Heavy Motor/Pumps", "Kitchen/Cooking"]
        ]
        if peak_heavy_apps:
            total_shifted_kwh = sum(
                (a.rated_watts * a.peak_hours_usage * 30.5) / 1000.0
                for a in peak_heavy_apps
            )
            # Avoid peak surcharge (₹1.10/unit) and gain off-peak rebate (₹1.50/unit) -> ₹2.60/unit advantage
            shift_inr_saved = round(total_shifted_kwh * 2.60, 2)

            actions.append(
                ActionRecommendation(
                    id="ACT-T1-PEAK-SHIFT",
                    tier="Tier 1: Zero-Cost",
                    title="Off-Peak Grid Window Shifting (EV & Heavy Loads)",
                    category="EV Charging",
                    description=(
                        f"Shift {', '.join(a.name for a in peak_heavy_apps)} away from the peak window "
                        f"(18:00 - 22:00) to off-peak night slot (post 22:30) or midday solar hours."
                    ),
                    action_steps=[
                        "Program EV charger / two-wheeler scheduled timer to start charging at 23:00.",
                        "Run water booster pumps between 09:00 - 11:00 instead of evening peak.",
                        "Eliminate peak maximum demand indicator (MDI) billing penalties."
                    ],
                    monthly_kwh_saved=round(total_shifted_kwh * 0.1, 1),  # Slight thermal efficiency gain
                    monthly_inr_saved=shift_inr_saved,
                    upfront_cost_inr=0.0,
                    payback_period_months=0.0,
                    co2_saved_kg_month=round(total_shifted_kwh * 0.1 * INDIA_GRID_EMISSION_FACTOR, 1),
                    difficulty="Easy",
                    priority=2
                )
            )

        # 3. Phantom Power Zero-Cost Mitigation
        if profile.vampire_load_kwh_month > 15.0:
            phantom_kwh_saved = round(profile.vampire_load_kwh_month * 0.65, 1)
            phantom_inr, _ = calculate_marginal_savings(profile.total_monthly_kwh, phantom_kwh_saved)
            actions.append(
                ActionRecommendation(
                    id="ACT-T1-VAMPIRE-CUTOFF",
                    tier="Tier 1: Zero-Cost",
                    title="Phantom Load Manual Cutoff Protocol",
                    category="Miscellaneous",
                    description=(
                        f"Turn off wall switch sockets for entertainment centers, gaming consoles, microwaves, "
                        f"and workstation monitors when not in active use."
                    ),
                    action_steps=[
                        "Switch off TV, Set-Top Box, and gaming console switchboards before sleeping.",
                        "Unplug mobile and laptop adapters when devices reach full charge.",
                        "Turn off microwave display switch when cooking is completed."
                    ],
                    monthly_kwh_saved=phantom_kwh_saved,
                    monthly_inr_saved=phantom_inr,
                    upfront_cost_inr=0.0,
                    payback_period_months=0.0,
                    co2_saved_kg_month=round(phantom_kwh_saved * INDIA_GRID_EMISSION_FACTOR, 1),
                    difficulty="Easy",
                    priority=3
                )
            )

        # ---------------------------------------------------------
        # TIER 2: LOW-COST OPERATIONAL RETROFITS (< ₹5,000 CapEx)
        # ---------------------------------------------------------

        # 4. AC Coil Deep Cleaning & Service
        unserviced_acs = [a for a in household_input.appliances if a.category == "HVAC/Cooling" and not a.is_serviced_regularly]
        if unserviced_acs:
            ac_app = unserviced_acs[0]
            norm_ac = next(n for n in profile.appliances if n.id == ac_app.id)
            service_kwh_saved = round(norm_ac.monthly_kwh * 0.22, 1)
            service_inr, _ = calculate_marginal_savings(profile.total_monthly_kwh, service_kwh_saved)
            service_cost = 899.0 * len(unserviced_acs)

            actions.append(
                ActionRecommendation(
                    id="ACT-T2-AC-SERVICE",
                    tier="Tier 2: Low-Cost",
                    title=f"AC Deep Chemical Foam Cleaning & Coil Descaling ({len(unserviced_acs)} Unit)",
                    category="HVAC/Cooling",
                    description=(
                        "Professional chemical foam pressure jet cleaning of outdoor condenser and indoor evaporator coils. "
                        "Restores heat dissipation, reduces compressor pressure strain, and recovers 18-22% lost efficiency."
                    ),
                    action_steps=[
                        "Book certified HVAC technician for deep chemical jet wash.",
                        "Clean dust mesh filters every 15 days.",
                        "Check refrigerant operating pressure and thermal expansion valve."
                    ],
                    monthly_kwh_saved=service_kwh_saved,
                    monthly_inr_saved=service_inr,
                    upfront_cost_inr=service_cost,
                    payback_period_months=round(service_cost / service_inr if service_inr > 0 else 1.0, 1),
                    co2_saved_kg_month=round(service_kwh_saved * INDIA_GRID_EMISSION_FACTOR, 1),
                    difficulty="Easy",
                    priority=4
                )
            )

        # 5. Smart Geyser Countdown Timer Plug
        geyser_apps = [a for a in household_input.appliances if a.category == "Water Heating"]
        if geyser_apps and any(g.daily_hours >= 2.0 for g in geyser_apps):
            geyser_kwh_saved = round(sum(next(n.monthly_kwh for n in profile.appliances if n.id == g.id) * 0.35 for g in geyser_apps), 1)
            geyser_inr, _ = calculate_marginal_savings(profile.total_monthly_kwh, geyser_kwh_saved)
            plug_cost = 799.0 * len(geyser_apps)

            actions.append(
                ActionRecommendation(
                    id="ACT-T2-GEYSER-TIMER",
                    tier="Tier 2: Low-Cost",
                    title="16A Smart Countdown Timer Plug for Water Geyser",
                    category="Water Heating",
                    description=(
                        "Install a 16A smart Wi-Fi socket with an automated 25-minute countdown shutoff. "
                        "Completely eliminates all standing thermal heat losses and unattended heating cycles."
                    ),
                    action_steps=[
                        "Plug 16A smart socket between geyser plug and wall outlet.",
                        "Set automated routine: Turn ON 25 minutes before morning bath, auto-shutoff.",
                        "Avoid keeping geyser thermostat energized throughout morning hours."
                    ],
                    monthly_kwh_saved=geyser_kwh_saved,
                    monthly_inr_saved=geyser_inr,
                    upfront_cost_inr=plug_cost,
                    payback_period_months=round(plug_cost / geyser_inr if geyser_inr > 0 else 1.0, 1),
                    co2_saved_kg_month=round(geyser_kwh_saved * INDIA_GRID_EMISSION_FACTOR, 1),
                    difficulty="Easy",
                    priority=5
                )
            )

        # ---------------------------------------------------------
        # TIER 3: STRATEGIC CAPITAL UPGRADES & SOLAR
        # ---------------------------------------------------------

        # 6. BLDC Ceiling Fan Retrofit
        legacy_fans = [a for a in household_input.appliances if "Fan" in a.name and a.rated_watts >= 65.0]
        if legacy_fans:
            fan_app = legacy_fans[0]
            count_to_retrofit = min(fan_app.count, 3 if is_tenant or user_budget < 25000 else fan_app.count)
            # 75W to 28W saving = 47W per fan
            fan_kwh_saved = round((count_to_retrofit * 47.0 * fan_app.daily_hours * 30.5) / 1000.0, 1)
            fan_inr, _ = calculate_marginal_savings(profile.total_monthly_kwh, fan_kwh_saved)
            fan_cost = 2400.0 * count_to_retrofit

            # If user budget allows fan retrofit
            if fan_cost <= user_budget:
                actions.append(
                    ActionRecommendation(
                        id="ACT-T3-BLDC-FANS",
                        tier="Tier 3: Strategic/Solar",
                        title=f"Retrofit {count_to_retrofit}x Legacy Fans with 5-Star 28W BLDC Fans",
                        category="Miscellaneous",
                        description=(
                            f"Replace {count_to_retrofit} conventional 75W induction ceiling fans with high-efficiency "
                            f"Brushless DC (BLDC) motor fans consuming only 28W at full speed with RF remote control."
                        ),
                        action_steps=[
                            "Select BEE 5-Star rated 28W BLDC ceiling fan models.",
                            "Replace high-runtime living room and primary bedroom ceiling fans first.",
                            "Reduces fan power consumption by over 62% without losing air delivery."
                        ],
                        monthly_kwh_saved=fan_kwh_saved,
                        monthly_inr_saved=fan_inr,
                        upfront_cost_inr=fan_cost,
                        payback_period_months=round(fan_cost / fan_inr if fan_inr > 0 else 1.0, 1),
                        co2_saved_kg_month=round(fan_kwh_saved * INDIA_GRID_EMISSION_FACTOR, 1),
                        difficulty="Moderate",
                        priority=6
                    )
                )

        # 7. Inverter 5-Star AC Upgrade (Capital Investment)
        inefficient_acs = [a for a in household_input.appliances if a.category == "HVAC/Cooling" and a.star_rating <= 2]
        if inefficient_acs:
            ac_upgrade = inefficient_acs[0]
            norm_ac = next(n for n in profile.appliances if n.id == ac_upgrade.id)
            ac_kwh_saved = round(norm_ac.monthly_kwh * 0.40, 1)  # 40% reduction from old 2-star to 5-star inverter
            ac_inr, _ = calculate_marginal_savings(profile.total_monthly_kwh, ac_kwh_saved)
            ac_upgrade_cost = 38500.0

            # Only propose as active action if user is NOT a tenant AND budget is high enough OR on Round 1
            if not is_tenant and (user_budget >= ac_upgrade_cost or round_number == 1):
                actions.append(
                    ActionRecommendation(
                        id="ACT-T3-AC-UPGRADE",
                        tier="Tier 3: Strategic/Solar",
                        title=f"Upgrade Obsolete AC to 5-Star Inverter Model ({ac_upgrade.name})",
                        category="HVAC/Cooling",
                        description=(
                            f"Replace {ac_upgrade.age_years:.0f}-year-old non-inverter unit with a modern 5-Star Inverter AC "
                            f"(ISEER > 5.2). Variable-speed compressor automatically modulates cooling to match heat load."
                        ),
                        action_steps=[
                            "Select 1.5T 5-Star Inverter split AC with high ISEER rating.",
                            "Avail old AC appliance exchange bonus (~₹3,000-4,000 discount).",
                            "Expect ~40% direct drop in AC power consumption."
                        ],
                        monthly_kwh_saved=ac_kwh_saved,
                        monthly_inr_saved=ac_kwh_saved * 14.50,
                        upfront_cost_inr=ac_upgrade_cost,
                        payback_period_months=round(ac_upgrade_cost / ac_inr if ac_inr > 0 else 36.0, 1),
                        co2_saved_kg_month=round(ac_kwh_saved * INDIA_GRID_EMISSION_FACTOR, 1),
                        difficulty="Complex",
                        priority=7
                    )
                )

        # ---------------------------------------------------------
        # ROOFTOP SOLAR FEASIBILITY ANALYSIS (Pune / PM Surya Ghar)
        # ---------------------------------------------------------
        solar_feasibility = self._calculate_solar_feasibility(profile, forecast, household_input)

        # ---------------------------------------------------------
        # DELIBERATION ADJUSTMENTS (IF REVISING AFTER CRITIC FEEDBACK)
        # ---------------------------------------------------------
        if is_revision and critic_feedback:
            # Filter or modify rejected actions
            filtered_actions: List[ActionRecommendation] = []
            current_capex = 0.0

            for act in actions:
                if act.id in critic_feedback.rejected_action_ids:
                    continue  # Drop rejected action

                # Ensure cumulative CapEx stays strictly within user budget limit
                if (current_capex + act.upfront_cost_inr) > user_budget and act.tier == "Tier 3: Strategic/Solar":
                    act.is_critic_approved = False
                    act.critique_notes = f"Relegated to long-term roadmap: exceeds remaining CapEx envelope of ₹{user_budget - current_capex:,.0f}."
                    continue

                current_capex += act.upfront_cost_inr
                filtered_actions.append(act)

            actions = filtered_actions

        # Agent Reasoning Log
        total_kwh_saved = sum(a.monthly_kwh_saved for a in actions)
        total_inr_saved = sum(a.monthly_inr_saved for a in actions)
        total_capex = sum(a.upfront_cost_inr for a in actions)

        thought = self.llm.generate_agent_thought(
            agent_role=self.name,
            task_context=f"Strategy formulation round {round_number}",
            data_payload={
                "round": round_number,
                "actions_count": len(actions),
                "total_kwh_saved": total_kwh_saved,
                "total_inr_saved": total_inr_saved,
                "total_capex": total_capex,
                "budget": user_budget,
                "is_tenant": is_tenant
            }
        )

        logs.append(
            AgentLog(
                agent_name=self.name,
                phase=f"Strategy Synthesis Round {round_number} Complete",
                thought=thought,
                status="success",
                metadata={
                    "actions_count": len(actions),
                    "total_monthly_kwh_saved": round(total_kwh_saved, 1),
                    "total_monthly_inr_saved": round(total_inr_saved, 2),
                    "total_upfront_capex_inr": round(total_capex, 2)
                }
            )
        )

        return actions, solar_feasibility, logs

    def _calculate_solar_feasibility(
        self,
        profile: HouseholdProfile,
        forecast: ForecastReport,
        household_input: HouseholdInput
    ) -> SolarFeasibility:
        """
        Rooftop Solar PV sizing and financial ROI model for Pune, Maharashtra.
        Incorporates PM Surya Ghar: Muft Bijli Yojana national subsidy structure.
        """
        is_tenant = household_input.constraints.is_tenant
        monthly_kwh = profile.total_monthly_kwh

        # In Pune, average solar yield is ~125 kWh per kWp installed per month
        # Size system to offset ~80% of consumption
        target_kwh = monthly_kwh * 0.85
        ideal_kwp = target_kwh / 125.0

        # Practical residential increments (1kWp, 2kWp, 3kWp, 4kWp, 5kWp)
        recommended_kwp = max(1.0, min(10.0, round(ideal_kwp)))

        # Solar PV requirements
        roof_area_sqft = recommended_kwp * 100.0  # ~100 sqft per kWp of monocrystalline panels
        monthly_generation = recommended_kwp * 125.0

        # Benchmark capital costs (INR ~65,000 / kWp)
        gross_cost = recommended_kwp * 65000.0

        # PM Surya Ghar Central Financial Assistance (Subsidy)
        # 1 kW: ₹30,000, 2 kW: ₹60,000, 3 kW+: ₹78,000
        if recommended_kwp <= 1.0:
            subsidy = 30000.0
        elif recommended_kwp <= 2.0:
            subsidy = 60000.0
        else:
            subsidy = 78000.0

        net_investment = max(0.0, gross_cost - subsidy)

        # Monthly bill savings (net metering at high slab tariff ~₹14.0/kWh average)
        monthly_savings = min(
            forecast.bill_breakdown.gross_monthly_bill_inr * 0.85,
            monthly_generation * 13.50
        )
        annual_savings = monthly_savings * 12.0

        simple_payback_years = (net_investment / annual_savings) if annual_savings > 0 else 0.0
        co2_offset_tonnes = (monthly_generation * 12.0 * INDIA_GRID_EMISSION_FACTOR) / 1000.0

        tenant_disclaimer = None
        if is_tenant:
            tenant_disclaimer = (
                "TENANT NOTICE: Rooftop solar requires structural roof rights and building society NOC. "
                "Presented as an advisory model for landlord discussion rather than direct tenant deployment."
            )

        notes = [
            f"Sized at {recommended_kwp:.1f} kWp to offset ~{min(100.0, (monthly_generation / monthly_kwh) * 100.0):.0f}% of grid imports.",
            f"PM Surya Ghar subsidy lowers net CapEx by ₹{subsidy:,.0f} from ₹{gross_cost:,.0f} to ₹{net_investment:,.0f}.",
            f"Simple investment payback period: {simple_payback_years:.1f} years with a 25-year panel performance warranty.",
            f"Avoids {co2_offset_tonnes:.1f} metric tonnes of carbon emissions annually."
        ]

        return SolarFeasibility(
            is_viable=not is_tenant and household_input.constraints.solar_interest,
            recommended_kwp=recommended_kwp,
            roof_area_sqft_required=roof_area_sqft,
            monthly_solar_generation_kwh=round(monthly_generation, 1),
            gross_system_cost_inr=round(gross_cost, 2),
            pm_surya_ghar_subsidy_inr=round(subsidy, 2),
            net_investment_inr=round(net_investment, 2),
            monthly_bill_savings_inr=round(monthly_savings, 2),
            annual_savings_inr=round(annual_savings, 2),
            simple_payback_years=round(simple_payback_years, 1),
            co2_offset_tonnes_year=round(co2_offset_tonnes, 2),
            tenant_disclaimer=tenant_disclaimer,
            notes=notes
        )
