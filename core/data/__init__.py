"""
Data package for energy benchmarks and presets.
"""
from core.data.presets import get_preset_households
from core.data.appliance_catalog import CATEGORY_BENCHMARKS, STAR_RATING_EFFICIENCY_MAP

__all__ = ["get_preset_households", "CATEGORY_BENCHMARKS", "STAR_RATING_EFFICIENCY_MAP"]
