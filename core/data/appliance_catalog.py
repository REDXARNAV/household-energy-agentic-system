"""
Bureau of Energy Efficiency (BEE) and Indian Appliance Benchmarks.
Provides standard duty cycles, star-rating efficiency deratings,
and baseline energy expectations for residential appliances in Maharashtra.
"""

from typing import Dict, Any

# Star Rating Efficiency Multiplier (relative to standard 3-star baseline = 1.0)
STAR_RATING_EFFICIENCY_MAP = {
    1: 1.25,  # 25% higher power consumption than 3-star baseline
    2: 1.12,  # 12% higher power consumption
    3: 1.00,  # Standard baseline
    4: 0.88,  # 12% lower power consumption
    5: 0.76,  # 24% lower power consumption (high efficiency)
}

# Inverter Technology discount factor on average compressor load
INVERTER_EFFICIENCY_BONUS = 0.82  # ~18% lower average compressor power draw

# Annual degradation rate if not regularly serviced (condenser scaling, refrigerant loss, dust)
UNSERVICED_ANNUAL_DEGRADATION = 0.045  # 4.5% efficiency degradation per year unserviced
SERVICED_ANNUAL_DEGRADATION = 0.012    # 1.2% normal age degradation

# Seasonal weather impact multipliers on specific appliance categories for Pune climate
SEASONAL_WEATHER_FACTORS = {
    "summer": {
        "HVAC/Cooling": 1.35,        # 35% higher duty cycle due to 38°C ambient heat
        "Water Heating": 0.65,       # 35% lower water heating requirement
        "Refrigeration": 1.20,       # 20% higher compressor cycling
        "Lighting": 0.90,            # Longer natural daylight
        "Miscellaneous": 1.00
    },
    "monsoon": {
        "HVAC/Cooling": 1.05,        # High humidity increases latent heat load
        "Water Heating": 0.95,
        "Refrigeration": 1.05,
        "Lighting": 1.15,            # Overcast cloud cover
        "Miscellaneous": 1.00
    },
    "winter": {
        "HVAC/Cooling": 0.45,        # AC usage drops drastically
        "Water Heating": 1.55,       # 55% higher geyser heating runtimes (cold inlet water)
        "Refrigeration": 0.85,
        "Lighting": 1.10,            # Shorter days
        "Miscellaneous": 1.00
    }
}

# Benchmark daily kWh consumption for standard appliances under healthy conditions
CATEGORY_BENCHMARKS: Dict[str, Dict[str, Any]] = {
    "1.5T Split AC": {
        "standard_rated_watts": 1450,
        "healthy_kwh_per_hour": 0.95,
        "max_acceptable_kwh_per_hour": 1.45,
        "critical_kwh_per_hour": 1.80,
    },
    "Storage Geyser 25L": {
        "standard_rated_watts": 2000,
        "healthy_kwh_per_hour": 1.40,
        "max_acceptable_kwh_per_hour": 1.95,
        "critical_kwh_per_hour": 2.20,
    },
    "Frost Free Refrigerator 260L": {
        "standard_rated_watts": 180,
        "healthy_kwh_per_day": 0.95,
        "max_acceptable_kwh_per_day": 1.80,
        "critical_kwh_per_day": 2.80,
    },
    "Ceiling Fan (Conventional)": {
        "standard_rated_watts": 75,
        "bldc_alternative_watts": 28,
        "saving_per_fan_daily_kwh": 0.38,
    },
    "Lighting LED vs Incandescent": {
        "led_watts": 9,
        "incandescent_watts": 60,
        "saving_per_bulb_daily_kwh": 0.25,
    }
}
