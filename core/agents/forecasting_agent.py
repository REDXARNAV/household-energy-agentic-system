"""
Agent 2: Forecasting & Anomaly Detection Agent
Analyzes energy usage patterns to predict monthly consumption (kWh) and costs
under MSEDCL slab tariffs, simulates 24-hour load curves, and identifies
inefficient appliance anomalies and peak-hour spikes using algorithmic reasoning.
"""

from typing import List, Tuple
from core.models import (
    HouseholdProfile,
    HouseholdInput,
    ForecastReport,
    HourlyLoadPoint,
    AnomalyItem,
    AnomalyReport,
    AgentLog
)
from core.tariffs import calculate_msedcl_bill
from core.llm_engine import default_llm_engine


INDIA_GRID_EMISSION_FACTOR = 0.82  # kg CO2 per kWh


class ForecastingAgent:
    """
    Forecasting & Anomaly Detection Agent.
    Predicts load profiles, builds 24-hour demand curves, and diagnoses energy anomalies.
    """

    def __init__(self, llm_engine=None):
        self.name = "Forecasting & Anomaly Detection Agent"
        self.llm = llm_engine or default_llm_engine

    def execute(
        self,
        profile: HouseholdProfile,
        household_input: HouseholdInput
    ) -> Tuple[ForecastReport, List[AgentLog]]:
        logs: List[AgentLog] = []

        logs.append(
            AgentLog(
                agent_name=self.name,
                phase="Forecasting & Tariff Computation",
                thought=f"Calculating monthly demand forecast for {profile.total_monthly_kwh} kWh. "
                        f"Applying MSEDCL LT-I domestic telescopic tariff engine for Pune jurisdiction.",
                status="thinking",
                metadata={"total_monthly_kwh": profile.total_monthly_kwh}
            )
        )

        # 1. Total Peak Hour Consumption Extraction
        total_peak_kwh_month = sum(app.peak_kwh for app in profile.appliances)
        total_offpeak_kwh_month = profile.total_monthly_kwh * 0.28  # Estimated base night consumption

        # 2. Tariff & Bill Breakdown
        bill_breakdown = calculate_msedcl_bill(
            total_kwh=profile.total_monthly_kwh,
            peak_kwh=total_peak_kwh_month,
            offpeak_kwh=total_offpeak_kwh_month,
            connected_load_kw=profile.total_connected_load_kw
        )

        # 3. Environmental Impact
        co2_emissions_kg = profile.total_monthly_kwh * INDIA_GRID_EMISSION_FACTOR

        # 4. 24-Hour Load Curve Simulation
        hourly_curve = self._simulate_24h_load_curve(profile, household_input)

        # 5. Algorithmic Anomaly Detection
        anomaly_report = self._detect_anomalies(profile, household_input, bill_breakdown.effective_rate_per_kwh)

        cooling_multiplier = 35.0 if household_input.season.lower() == "summer" else (10.0 if household_input.season.lower() == "monsoon" else -40.0)

        forecast = ForecastReport(
            predicted_monthly_kwh=profile.total_monthly_kwh,
            bill_breakdown=bill_breakdown,
            hourly_load_curve=hourly_curve,
            co2_emissions_kg_month=round(co2_emissions_kg, 1),
            daily_average_kwh=profile.total_daily_kwh,
            cooling_season_surcharge_pct=cooling_multiplier,
            anomaly_report=anomaly_report
        )

        thought = self.llm.generate_agent_thought(
            agent_role=self.name,
            task_context=f"Forecasting & Anomaly detection for {profile.name}",
            data_payload={
                "monthly_kwh": forecast.predicted_monthly_kwh,
                "monthly_bill": bill_breakdown.gross_monthly_bill_inr,
                "anomalies_count": anomaly_report.total_anomalies_detected,
                "excess_kwh": anomaly_report.total_excess_kwh_month,
                "loss_inr": anomaly_report.total_monthly_financial_loss_inr
            }
        )

        logs.append(
            AgentLog(
                agent_name=self.name,
                phase="Anomaly Diagnosis Complete",
                thought=thought,
                status="success" if anomaly_report.total_anomalies_detected == 0 else "warning",
                metadata={
                    "gross_monthly_bill_inr": bill_breakdown.gross_monthly_bill_inr,
                    "anomalies_flagged": anomaly_report.total_anomalies_detected,
                    "excess_wasted_kwh": anomaly_report.total_excess_kwh_month,
                    "monthly_leakage_inr": anomaly_report.total_monthly_financial_loss_inr
                }
            )
        )

        return forecast, logs

    def _simulate_24h_load_curve(
        self,
        profile: HouseholdProfile,
        household_input: HouseholdInput
    ) -> List[HourlyLoadPoint]:
        """
        Synthesizes a realistic 24-hour appliance load profile curve (kW).
        """
        hourly_points: List[HourlyLoadPoint] = []
        base_vampire_kw = (profile.vampire_load_kwh_month / 30.5 / 24.0)

        # Baseline appliance categorization
        cooling_apps = [a for a in household_input.appliances if a.category == "HVAC/Cooling"]
        heating_apps = [a for a in household_input.appliances if a.category == "Water Heating"]
        ev_apps = [a for a in household_input.appliances if a.category == "EV Charging"]
        office_apps = [a for a in household_input.appliances if a.category == "Home Office/IT"]

        for h in range(24):
            is_peak = 18 <= h <= 21  # 6 PM to 10 PM peak window
            hour_str = f"{h:02d}:00"

            # Base continuous load (refrigerator compressor cycling + standby phantom)
            base_kw = base_vampire_kw + 0.12

            # Cooling load model (peaks in mid-afternoon 14-16h and night 22-04h)
            cooling_kw = 0.0
            for app in cooling_apps:
                total_watts = app.rated_watts * app.count
                if 22 <= h or h <= 5:  # Night bedroom cooling
                    cooling_kw += (total_watts * 0.70) / 1000.0
                elif 13 <= h <= 17:    # Afternoon heat
                    cooling_kw += (total_watts * 0.50) / 1000.0
                elif 18 <= h <= 21:    # Evening living area
                    cooling_kw += (total_watts * 0.60) / 1000.0

            # Appliance load model
            app_kw = 0.0

            # Morning geysers (06:00 - 09:00)
            if 6 <= h <= 9:
                for app in heating_apps:
                    app_kw += (app.rated_watts * app.count * 0.65) / 1000.0

            # Daytime WFH office (09:00 - 18:00)
            if 9 <= h <= 18:
                for app in office_apps:
                    app_kw += (app.rated_watts * app.count * 0.80) / 1000.0

            # Evening high load & EV charging (18:00 - 22:00)
            if 18 <= h <= 22:
                for app in ev_apps:
                    if app.peak_hours_usage > 0:
                        app_kw += (app.rated_watts * app.count * 0.85) / 1000.0
                # Evening lights & entertainment
                app_kw += 0.45

            total_kw = base_kw + cooling_kw + app_kw

            hourly_points.append(
                HourlyLoadPoint(
                    hour=h,
                    hour_label=hour_str,
                    base_load_kw=round(base_kw, 2),
                    cooling_kw=round(cooling_kw, 2),
                    appliance_kw=round(app_kw, 2),
                    total_kw=round(total_kw, 2),
                    is_peak_hour=is_peak
                )
            )

        return hourly_points

    def _detect_anomalies(
        self,
        profile: HouseholdProfile,
        household_input: HouseholdInput,
        effective_rate: float
    ) -> AnomalyReport:
        """
        Algorithmic rule and heuristic anomaly detection engine.
        """
        anomalies: List[AnomalyItem] = []
        top_marginal_rate = 16.64  # Top slab rate for financial leakage quantification

        # 1. HVAC Inefficiency / Thermal Degradation Anomaly
        for app in household_input.appliances:
            if app.category == "HVAC/Cooling":
                matching_norm = next((n for n in profile.appliances if n.id == app.id), None)
                if not matching_norm:
                    continue

                # Flag if: unserviced OR age > 4 with low star rating OR excess consumption > 60 kWh/month
                if not app.is_serviced_regularly or app.star_rating <= 2 or matching_norm.excess_kwh_month > 50.0:
                    excess_wasted = matching_norm.excess_kwh_month
                    financial_loss = excess_wasted * top_marginal_rate
                    anomalies.append(
                        AnomalyItem(
                            id=f"ANOM-HVAC-{app.id}",
                            appliance_id=app.id,
                            appliance_name=app.name,
                            category="HVAC/Cooling",
                            severity="HIGH" if excess_wasted > 80.0 else "MEDIUM",
                            title=f"Excessive AC Power Draw & Thermal Inefficiency ({app.name})",
                            description=(
                                f"Unit is consuming {matching_norm.monthly_kwh:.1f} kWh/month vs standard baseline "
                                f"of {matching_norm.benchmark_kwh_month:.1f} kWh/month. "
                                f"{'Unit has missed periodic maintenance servicing.' if not app.is_serviced_regularly else ''} "
                                f"{'Operating on obsolete low star-rating compressor.' if app.star_rating <= 2 else ''}"
                            ),
                            root_cause=(
                                "Fouled condenser/evaporator coils, sub-optimal refrigerant charge, and non-inverter "
                                "fixed-speed compressor cycling inefficiency."
                            ),
                            current_actual_kwh_month=matching_norm.monthly_kwh,
                            baseline_expected_kwh_month=matching_norm.benchmark_kwh_month,
                            excess_wasted_kwh_month=round(excess_wasted, 1),
                            monthly_financial_loss_inr=round(financial_loss, 2),
                            urgency_recommendation="Schedule AC deep chemical coil cleaning and thermostat recalibration."
                        )
                    )

        # 2. Water Heater Overrun / Extended Thermostat Cycling Anomaly
        for app in household_input.appliances:
            if app.category == "Water Heating":
                matching_norm = next((n for n in profile.appliances if n.id == app.id), None)
                if not matching_norm:
                    continue

                if app.daily_hours >= 3.0 or not app.is_serviced_regularly:
                    excess_wasted = matching_norm.monthly_kwh * 0.35  # ~35% wasted through thermal standing loss
                    financial_loss = excess_wasted * top_marginal_rate
                    anomalies.append(
                        AnomalyItem(
                            id=f"ANOM-GEYSER-{app.id}",
                            appliance_id=app.id,
                            appliance_name=app.name,
                            category="Water Heating",
                            severity="HIGH" if app.daily_hours >= 3.5 else "MEDIUM",
                            title=f"Geyser Standing Loss & Extended Runtime ({app.name})",
                            description=(
                                f"Storage geyser operates for {app.daily_hours} hours/day. "
                                f"Storage heaters suffer heavy thermal standing losses when left ON continuously."
                            ),
                            root_cause="Absence of automatic countdown timer; severe mineral scale deposition on heating element.",
                            current_actual_kwh_month=matching_norm.monthly_kwh,
                            baseline_expected_kwh_month=round(matching_norm.monthly_kwh - excess_wasted, 1),
                            excess_wasted_kwh_month=round(excess_wasted, 1),
                            monthly_financial_loss_inr=round(financial_loss, 2),
                            urgency_recommendation="Install 25-minute smart countdown timer switch and descaling service."
                        )
                    )

        # 3. Peak-Hour Coincidence Spike Anomaly (EV charging or heavy motor in peak window)
        peak_heavy_apps = [
            a for a in household_input.appliances
            if a.peak_hours_usage >= 1.5 and a.rated_watts >= 1200.0
        ]
        peak_coincidence = len(peak_heavy_apps) >= 2

        for app in peak_heavy_apps:
            if app.category in ["EV Charging", "Heavy Motor/Pumps", "Kitchen/Cooking"]:
                matching_norm = next((n for n in profile.appliances if n.id == app.id), None)
                wasted_kwh_due_to_surcharge = (app.rated_watts * app.peak_hours_usage * 30.5) / 1000.0
                surcharge_loss = wasted_kwh_due_to_surcharge * 1.10  # Peak ToD surcharge differential
                anomalies.append(
                    AnomalyItem(
                        id=f"ANOM-PEAK-{app.id}",
                        appliance_id=app.id,
                        appliance_name=app.name,
                        category=app.category,
                        severity="HIGH" if app.category == "EV Charging" else "MEDIUM",
                        title=f"Severe Peak-Grid Window Surcharge ({app.name})",
                        description=(
                            f"{app.name} is scheduled during peak grid window (18:00 - 22:00) for {app.peak_hours_usage} hrs/day, "
                            f"incurring peak ToD tariff penalties and maximizing household Maximum Demand Indicator (MDI)."
                        ),
                        root_cause="Unmanaged charging/pumping during peak grid hours instead of off-peak night/solar hours.",
                        current_actual_kwh_month=round(wasted_kwh_due_to_surcharge, 1),
                        baseline_expected_kwh_month=0.0,
                        excess_wasted_kwh_month=round(wasted_kwh_due_to_surcharge * 0.2, 1),
                        monthly_financial_loss_inr=round(surcharge_loss, 2),
                        urgency_recommendation="Shift operation to off-peak night slot (post 22:00) or midday solar hours."
                    )
                )

        # 4. Phantom / Vampire Load Bleed Anomaly
        phantom_severity = "NORMAL"
        if profile.vampire_load_percentage >= 12.0:
            phantom_severity = "CRITICAL"
        elif profile.vampire_load_percentage >= 7.0:
            phantom_severity = "ELEVATED"

        if phantom_severity in ["ELEVATED", "CRITICAL"]:
            excess_phantom = profile.vampire_load_kwh_month * 0.70  # 70% easily preventable
            anomalies.append(
                AnomalyItem(
                    id="ANOM-VAMPIRE-STANDBY",
                    appliance_id="all-standby",
                    appliance_name="Aggregated Standby Devices",
                    category="Miscellaneous",
                    severity="HIGH" if phantom_severity == "CRITICAL" else "MEDIUM",
                    title="Vampire Power & Phantom Load Leakage",
                    description=(
                        f"Standby consumption accounts for {profile.vampire_load_percentage}% of total monthly load "
                        f"({profile.vampire_load_kwh_month:.1f} kWh/month)."
                    ),
                    root_cause="Entertainment systems, chargers, set-top boxes, and microwave displays left powered 24/7.",
                    current_actual_kwh_month=profile.vampire_load_kwh_month,
                    baseline_expected_kwh_month=round(profile.vampire_load_kwh_month * 0.3, 1),
                    excess_wasted_kwh_month=round(excess_phantom, 1),
                    monthly_financial_loss_inr=round(excess_phantom * top_marginal_rate, 2),
                    urgency_recommendation="Deploy master switch power strips with auto-sleep cutoff."
                )
            )

        # 5. Legacy Ceiling Fan Inefficiency Anomaly
        fan_apps = [a for a in household_input.appliances if "Fan" in a.name and a.rated_watts >= 65.0 and a.daily_hours >= 10.0]
        if fan_apps:
            total_fan_wasted_kwh = sum(
                (f.count * (f.rated_watts - 28.0) * f.daily_hours * 30.5) / 1000.0
                for f in fan_apps
            )
            if total_fan_wasted_kwh > 25.0:
                anomalies.append(
                    AnomalyItem(
                        id="ANOM-FANS-LEGACY",
                        appliance_id=fan_apps[0].id,
                        appliance_name="Conventional Induction Ceiling Fans",
                        category="Miscellaneous",
                        severity="LOW",
                        title="Sub-optimal Motor Efficiency (75W Induction vs 28W BLDC)",
                        description=(
                            f"Multiple legacy 75W induction fans running {fan_apps[0].daily_hours} hrs/day. "
                            f"Wasting {total_fan_wasted_kwh:.1f} kWh/month compared to modern 5-star BLDC fans."
                        ),
                        root_cause="High rotor resistance and heat losses in traditional AC induction motors.",
                        current_actual_kwh_month=round(total_fan_wasted_kwh * 1.5, 1),
                        baseline_expected_kwh_month=round(total_fan_wasted_kwh * 0.5, 1),
                        excess_wasted_kwh_month=round(total_fan_wasted_kwh, 1),
                        monthly_financial_loss_inr=round(total_fan_wasted_kwh * top_marginal_rate, 2),
                        urgency_recommendation="Phase in 28W BLDC ceiling fans."
                    )
                )

        total_excess_kwh = sum(a.excess_wasted_kwh_month for a in anomalies)
        total_financial_loss = sum(a.monthly_financial_loss_inr for a in anomalies)
        critical_count = sum(1 for a in anomalies if a.severity == "HIGH")

        return AnomalyReport(
            total_anomalies_detected=len(anomalies),
            critical_anomalies_count=critical_count,
            total_excess_kwh_month=round(total_excess_kwh, 1),
            total_monthly_financial_loss_inr=round(total_financial_loss, 2),
            annual_potential_loss_inr=round(total_financial_loss * 12.0, 2),
            anomalies=anomalies,
            peak_coincidence_flag=peak_coincidence,
            phantom_leak_severity=phantom_severity
        )
