"""
Tariff calculation engine for MSEDCL (Maharashtra State Electricity Distribution Co. Ltd.)
Implements LT-I Domestic residential telescopic slab tariff, Fuel Adjustment Charges (FAC),
Electricity Duty, Fixed Demand charges, and Time-of-Day (ToD) peak surcharges for Pune.
"""

from typing import List, Tuple
from core.models import MonthlyBillBreakdown, TariffSlabDetail


# MSEDCL LT-I (Domestic) Tariff Slabs (INR / kWh)
SLAB_DEFINITIONS = [
    {"name": "0 - 100 Units", "max_units": 100, "rate": 4.71},
    {"name": "101 - 300 Units", "max_units": 200, "rate": 10.29},
    {"name": "301 - 500 Units", "max_units": 200, "rate": 14.55},
    {"name": "> 500 Units", "max_units": float("inf"), "rate": 16.64},
]

FIXED_CHARGE_SINGLE_PHASE = 128.00  # INR / month for <= 5 kW
FIXED_CHARGE_THREE_PHASE = 440.00   # INR / month for > 5 kW
FUEL_ADJUSTMENT_CHARGE_RATE = 0.35  # INR / kWh
ELECTRICITY_DUTY_PCT = 0.16         # 16% duty on billed components
PEAK_TOD_SURCHARGE_RATE = 1.10      # INR / kWh surcharge between 18:00 - 22:00
OFFPEAK_TOD_REBATE_RATE = 1.50      # INR / kWh rebate between 22:00 - 06:00


def calculate_msedcl_bill(
    total_kwh: float,
    peak_kwh: float = 0.0,
    offpeak_kwh: float = 0.0,
    connected_load_kw: float = 4.0
) -> MonthlyBillBreakdown:
    """
    Computes accurate MSEDCL residential electricity bill with telescopic slab decomposition.
    """
    remaining_kwh = max(0.0, total_kwh)
    energy_charges = 0.0
    slab_details: List[TariffSlabDetail] = []

    for slab in SLAB_DEFINITIONS:
        if remaining_kwh <= 0:
            slab_details.append(
                TariffSlabDetail(
                    slab_name=slab["name"],
                    units_in_slab=0.0,
                    rate_per_unit=slab["rate"],
                    amount_inr=0.0
                )
            )
            continue

        units_in_slab = min(remaining_kwh, slab["max_units"])
        amount = units_in_slab * slab["rate"]
        energy_charges += amount
        remaining_kwh -= units_in_slab

        slab_details.append(
            TariffSlabDetail(
                slab_name=slab["name"],
                units_in_slab=round(units_in_slab, 2),
                rate_per_unit=slab["rate"],
                amount_inr=round(amount, 2)
            )
        )

    # Fixed charge determination based on connected load
    fixed_charge = FIXED_CHARGE_THREE_PHASE if connected_load_kw > 5.0 else FIXED_CHARGE_SINGLE_PHASE

    # Fuel Adjustment Charge (FAC)
    fac_charge = total_kwh * FUEL_ADJUSTMENT_CHARGE_RATE

    # Peak / Off-peak ToD impact
    peak_surcharge = peak_kwh * PEAK_TOD_SURCHARGE_RATE
    offpeak_rebate = offpeak_kwh * OFFPEAK_TOD_REBATE_RATE
    net_tod = max(0.0, peak_surcharge - offpeak_rebate)

    # Subtotal subject to Electricity Duty
    subtotal = energy_charges + fixed_charge + fac_charge + net_tod
    electricity_duty = subtotal * ELECTRICITY_DUTY_PCT

    gross_bill = subtotal + electricity_duty
    effective_rate = (gross_bill / total_kwh) if total_kwh > 0 else 0.0

    return MonthlyBillBreakdown(
        total_kwh=round(total_kwh, 2),
        energy_charges_inr=round(energy_charges, 2),
        fixed_charges_inr=round(fixed_charge, 2),
        fuel_adjustment_charge_inr=round(fac_charge, 2),
        electricity_duty_inr=round(electricity_duty, 2),
        peak_tod_surcharge_inr=round(net_tod, 2),
        gross_monthly_bill_inr=round(gross_bill, 2),
        slabs=slab_details,
        effective_rate_per_kwh=round(effective_rate, 2)
    )


def calculate_marginal_savings(
    current_monthly_kwh: float,
    kwh_saved: float,
    connected_load_kw: float = 4.0
) -> Tuple[float, float]:
    """
    Calculates exact marginal financial savings resulting from reducing kWh consumption.
    Because slabs are telescopic, energy saved comes off the highest (most expensive) slab!
    Returns (gross_bill_before, net_bill_after).
    """
    bill_before = calculate_msedcl_bill(current_monthly_kwh, connected_load_kw=connected_load_kw)
    new_kwh = max(0.0, current_monthly_kwh - kwh_saved)
    bill_after = calculate_msedcl_bill(new_kwh, connected_load_kw=connected_load_kw)
    marginal_saving = bill_before.gross_monthly_bill_inr - bill_after.gross_monthly_bill_inr
    return max(0.0, round(marginal_saving, 2)), bill_after.gross_monthly_bill_inr
