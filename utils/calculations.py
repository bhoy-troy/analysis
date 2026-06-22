"""
Analysis and calculation functions for temperature data.
"""

import logging
import math

import pandas as pd

logger = logging.getLogger(__name__)


def detect_cooling_cycles(cabinet_data, temp_threshold=0.5):
    """
    Detect cooling cycles based on temperature oscillations.
    A cycle is defined as a period from one temperature peak to the next.
    """
    temps = cabinet_data["temperature_celsius"].values
    timestamps = cabinet_data["timestamp"].values

    # Find local maxima (peaks)
    peaks = []
    for i in range(1, len(temps) - 1):
        if temps[i] > temps[i - 1] and temps[i] > temps[i + 1]:
            # Check if this is a significant peak (not just noise)
            if i > 0 and (temps[i] - temps[i - 1] > 0.1 or temps[i] - temps[i + 1] > 0.1):
                peaks.append(i)

    # Calculate cycle durations
    cycles = []
    for i in range(len(peaks) - 1):
        cycle_start = timestamps[peaks[i]]
        cycle_end = timestamps[peaks[i + 1]]
        duration = (cycle_end - cycle_start) / pd.Timedelta(minutes=1)

        cycles.append(
            {
                "start_time": cycle_start,
                "end_time": cycle_end,
                "duration_minutes": duration,
                "start_temp": temps[peaks[i]],
                "min_temp": temps[peaks[i] : peaks[i + 1]].min(),
                "temp_range": temps[peaks[i]] - temps[peaks[i] : peaks[i + 1]].min(),
            }
        )

    return pd.DataFrame(cycles)


def detect_defrost_cycles(cabinet_data, is_freezer=True):
    """
    Detect defrost cycles based on significant temperature spikes.
    For freezers: normal operating range is around -18 to -25°C,
    defrost causes temp to spike above -10°C or rise rapidly.
    """
    temps = cabinet_data["temperature_celsius"].values
    timestamps = cabinet_data["timestamp"].values

    # Determine thresholds based on cabinet type
    if is_freezer:
        # For freezers, defrost typically brings temp above -10°C
        defrost_threshold = -10
        normal_operating_max = -15
    else:
        # For chillers, defrost might bring temp above 10°C
        defrost_threshold = 10
        normal_operating_max = 8

    defrost_cycles = []
    in_defrost = False
    defrost_start = None
    defrost_start_temp = None
    max_defrost_temp = None

    for i in range(len(temps)):
        if not in_defrost and temps[i] > defrost_threshold:
            # Start of defrost cycle
            in_defrost = True
            defrost_start = timestamps[i]
            defrost_start_temp = temps[i - 1] if i > 0 else temps[i]
            max_defrost_temp = temps[i]
        elif in_defrost:
            # Update max temperature during defrost
            if temps[i] > max_defrost_temp:
                max_defrost_temp = temps[i]

            # Check if defrost has ended (temp drops back below normal max)
            if temps[i] < normal_operating_max:
                defrost_end = timestamps[i]
                duration = (defrost_end - defrost_start) / pd.Timedelta(minutes=1)

                defrost_cycles.append(
                    {
                        "start_time": defrost_start,
                        "end_time": defrost_end,
                        "duration_minutes": duration,
                        "start_temp": defrost_start_temp,
                        "max_temp": max_defrost_temp,
                        "end_temp": temps[i],
                        "temp_rise": max_defrost_temp - defrost_start_temp,
                    }
                )

                in_defrost = False

    return pd.DataFrame(defrost_cycles)


def calculate_recovery_time(cabinet_data, defrost_cycles, is_freezer=True):
    """
    Calculate recovery time after each defrost cycle.
    Recovery is the time to return to normal operating temperature.
    """
    if len(defrost_cycles) == 0:
        return pd.DataFrame()

    # Define recovery target temperature
    if is_freezer:
        recovery_target = -18  # Target temp for freezers
    else:
        recovery_target = 5  # Target temp for chillers

    recovery_data = []

    for _idx, defrost in defrost_cycles.iterrows():
        # Ensure end_time is timezone-aware to match timestamp column
        end_time = pd.Timestamp(defrost["end_time"])
        if cabinet_data["timestamp"].dt.tz is not None:
            end_time = end_time.tz_localize(cabinet_data["timestamp"].dt.tz)

        # Get data after defrost end
        post_defrost = cabinet_data[cabinet_data["timestamp"] > end_time].copy()

        if len(post_defrost) == 0:
            continue

        # Find when temperature reaches recovery target
        recovered = post_defrost[post_defrost["temperature_celsius"] <= recovery_target]

        if len(recovered) > 0:
            recovery_time = recovered.iloc[0]["timestamp"]
            recovery_duration = (recovery_time - end_time) / pd.Timedelta(minutes=1)

            recovery_data.append(
                {
                    "defrost_start": defrost["start_time"],
                    "defrost_end": defrost["end_time"],
                    "recovery_time": recovery_time,
                    "recovery_duration_minutes": recovery_duration,
                    "end_temp": defrost["end_temp"],
                    "target_temp": recovery_target,
                }
            )

    return pd.DataFrame(recovery_data)


def calculate_time_in_range(cabinet_data, is_freezer=True):
    """
    Calculate percentage of time spent in different temperature ranges.
    """
    if is_freezer:
        optimal_min, optimal_max = -25, -18
        critical_threshold = -10
    else:
        optimal_min, optimal_max = 0, 5
        critical_threshold = 8

    total_readings = len(cabinet_data)

    optimal = len(
        cabinet_data[
            (cabinet_data["temperature_celsius"] >= optimal_min) & (cabinet_data["temperature_celsius"] <= optimal_max)
        ]
    )

    warning = len(
        cabinet_data[
            (cabinet_data["temperature_celsius"] > optimal_max)
            & (cabinet_data["temperature_celsius"] <= critical_threshold)
        ]
    )

    critical = len(cabinet_data[cabinet_data["temperature_celsius"] > critical_threshold])

    below_optimal = len(cabinet_data[cabinet_data["temperature_celsius"] < optimal_min])

    return {
        "optimal_pct": (optimal / total_readings) * 100,
        "warning_pct": (warning / total_readings) * 100,
        "critical_pct": (critical / total_readings) * 100,
        "below_optimal_pct": (below_optimal / total_readings) * 100,
        "optimal_range": f"{optimal_min}°C to {optimal_max}°C",
        "warning_range": f"{optimal_max}°C to {critical_threshold}°C",
        "critical_threshold": f"Above {critical_threshold}°C",
    }


def calculate_health_score(cabinet_data, is_freezer=True):
    """
    Calculate equipment health score based on multiple factors.
    Returns a score from 0-100 (100 = excellent health).
    """
    scores = []
    weights = []

    # 1. Temperature stability (30% weight)
    temp_std = cabinet_data["temperature_celsius"].std()
    if is_freezer:
        # Good stability is < 1°C std dev, poor is > 3°C
        stability_score = max(0, min(100, 100 - (temp_std - 0.5) * 33))
    else:
        stability_score = max(0, min(100, 100 - (temp_std - 0.5) * 33))
    scores.append(stability_score)
    weights.append(30)

    # 2. Time in optimal range (35% weight)
    time_range = calculate_time_in_range(cabinet_data, is_freezer)
    range_score = time_range["optimal_pct"]
    scores.append(range_score)
    weights.append(35)

    # 3. Temperature trend (20% weight)
    # Check if average temperature is creeping up over time
    cabinet_data_sorted = cabinet_data.sort_values("timestamp")
    first_half = cabinet_data_sorted.iloc[: len(cabinet_data_sorted) // 2]["temperature_celsius"].mean()
    second_half = cabinet_data_sorted.iloc[len(cabinet_data_sorted) // 2 :]["temperature_celsius"].mean()
    temp_drift = second_half - first_half

    if is_freezer:
        # For freezers, warming trend is bad
        if temp_drift > 2:
            trend_score = 0
        elif temp_drift > 1:
            trend_score = 50
        else:
            trend_score = 100
    else:
        if temp_drift > 2:
            trend_score = 0
        elif temp_drift > 1:
            trend_score = 50
        else:
            trend_score = 100
    scores.append(trend_score)
    weights.append(20)

    # 4. Critical events (15% weight)
    critical_pct = time_range["critical_pct"]
    critical_score = max(0, 100 - (critical_pct * 10))  # Penalize critical temps heavily
    scores.append(critical_score)
    weights.append(15)

    # Calculate weighted average
    total_weight = sum(weights)
    health_score = sum(s * w for s, w in zip(scores, weights, strict=False)) / total_weight

    return {
        "overall_score": health_score,
        "stability_score": stability_score,
        "range_score": range_score,
        "trend_score": trend_score,
        "critical_score": critical_score,
        "temp_std": temp_std,
        "temp_drift": temp_drift,
    }


def get_health_status(score):
    """Get health status and color based on score"""
    if score >= 90:
        return "Excellent", "🟢", "green"
    elif score >= 75:
        return "Good", "🟡", "orange"
    elif score >= 60:
        return "Fair", "🟠", "darkorange"
    else:
        return "Poor", "🔴", "red"


# ─── Power Triangle Calculations ──────────────────────────────────────────────


def calculate_kva_from_kw_kvar(kw: float, kvar: float) -> float | None:
    """
    Calculate apparent power (kVA) from real and reactive power.

    Formula: kVA = √(kW² + kVAr²)

    Args:
        kw: Real power in kilowatts
        kvar: Reactive power in kilovolt-amperes reactive

    Returns:
        Apparent power in kVA, or None if inputs invalid

    Example:
        >>> calculate_kva_from_kw_kvar(300, 400)
        500.0  # 3-4-5 right triangle
    """
    # Validate inputs
    if kw < 0 or kvar < 0:
        return None

    # Calculate using Pythagorean theorem
    kva = math.sqrt(kw**2 + kvar**2)
    return kva


def calculate_pf_from_kw_kva(kw: float, kva: float) -> float | None:
    """
    Calculate power factor from real and apparent power.

    Formula: PF = kW / kVA

    Args:
        kw: Real power in kilowatts
        kva: Apparent power in kilovolt-amperes

    Returns:
        Power factor (0 to 1.0), or None if kVA is zero or inputs invalid

    Example:
        >>> calculate_pf_from_kw_kva(300, 500)
        0.6
    """
    # Validate inputs
    if kw < 0 or kva < 0:
        return None

    # Check for division by zero
    if kva == 0:
        return None

    # kW cannot exceed kVA (PF must be <= 1.0)
    if kw > kva:
        return None

    pf = kw / kva
    return pf


def calculate_kvar_from_kw_kva(kw: float, kva: float) -> float | None:
    """
    Calculate reactive power from real and apparent power.

    Formula: kVAr = √(kVA² - kW²)

    Args:
        kw: Real power in kilowatts
        kva: Apparent power in kilovolt-amperes

    Returns:
        Reactive power in kVAr, or None if inputs invalid or kW > kVA

    Example:
        >>> calculate_kvar_from_kw_kva(300, 500)
        400.0
    """
    # Validate inputs
    if kw < 0 or kva < 0:
        return None

    # kW cannot exceed kVA (would result in negative kVAr²)
    if kw > kva:
        return None

    kvar_squared = kva**2 - kw**2

    # Handle floating point precision issues
    if kvar_squared < 0:
        if kvar_squared > -1e-9:  # Very small negative due to rounding
            kvar_squared = 0
        else:
            return None

    kvar = math.sqrt(kvar_squared)
    return kvar


def calculate_kw_from_kva_pf(kva: float, pf: float) -> float | None:
    """
    Calculate real power from apparent power and power factor.

    Formula: kW = kVA × PF

    Args:
        kva: Apparent power in kilovolt-amperes
        pf: Power factor (0 to 1.0)

    Returns:
        Real power in kW, or None if inputs invalid

    Example:
        >>> calculate_kw_from_kva_pf(500, 0.9)
        450.0
    """
    # Validate inputs
    if kva < 0:
        return None

    # Power factor must be between 0 and 1.0
    if pf < 0 or pf > 1.0:
        return None

    kw = kva * pf
    return kw


def calculate_kvar_from_kw_pf(kw: float, pf: float) -> float | None:
    """
    Calculate reactive power from real power and power factor.

    Formula: kVAr = kW × tan(arccos(PF))

    Args:
        kw: Real power in kilowatts
        pf: Power factor (0 to 1.0)

    Returns:
        Reactive power in kVAr, or None if inputs invalid

    Example:
        >>> calculate_kvar_from_kw_pf(300, 0.6)
        400.0
    """
    # Validate inputs
    if kw < 0:
        return None

    # Power factor must be between 0 and 1.0
    if pf < 0 or pf > 1.0:
        return None

    # Special case: PF = 1.0 means zero reactive power
    if pf == 1.0:
        return 0.0

    # Calculate power angle (θ) in radians
    theta = math.acos(pf)

    # Calculate kVAr using tan(θ)
    kvar = kw * math.tan(theta)

    return kvar


def calculate_power_angle(pf: float) -> float | None:
    """
    Calculate power angle (θ) from power factor.

    Formula: θ = arccos(PF) converted to degrees

    Args:
        pf: Power factor (0 to 1.0)

    Returns:
        Power angle in degrees (0 to 90), or None if PF invalid

    Example:
        >>> calculate_power_angle(0.9)
        25.84
    """
    # Power factor must be between 0 and 1.0
    if pf < 0 or pf > 1.0:
        return None

    # Calculate angle in radians
    theta_radians = math.acos(pf)

    # Convert to degrees
    theta_degrees = math.degrees(theta_radians)

    return theta_degrees


def is_power_triangle_valid(kw: float, kvar: float, kva: float, tolerance: float = 0.02) -> tuple[bool, dict]:
    """
    Verify if kW, kVAr, kVA satisfy power triangle relationship.

    Checks: kVA² ≈ kW² + kVAr² (within tolerance)

    Args:
        kw: Real power
        kvar: Reactive power
        kva: Apparent power (from meter)
        tolerance: Acceptable deviation as decimal (default 0.02 = 2%)

    Returns:
        Tuple of (is_valid, details_dict)

        details_dict contains:
        - calculated_kva: kVA calculated from kW and kVAr
        - meter_kva: kVA from meter
        - deviation_pct: Percentage difference
        - within_tolerance: Boolean
        - formula_used: String description

    Example:
        >>> is_power_triangle_valid(300, 400, 500, tolerance=0.02)
        (True, {...})
    """
    # Calculate expected kVA from kW and kVAr
    calculated_kva = calculate_kva_from_kw_kvar(kw, kvar)

    if calculated_kva is None:
        return False, {
            "calculated_kva": None,
            "meter_kva": kva,
            "deviation_pct": None,
            "within_tolerance": False,
            "formula_used": "√(kW² + kVAr²)",
        }

    # Calculate deviation percentage
    if kva == 0:
        deviation_pct = 100.0 if calculated_kva > 0 else 0.0
    else:
        deviation_pct = abs(calculated_kva - kva) / kva * 100

    # Check if within tolerance
    within_tolerance = deviation_pct <= (tolerance * 100)

    details = {
        "calculated_kva": calculated_kva,
        "meter_kva": kva,
        "deviation_pct": deviation_pct,
        "within_tolerance": within_tolerance,
        "formula_used": f"√({kw}² + {kvar}²) = {calculated_kva:.2f}",
    }

    return within_tolerance, details


def verify_power_readings_df(
    df: pd.DataFrame,
    kw_col: str = "Total kW",
    kvar_col: str = "Total kVAr",
    kva_col: str = "Total kVA",
    pf_col: str = "Average PF",
    tolerance: float = 0.02,
) -> pd.DataFrame:
    """
    Verify power readings in DataFrame and flag inconsistencies.

    Performs two validations per row:
    1. Power triangle: kVA² = kW² + kVAr²
    2. Power factor: PF = kW / kVA

    Args:
        df: DataFrame with power readings
        kw_col: Column name for real power
        kvar_col: Column name for reactive power
        kva_col: Column name for apparent power
        pf_col: Column name for power factor
        tolerance: Acceptable deviation (default 0.02 = 2%)

    Returns:
        DataFrame with original data plus verification columns:
        - calculated_kva: kVA from √(kW² + kVAr²)
        - calculated_pf: PF from kW / kVA
        - kva_deviation_pct: % difference (meter vs calculated kVA)
        - pf_deviation_pct: % difference (meter vs calculated PF)
        - kva_valid: Boolean (kVA within tolerance)
        - pf_valid: Boolean (PF within tolerance)
        - is_valid: Boolean (both kVA and PF valid)

    Raises:
        ValueError: If required columns are missing from DataFrame
    """
    # Check for required columns
    required_cols = [kw_col, kvar_col, kva_col, pf_col]
    missing_cols = [col for col in required_cols if col not in df.columns]

    if missing_cols:
        raise ValueError(f"Missing required columns: {', '.join(missing_cols)}")

    # Create a copy to avoid modifying original
    result = df.copy()

    # Calculate expected values
    result["calculated_kva"] = result.apply(lambda row: calculate_kva_from_kw_kvar(row[kw_col], row[kvar_col]), axis=1)  # type: ignore[call-overload]

    result["calculated_pf"] = result.apply(lambda row: calculate_pf_from_kw_kva(row[kw_col], row[kva_col]), axis=1)  # type: ignore[call-overload]

    # Calculate deviations
    result["kva_deviation_pct"] = result.apply(  # type: ignore[call-overload]
        lambda row: (
            abs(row["calculated_kva"] - row[kva_col]) / row[kva_col] * 100
            if row["calculated_kva"] is not None and row[kva_col] != 0
            else None
        ),
        axis=1,
    )

    result["pf_deviation_pct"] = result.apply(  # type: ignore[call-overload]
        lambda row: (
            abs(row["calculated_pf"] - row[pf_col]) / row[pf_col] * 100
            if row["calculated_pf"] is not None and row[pf_col] != 0
            else None
        ),
        axis=1,
    )

    # Determine validity
    tolerance_pct = tolerance * 100

    result["kva_valid"] = result["kva_deviation_pct"].apply(lambda x: x <= tolerance_pct if x is not None else False)

    result["pf_valid"] = result["pf_deviation_pct"].apply(lambda x: x <= tolerance_pct if x is not None else False)

    result["is_valid"] = result["kva_valid"] & result["pf_valid"]

    return result


# ─── Power Factor Correction Calculations ─────────────────────────────────────


def calculate_capacitor_kvar_required(kw: float, pf_current: float, pf_target: float) -> float | None:
    """
    Calculate capacitor bank size needed to improve power factor.

    Formula: kVAr = kW × (tan(θ_current) - tan(θ_target))
    where θ = arccos(PF)

    Args:
        kw: Real power in kilowatts
        pf_current: Current power factor (0 to 1.0)
        pf_target: Target power factor (0 to 1.0)

    Returns:
        Required capacitor size in kVAr, or None if invalid

    Example:
        >>> calculate_capacitor_kvar_required(300, 0.7, 0.95)
        207.46  # Need ~207 kVAr capacitor
    """
    # Validate inputs
    if kw < 0:
        return None

    if pf_current <= 0 or pf_current > 1.0:
        return None

    if pf_target <= 0 or pf_target > 1.0:
        return None

    # Check correction direction (cannot reduce PF with capacitors)
    # If target is significantly lower than current, user is trying to downgrade
    if pf_target < pf_current and pf_target < 0.8:
        return None

    # No correction needed if current PF >= target
    if pf_current >= pf_target:
        return 0.0

    # Special case: kW = 0 (no load)
    if kw == 0:
        return None

    # Calculate power angles in radians
    theta_current = math.acos(pf_current)
    theta_target = math.acos(pf_target)

    # Calculate required kVAr
    kvar_required = kw * (math.tan(theta_current) - math.tan(theta_target))

    return kvar_required


def calculate_kva_reduction(kw: float, pf_current: float, pf_target: float) -> float | None:
    """
    Calculate kVA reduction from power factor improvement.

    Formula:
        kVA_before = kW / PF_current
        kVA_after = kW / PF_target
        Reduction = kVA_before - kVA_after

    Args:
        kw: Real power in kilowatts
        pf_current: Current power factor (0 to 1.0)
        pf_target: Target power factor (0 to 1.0)

    Returns:
        kVA reduction, or None if invalid

    Example:
        >>> calculate_kva_reduction(300, 0.7, 0.95)
        112.28  # Save ~112 kVA
    """
    # Validate inputs
    if kw < 0:
        return None

    if pf_current <= 0 or pf_current > 1.0:
        return None

    if pf_target <= 0 or pf_target > 1.0:
        return None

    # Check for invalid downgrade (trying to make PF worse)
    if pf_target < pf_current and pf_target < 0.8:
        return None

    # No reduction if current PF >= target
    if pf_current >= pf_target:
        return 0.0

    # Calculate kVA before and after
    kva_before = kw / pf_current
    kva_after = kw / pf_target

    return kva_before - kva_after


def calculate_monthly_capacity_savings(kva_before: float, kva_after: float, tariff: dict) -> float | None:
    """
    Calculate monthly € savings from reduced kVA capacity charges.

    Uses tariff structure from utils/tariffs.py:
        - DUoS capacity charge (€/kVA/month)

    Args:
        kva_before: Apparent power before correction (kVA)
        kva_after: Apparent power after correction (kVA)
        tariff: Tariff dict (e.g., INDUSTRIAL_LEU_TARIFF)

    Returns:
        Monthly savings in euros, or None if invalid

    Example:
        >>> from utils.tariffs import INDUSTRIAL_LEU_TARIFF
        >>> calculate_monthly_capacity_savings(428, 315, INDUSTRIAL_LEU_TARIFF)
        327.11  # Save €327/month
    """
    # Validate inputs
    if kva_before < 0 or kva_after < 0:
        return None

    # Check for required tariff field
    if "duos_capacity_charge_per_kva" not in tariff:
        return None

    # Calculate kVA reduction
    kva_reduction = kva_before - kva_after

    # Calculate monthly savings
    monthly_savings = kva_reduction * tariff["duos_capacity_charge_per_kva"]

    return float(monthly_savings)


def calculate_annual_capacity_savings(kva_before: float, kva_after: float, tariff: dict) -> float | None:
    """
    Calculate annual € savings from reduced kVA capacity charges.

    Simple wrapper: monthly savings × 12

    Args:
        kva_before: Apparent power before correction (kVA)
        kva_after: Apparent power after correction (kVA)
        tariff: Tariff dict (e.g., INDUSTRIAL_LEU_TARIFF)

    Returns:
        Annual savings in euros, or None if invalid

    Example:
        >>> from utils.tariffs import INDUSTRIAL_LEU_TARIFF
        >>> calculate_annual_capacity_savings(428, 315, INDUSTRIAL_LEU_TARIFF)
        3925.32  # Save €3,925/year
    """
    # Calculate monthly savings
    monthly_savings = calculate_monthly_capacity_savings(kva_before, kva_after, tariff)

    # Return None if monthly calculation failed
    if monthly_savings is None:
        return None

    # Return annual (monthly × 12)
    return monthly_savings * 12


def calculate_optimal_pf_target(
    kw: float, pf_current: float, tariff: dict, min_pf: float = 0.90, max_pf: float = 0.99
) -> dict | None:
    """
    Find optimal target PF that maximizes savings per kVAr.

    Iterates through PF range (0.90 to 0.99 in 0.01 steps) and
    calculates savings-to-kVAr ratio to find the sweet spot.

    Args:
        kw: Real power in kilowatts
        pf_current: Current power factor (0 to 1.0)
        tariff: Tariff dict
        min_pf: Minimum target PF to consider (default 0.90)
        max_pf: Maximum target PF to consider (default 0.99)

    Returns:
        Dict with optimal solution, or None if invalid:
        {
            'optimal_pf': 0.95,
            'kvar_required': 204.08,
            'annual_savings': 3925.32,
            'savings_per_kvar': 19.23
        }

    Example:
        >>> from utils.tariffs import INDUSTRIAL_LEU_TARIFF
        >>> result = calculate_optimal_pf_target(300, 0.7, INDUSTRIAL_LEU_TARIFF)
        >>> result['optimal_pf']
        0.95  # Target 0.95 for best ROI
    """
    # Validate inputs
    if kw < 0:
        return None

    if pf_current <= 0 or pf_current > 1.0:
        return None

    if min_pf <= 0 or min_pf > 1.0 or max_pf <= 0 or max_pf > 1.0:
        return None

    if min_pf > max_pf:
        return None

    # Check tariff has required field
    if "duos_capacity_charge_per_kva" not in tariff:
        return None

    # Initialize best result
    best_pf = None
    best_kvar = None
    best_savings = None
    best_ratio = -1.0  # Savings per kVAr

    # Search through PF range in 0.01 steps
    pf_candidate = min_pf
    while pf_candidate <= max_pf:
        # Round to avoid floating point precision issues
        pf_candidate = round(pf_candidate, 2)

        # Calculate kVAr required
        kvar_required = calculate_capacitor_kvar_required(kw, pf_current, pf_candidate)

        if kvar_required is not None and kvar_required > 0:
            # Calculate kVA before and after
            kva_before = kw / pf_current
            kva_after = kw / pf_candidate

            # Calculate annual savings
            annual_savings = calculate_annual_capacity_savings(kva_before, kva_after, tariff)

            if annual_savings is not None and annual_savings > 0:
                # Calculate savings per kVAr ratio
                ratio = annual_savings / kvar_required

                # Update best if this ratio is better
                if ratio > best_ratio:
                    best_ratio = float(ratio)
                    best_pf = pf_candidate
                    best_kvar = kvar_required
                    best_savings = annual_savings

        # Increment by 0.01
        pf_candidate += 0.01

    # Return None if no valid solution found
    if best_pf is None:
        return None

    return {
        "optimal_pf": best_pf,
        "kvar_required": best_kvar,
        "annual_savings": best_savings,
        "savings_per_kvar": best_ratio,
    }


def calculate_pf_correction_savings_df(
    df: pd.DataFrame,
    tariff: dict,
    pf_target: float = 0.95,
    kw_col: str = "Total kW",
    pf_col: str = "Average PF",
) -> pd.DataFrame:
    """
    Calculate PF correction savings for entire dataset.

    Adds columns to DataFrame with correction analysis:
        - kvar_required: Capacitor size needed (kVAr)
        - kva_before: Current apparent power (kVA)
        - kva_after: Apparent power after correction (kVA)
        - kva_reduction: kVA saved
        - monthly_savings_eur: Monthly € savings
        - annual_savings_eur: Annual € savings

    Args:
        df: DataFrame with power readings
        tariff: Tariff dict
        pf_target: Target power factor (default 0.95)
        kw_col: Column name for real power
        pf_col: Column name for current power factor

    Returns:
        DataFrame with original data plus correction columns

    Raises:
        ValueError: If required columns missing

    Example:
        >>> from utils.tariffs import INDUSTRIAL_LEU_TARIFF
        >>> df_with_savings = calculate_pf_correction_savings_df(
        ...     df,
        ...     INDUSTRIAL_LEU_TARIFF,
        ...     pf_target=0.95
        ... )
        >>> total_annual = df_with_savings['annual_savings_eur'].mean()
        >>> print(f"Average annual savings: €{total_annual:,.2f}")
    """
    # Check for required columns
    required_cols = [kw_col, pf_col]
    missing_cols = [col for col in required_cols if col not in df.columns]

    if missing_cols:
        raise ValueError(f"Missing required columns: {', '.join(missing_cols)}")

    # Create a copy to avoid modifying original
    result = df.copy()

    # Calculate kVAr required
    result["kvar_required"] = result.apply(  # type: ignore[call-overload]
        lambda row: (
            calculate_capacitor_kvar_required(row[kw_col], row[pf_col], pf_target)
            if pd.notna(row[kw_col]) and pd.notna(row[pf_col])
            else None
        ),
        axis=1,
    )

    # Calculate kVA before correction
    result["kva_before"] = result.apply(  # type: ignore[call-overload]
        lambda row: (
            row[kw_col] / row[pf_col] if pd.notna(row[kw_col]) and pd.notna(row[pf_col]) and row[pf_col] > 0 else None
        ),
        axis=1,
    )

    # Calculate kVA after correction
    # If kvar_required is 0 or None, no correction needed, so kVA stays the same
    result["kva_after"] = result.apply(  # type: ignore[call-overload]
        lambda row: (
            row["kva_before"]
            if pd.notna(row["kvar_required"]) and row["kvar_required"] == 0
            else (row[kw_col] / pf_target if pd.notna(row[kw_col]) else None)
        ),
        axis=1,
    )

    # Calculate kVA reduction
    result["kva_reduction"] = result.apply(  # type: ignore[call-overload]
        lambda row: (
            calculate_kva_reduction(row[kw_col], row[pf_col], pf_target)
            if pd.notna(row[kw_col]) and pd.notna(row[pf_col])
            else None
        ),
        axis=1,
    )

    # Calculate monthly savings
    result["monthly_savings_eur"] = result.apply(  # type: ignore[call-overload]
        lambda row: (
            calculate_monthly_capacity_savings(row["kva_before"], row["kva_after"], tariff)
            if pd.notna(row["kva_before"]) and pd.notna(row["kva_after"])
            else None
        ),
        axis=1,
    )

    # Calculate annual savings
    result["annual_savings_eur"] = result.apply(  # type: ignore[call-overload]
        lambda row: row["monthly_savings_eur"] * 12 if pd.notna(row["monthly_savings_eur"]) else None, axis=1
    )

    return result
