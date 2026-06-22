"""
Unit tests for power factor correction calculation functions.
"""

import numpy as np
import pandas as pd
import pytest

from utils.calculations import (
    calculate_annual_capacity_savings,
    calculate_capacitor_kvar_required,
    calculate_kva_reduction,
    calculate_monthly_capacity_savings,
    calculate_optimal_pf_target,
    calculate_pf_correction_savings_df,
)
from utils.tariffs import INDUSTRIAL_LEU_TARIFF


def test_calculate_capacitor_kvar_required_known_value():
    """Test with known industrial example (300kW, 0.7→0.95 PF)"""
    result = calculate_capacitor_kvar_required(300, 0.7, 0.95)
    assert result == pytest.approx(207.46, rel=1e-2)


def test_calculate_capacitor_kvar_required_no_correction_needed():
    """Test when current PF already at target"""
    result = calculate_capacitor_kvar_required(300, 0.95, 0.95)
    assert result == 0.0


def test_calculate_capacitor_kvar_required_current_better_than_target():
    """Test when current PF exceeds target"""
    result = calculate_capacitor_kvar_required(300, 0.96, 0.95)
    assert result == 0.0


def test_calculate_capacitor_kvar_required_perfect_current_pf():
    """Test with PF = 1.0 (already perfect)"""
    result = calculate_capacitor_kvar_required(300, 1.0, 0.95)
    assert result == 0.0


def test_calculate_capacitor_kvar_required_invalid_pf_direction():
    """Test that downgrading PF returns None (cannot reduce PF with capacitors)"""
    result = calculate_capacitor_kvar_required(300, 0.95, 0.7)
    assert result is None


def test_calculate_capacitor_kvar_required_negative_kw():
    """Test with negative real power (invalid)"""
    result = calculate_capacitor_kvar_required(-100, 0.7, 0.95)
    assert result is None


def test_calculate_capacitor_kvar_required_invalid_pf_range():
    """Test PF out of valid range"""
    assert calculate_capacitor_kvar_required(300, 1.5, 0.95) is None
    assert calculate_capacitor_kvar_required(300, 0.7, -0.5) is None
    assert calculate_capacitor_kvar_required(300, 0, 0.95) is None


def test_calculate_capacitor_kvar_required_zero_kw():
    """Test with no load"""
    result = calculate_capacitor_kvar_required(0, 0.7, 0.95)
    assert result is None


def test_calculate_kva_reduction_known_value():
    """Test with known industrial example (300kW, 0.7→0.95 PF)"""
    result = calculate_kva_reduction(300, 0.7, 0.95)
    assert result == pytest.approx(112.28, rel=1e-2)


def test_calculate_kva_reduction_no_reduction():
    """Test when PF already at target (no reduction)"""
    result = calculate_kva_reduction(300, 0.95, 0.95)
    assert result == 0.0


def test_calculate_kva_reduction_perfect_current_pf():
    """Test with PF = 1.0 (already minimal kVA)"""
    result = calculate_kva_reduction(300, 1.0, 0.95)
    assert result == 0.0


def test_calculate_kva_reduction_invalid_direction():
    """Test that downgrading PF returns None (cannot reduce PF with capacitors)"""
    result = calculate_kva_reduction(300, 0.95, 0.7)
    assert result is None


def test_calculate_kva_reduction_negative_kw():
    """Test with negative kW (invalid)"""
    result = calculate_kva_reduction(-100, 0.7, 0.95)
    assert result is None


def test_calculate_kva_reduction_invalid_pf():
    """Test with invalid PF values"""
    assert calculate_kva_reduction(300, 1.5, 0.95) is None
    assert calculate_kva_reduction(300, 0.7, 0) is None


def test_calculate_monthly_capacity_savings_known_value():
    """Test with known kVA values and Industrial LEU tariff"""
    # 300kW: 428.57 kVA @ 0.7 PF → 315.79 kVA @ 0.95 PF
    # Reduction: 112.78 kVA × €2.8948 = €326.48/month
    result = calculate_monthly_capacity_savings(428.57, 315.79, INDUSTRIAL_LEU_TARIFF)
    assert result == pytest.approx(326.48, rel=1e-2)


def test_calculate_monthly_capacity_savings_no_reduction():
    """Test when kVA before equals kVA after (no savings)"""
    result = calculate_monthly_capacity_savings(300, 300, INDUSTRIAL_LEU_TARIFF)
    assert result == 0.0


def test_calculate_monthly_capacity_savings_negative_kva():
    """Test with negative kVA (invalid)"""
    result = calculate_monthly_capacity_savings(-100, 200, INDUSTRIAL_LEU_TARIFF)
    assert result is None


def test_calculate_monthly_capacity_savings_kva_increase():
    """Test when kVA_after > kVA_before (would be negative savings)"""
    # This is technically valid - shows cost increase from PF degradation
    result = calculate_monthly_capacity_savings(300, 400, INDUSTRIAL_LEU_TARIFF)
    assert result == pytest.approx(-289.48, rel=1e-2)


def test_calculate_monthly_capacity_savings_missing_tariff_field():
    """Test with invalid tariff structure"""
    invalid_tariff = {"name": "Test"}  # Missing duos_capacity_charge_per_kva
    result = calculate_monthly_capacity_savings(428, 315, invalid_tariff)
    assert result is None


def test_calculate_annual_capacity_savings_known_value():
    """Test annual savings calculation (monthly × 12)"""
    result = calculate_annual_capacity_savings(428.57, 315.79, INDUSTRIAL_LEU_TARIFF)
    # Expected: 326.48 × 12 = 3917.76
    assert result == pytest.approx(3917.76, rel=1e-2)


def test_calculate_annual_capacity_savings_no_reduction():
    """Test with no kVA reduction (zero savings)"""
    result = calculate_annual_capacity_savings(300, 300, INDUSTRIAL_LEU_TARIFF)
    assert result == 0.0


def test_calculate_annual_capacity_savings_invalid_tariff():
    """Test with invalid tariff (should return None)"""
    invalid_tariff = {"name": "Test"}
    result = calculate_annual_capacity_savings(428, 315, invalid_tariff)
    assert result is None


def test_calculate_optimal_pf_target_default_range():
    """Test optimal PF finder with default range (0.90-0.99)"""
    result = calculate_optimal_pf_target(300, 0.7, INDUSTRIAL_LEU_TARIFF)

    assert result is not None
    assert 0.90 <= result["optimal_pf"] <= 0.99
    assert result["kvar_required"] > 0
    assert result["annual_savings"] > 0
    assert result["savings_per_kvar"] > 0


def test_calculate_optimal_pf_target_custom_range():
    """Test optimal PF with custom search range"""
    result = calculate_optimal_pf_target(300, 0.7, INDUSTRIAL_LEU_TARIFF, min_pf=0.92, max_pf=0.96)

    assert 0.92 <= result["optimal_pf"] <= 0.96


def test_calculate_optimal_pf_target_already_optimal():
    """Test when current PF is within search range (no improvement possible)"""
    result = calculate_optimal_pf_target(300, 0.95, INDUSTRIAL_LEU_TARIFF, min_pf=0.90, max_pf=0.96)

    # Should return target that gives zero or minimal kVAr
    assert result["optimal_pf"] >= 0.95
    assert result["kvar_required"] >= 0


def test_calculate_optimal_pf_target_invalid_inputs():
    """Test with invalid inputs"""
    # Negative kW
    assert calculate_optimal_pf_target(-100, 0.7, INDUSTRIAL_LEU_TARIFF) is None

    # Invalid PF
    assert calculate_optimal_pf_target(300, 1.5, INDUSTRIAL_LEU_TARIFF) is None

    # Invalid range (min > max)
    assert calculate_optimal_pf_target(300, 0.7, INDUSTRIAL_LEU_TARIFF, min_pf=0.95, max_pf=0.90) is None


def test_calculate_optimal_pf_target_missing_tariff_field():
    """Test with invalid tariff"""
    invalid_tariff = {"name": "Test"}
    result = calculate_optimal_pf_target(300, 0.7, invalid_tariff)
    assert result is None


def test_calculate_pf_correction_savings_df_basic():
    """Test DataFrame wrapper with basic data"""
    df = pd.DataFrame({"Total kW": [300, 400, 500], "Average PF": [0.7, 0.75, 0.8]})

    result = calculate_pf_correction_savings_df(df, INDUSTRIAL_LEU_TARIFF, pf_target=0.95)

    # Check new columns exist
    assert "kvar_required" in result.columns
    assert "kva_before" in result.columns
    assert "kva_after" in result.columns
    assert "kva_reduction" in result.columns
    assert "monthly_savings_eur" in result.columns
    assert "annual_savings_eur" in result.columns

    # Check original columns preserved
    assert "Total kW" in result.columns
    assert "Average PF" in result.columns

    # Check values are reasonable
    assert (result["kvar_required"] >= 0).all()
    assert (result["kva_reduction"] >= 0).all()
    assert (result["annual_savings_eur"] >= 0).all()


def test_calculate_pf_correction_savings_df_missing_columns():
    """Test with missing required columns"""
    df = pd.DataFrame({"Total kW": [300]})  # Missing Average PF

    with pytest.raises(ValueError, match="required columns"):
        calculate_pf_correction_savings_df(df, INDUSTRIAL_LEU_TARIFF)


def test_calculate_pf_correction_savings_df_custom_columns():
    """Test with custom column names"""
    df = pd.DataFrame({"kW": [300], "PF": [0.7]})

    result = calculate_pf_correction_savings_df(df, INDUSTRIAL_LEU_TARIFF, pf_target=0.95, kw_col="kW", pf_col="PF")

    assert "kvar_required" in result.columns
    assert result["kvar_required"].iloc[0] == pytest.approx(207.46, rel=1e-2)


def test_calculate_pf_correction_savings_df_with_nan():
    """Test DataFrame with NaN values"""
    df = pd.DataFrame({"Total kW": [300, np.nan, 500], "Average PF": [0.7, 0.75, np.nan]})

    result = calculate_pf_correction_savings_df(df, INDUSTRIAL_LEU_TARIFF, pf_target=0.95)

    # Rows with NaN should have NaN results
    assert pd.isna(result.iloc[1]["kvar_required"])
    assert pd.isna(result.iloc[2]["kvar_required"])

    # First row should have valid results
    assert result.iloc[0]["kvar_required"] == pytest.approx(207.46, rel=1e-2)


def test_calculate_pf_correction_savings_df_empty():
    """Test with empty DataFrame"""
    df = pd.DataFrame(columns=["Total kW", "Average PF"])

    result = calculate_pf_correction_savings_df(df, INDUSTRIAL_LEU_TARIFF, pf_target=0.95)

    # Should return empty DataFrame with new columns
    assert len(result) == 0
    assert "kvar_required" in result.columns


def test_calculate_pf_correction_savings_df_already_good_pf():
    """Test with PF already at or above target"""
    df = pd.DataFrame({"Total kW": [300, 400], "Average PF": [0.96, 0.98]})

    result = calculate_pf_correction_savings_df(df, INDUSTRIAL_LEU_TARIFF, pf_target=0.95)

    # Should have zero kVAr and savings
    assert (result["kvar_required"] == 0).all()
    assert (result["annual_savings_eur"] == 0).all()
