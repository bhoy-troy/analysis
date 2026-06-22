"""
Unit tests for power factor correction calculation functions.
"""

import pytest

from utils.calculations import (
    calculate_annual_capacity_savings,
    calculate_capacitor_kvar_required,
    calculate_kva_reduction,
    calculate_monthly_capacity_savings,
    calculate_optimal_pf_target,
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
