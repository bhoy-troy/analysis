"""
Unit tests for power factor correction calculation functions.
"""

import pytest

from utils.calculations import calculate_capacitor_kvar_required, calculate_kva_reduction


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
