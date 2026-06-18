"""
Unit tests for power triangle calculation functions.
"""

import pytest

from utils.calculations import calculate_kva_from_kw_kvar


def test_calculate_kva_from_kw_kvar_3_4_5_triangle():
    """Test with known Pythagorean triple (3-4-5 triangle scaled by 100)"""
    result = calculate_kva_from_kw_kvar(300, 400)
    assert result == pytest.approx(500.0, rel=1e-9)


def test_calculate_kva_from_kw_kvar_perfect_pf():
    """Test with zero reactive power (PF = 1.0)"""
    result = calculate_kva_from_kw_kvar(100, 0)
    assert result == pytest.approx(100.0, rel=1e-9)


def test_calculate_kva_from_kw_kvar_negative_kw():
    """Test with negative real power (invalid)"""
    result = calculate_kva_from_kw_kvar(-100, 50)
    assert result is None


def test_calculate_kva_from_kw_kvar_negative_kvar():
    """Test with negative reactive power (invalid)"""
    result = calculate_kva_from_kw_kvar(100, -50)
    assert result is None


def test_calculate_kva_from_kw_kvar_both_zero():
    """Test with both inputs zero"""
    result = calculate_kva_from_kw_kvar(0, 0)
    assert result == pytest.approx(0.0, rel=1e-9)
