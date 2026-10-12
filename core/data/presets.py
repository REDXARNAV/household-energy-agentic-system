"""
Pre-configured realistic household profiles for testing and demonstration.
Represents diverse urban living scenarios in Pune, Maharashtra.
"""

from typing import List
from core.models import HouseholdInput, ApplianceInput, HouseholdConstraints


def get_preset_households() -> List[HouseholdInput]:
    return [
        HouseholdInput(
            household_id="HH-PUNE-3BHK-TECH",
            name="Pune 3BHK Tech Family (High Consumption & Inefficient AC)",
            city="Pune (Kothrud/Baner)",
            property_type="Apartment",
            occupants_count=4,
            square_feet=1450.0,
            season="summer",
            baseline_monthly_bill_inr=8400.0,
            constraints=HouseholdConstraints(
                capital_budget_inr=35000.0,
                is_tenant=False,
                min_cooling_temp_c=24.0,
                wfh_occupants=2,
                max_lifestyle_disruption_tolerance="medium",
                solar_interest=True
            ),
            appliances=[
                ApplianceInput(
                    id="app-1",
                    name="Master Bedroom 1.5T AC (Old 2-Star)",
                    category="HVAC/Cooling",
                    rated_watts=1650.0,
                    count=1,
                    daily_hours=9.5,
                    star_rating=2,
                    is_inverter=False,
                    peak_hours_usage=3.5,
                    standby_hours=14.5,
                    standby_watts=12.0,
                    age_years=6.0,
                    is_serviced_regularly=False  # Clogged coils & refrigerant loss anomaly
                ),
                ApplianceInput(
                    id="app-2",
                    name="Living Room 1.5T Split AC (3-Star)",
                    category="HVAC/Cooling",
                    rated_watts=1450.0,
                    count=1,
                    daily_hours=5.0,
                    star_rating=3,
                    is_inverter=True,
                    peak_hours_usage=2.0,
                    standby_hours=19.0,
                    standby_watts=8.0,
                    age_years=2.0,
                    is_serviced_regularly=True
                ),
                ApplianceInput(
                    id="app-3",
                    name="Bathroom 1 Storage Geyser 25L",
                    category="Water Heating",
                    rated_watts=2000.0,
                    count=1,
                    daily_hours=3.5,  # Left on continuously during mornings (anomaly)
                    star_rating=2,
                    is_inverter=False,
                    peak_hours_usage=1.0,
                    standby_hours=20.5,
                    standby_watts=15.0,
                    age_years=4.0,
                    is_serviced_regularly=False
                ),
                ApplianceInput(
                    id="app-4",
                    name="Double Door Refrigerator 320L",
                    category="Refrigeration",
                    rated_watts=220.0,
                    count=1,
                    daily_hours=24.0,
                    star_rating=3,
                    is_inverter=False,
                    peak_hours_usage=4.0,
                    standby_hours=0.0,
                    standby_watts=0.0,
                    age_years=7.0,
                    is_serviced_regularly=False  # Gasket wear anomaly
                ),
                ApplianceInput(
                    id="app-5",
                    name="WFH Dual Laptop & Monitor Setup",
                    category="Home Office/IT",
                    rated_watts=280.0,
                    count=2,
                    daily_hours=9.0,
                    star_rating=4,
                    is_inverter=False,
                    peak_hours_usage=1.5,
                    standby_hours=15.0,
                    standby_watts=18.0,
                    age_years=1.5,
                    is_serviced_regularly=True
                ),
                ApplianceInput(
                    id="app-6",
                    name="Home Entertainment & Gaming Console",
                    category="Entertainment",
                    rated_watts=350.0,
                    count=1,
                    daily_hours=3.0,
                    star_rating=3,
                    is_inverter=False,
                    peak_hours_usage=2.5,
                    standby_hours=21.0,
                    standby_watts=28.0,  # High phantom load
                    age_years=2.0,
                    is_serviced_regularly=True
                ),
                ApplianceInput(
                    id="app-7",
                    name="Electric Two-Wheeler (EV) Fast Charger",
                    category="EV Charging",
                    rated_watts=1500.0,
                    count=1,
                    daily_hours=3.0,
                    star_rating=4,
                    is_inverter=False,
                    peak_hours_usage=3.0,  # Charged directly during 19:00 - 22:00 peak grid tariff!
                    standby_hours=21.0,
                    standby_watts=6.0,
                    age_years=1.0,
                    is_serviced_regularly=True
                ),
                ApplianceInput(
                    id="app-8",
                    name="Ceiling Fans (Conventional 75W)",
                    category="Miscellaneous",
                    rated_watts=75.0,
                    count=4,
                    daily_hours=14.0,
                    star_rating=2,
                    is_inverter=False,
                    peak_hours_usage=4.0,
                    standby_hours=0.0,
                    standby_watts=0.0,
                    age_years=5.0,
                    is_serviced_regularly=True
                ),
                ApplianceInput(
                    id="app-9",
                    name="Apartment Lighting (CFL & LED Mix)",
                    category="Lighting",
                    rated_watts=28.0,
                    count=10,
                    daily_hours=6.0,
                    star_rating=3,
                    is_inverter=False,
                    peak_hours_usage=4.0,
                    standby_hours=0.0,
                    standby_watts=0.0,
                    age_years=3.0,
                    is_serviced_regularly=True
                )
            ]
        ),
        HouseholdInput(
            household_id="HH-PUNE-2BHK-RENTER",
            name="2BHK Hinjewadi IT Tenants (Strict Renter Budget Limit)",
            city="Pune (Hinjewadi Phase 1)",
            property_type="Apartment",
            occupants_count=2,
            square_feet=920.0,
            season="summer",
            baseline_monthly_bill_inr=4200.0,
            constraints=HouseholdConstraints(
                capital_budget_inr=5000.0,  # Very strict budget limit (₹5,000)
                is_tenant=True,             # Tenant: Critic MUST reject rooftop solar & drilling!
                min_cooling_temp_c=23.0,
                wfh_occupants=2,
                max_lifestyle_disruption_tolerance="high",
                solar_interest=False
            ),
            appliances=[
                ApplianceInput(
                    id="app-r1",
                    name="1.5T 3-Star AC Bed Room",
                    category="HVAC/Cooling",
                    rated_watts=1480.0,
                    count=1,
                    daily_hours=8.0,
                    star_rating=3,
                    is_inverter=False,
                    peak_hours_usage=3.0,
                    standby_hours=16.0,
                    standby_watts=9.0,
                    age_years=3.0,
                    is_serviced_regularly=False  # Needs servicing
                ),
                ApplianceInput(
                    id="app-r2",
                    name="Instant Water Heater 3kW",
                    category="Water Heating",
                    rated_watts=3000.0,
                    count=1,
                    daily_hours=1.2,
                    star_rating=4,
                    is_inverter=False,
                    peak_hours_usage=0.4,
                    standby_hours=22.8,
                    standby_watts=4.0,
                    age_years=2.0,
                    is_serviced_regularly=True
                ),
                ApplianceInput(
                    id="app-r3",
                    name="Frost Free Refrigerator 240L",
                    category="Refrigeration",
                    rated_watts=175.0,
                    count=1,
                    daily_hours=24.0,
                    star_rating=3,
                    is_inverter=True,
                    peak_hours_usage=4.0,
                    standby_hours=0.0,
                    standby_watts=0.0,
                    age_years=2.0,
                    is_serviced_regularly=True
                ),
                ApplianceInput(
                    id="app-r4",
                    name="WFH Workstations (2x)",
                    category="Home Office/IT",
                    rated_watts=220.0,
                    count=2,
                    daily_hours=10.0,
                    star_rating=4,
                    is_inverter=False,
                    peak_hours_usage=2.0,
                    standby_hours=14.0,
                    standby_watts=16.0,
                    age_years=1.0,
                    is_serviced_regularly=True
                ),
                ApplianceInput(
                    id="app-r5",
                    name="Microwave & Induction Cooktop",
                    category="Kitchen/Cooking",
                    rated_watts=1400.0,
                    count=1,
                    daily_hours=1.0,
                    star_rating=3,
                    is_inverter=False,
                    peak_hours_usage=0.8,
                    standby_hours=23.0,
                    standby_watts=8.0,
                    age_years=2.0,
                    is_serviced_regularly=True
                ),
                ApplianceInput(
                    id="app-r6",
                    name="Ceiling Fans 75W",
                    category="Miscellaneous",
                    rated_watts=75.0,
                    count=3,
                    daily_hours=12.0,
                    star_rating=2,
                    is_inverter=False,
                    peak_hours_usage=4.0,
                    standby_hours=0.0,
                    standby_watts=0.0,
                    age_years=4.0,
                    is_serviced_regularly=True
                )
            ]
        ),
        HouseholdInput(
            household_id="HH-PUNE-VILLA-SOLAR",
            name="Kothrud 4BHK Luxury Villa (High Load & Prime Solar Candidate)",
            city="Pune (Kothrud DP Road)",
            property_type="Independent Villa",
            occupants_count=5,
            square_feet=2800.0,
            season="summer",
            baseline_monthly_bill_inr=14600.0,
            constraints=HouseholdConstraints(
                capital_budget_inr=220000.0,  # High budget, ideal for rooftop solar
                is_tenant=False,              # Independent bungalow owner with full roof rights
                min_cooling_temp_c=22.0,
                wfh_occupants=3,
                max_lifestyle_disruption_tolerance="medium",
                solar_interest=True
            ),
            appliances=[
                ApplianceInput(
                    id="app-v1",
                    name="Master Bedroom 2.0T AC (5-Star Inverter)",
                    category="HVAC/Cooling",
                    rated_watts=1850.0,
                    count=1,
                    daily_hours=10.0,
                    star_rating=5,
                    is_inverter=True,
                    peak_hours_usage=3.5,
                    standby_hours=14.0,
                    standby_watts=8.0,
                    age_years=1.0,
                    is_serviced_regularly=True
                ),
                ApplianceInput(
                    id="app-v2",
                    name="Guest Bedrooms 1.5T ACs (2-Star)",
                    category="HVAC/Cooling",
                    rated_watts=1550.0,
                    count=2,
                    daily_hours=7.0,
                    star_rating=2,
                    is_inverter=False,
                    peak_hours_usage=3.0,
                    standby_hours=17.0,
                    standby_watts=20.0,
                    age_years=5.0,
                    is_serviced_regularly=False  # Inefficient AC units
                ),
                ApplianceInput(
                    id="app-v3",
                    name="Central Storage Geysers 35L",
                    category="Water Heating",
                    rated_watts=2500.0,
                    count=2,
                    daily_hours=2.5,
                    star_rating=3,
                    is_inverter=False,
                    peak_hours_usage=1.0,
                    standby_hours=21.5,
                    standby_watts=22.0,
                    age_years=3.0,
                    is_serviced_regularly=True
                ),
                ApplianceInput(
                    id="app-v4",
                    name="Side-by-Side Refrigerator 580L",
                    category="Refrigeration",
                    rated_watts=320.0,
                    count=1,
                    daily_hours=24.0,
                    star_rating=4,
                    is_inverter=True,
                    peak_hours_usage=4.0,
                    standby_hours=0.0,
                    standby_watts=0.0,
                    age_years=2.0,
                    is_serviced_regularly=True
                ),
                ApplianceInput(
                    id="app-v5",
                    name="Water Booster & Borewell Pump 1.5 HP",
                    category="Heavy Motor/Pumps",
                    rated_watts=1120.0,
                    count=1,
                    daily_hours=2.0,
                    star_rating=3,
                    is_inverter=False,
                    peak_hours_usage=1.0,
                    standby_hours=22.0,
                    standby_watts=5.0,
                    age_years=4.0,
                    is_serviced_regularly=True
                ),
                ApplianceInput(
                    id="app-v6",
                    name="Electric SUV 4-Wheeler Charger (7.2 kW)",
                    category="EV Charging",
                    rated_watts=7200.0,
                    count=1,
                    daily_hours=2.0,
                    star_rating=5,
                    is_inverter=False,
                    peak_hours_usage=2.0,  # Peak window 20:00 - 22:00
                    standby_hours=22.0,
                    standby_watts=10.0,
                    age_years=1.0,
                    is_serviced_regularly=True
                ),
                ApplianceInput(
                    id="app-v7",
                    name="Villa Ceiling Fans 75W",
                    category="Miscellaneous",
                    rated_watts=75.0,
                    count=8,
                    daily_hours=12.0,
                    star_rating=2,
                    is_inverter=False,
                    peak_hours_usage=4.0,
                    standby_hours=0.0,
                    standby_watts=0.0,
                    age_years=6.0,
                    is_serviced_regularly=True
                )
            ]
        )
    ]
