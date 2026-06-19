"""
Unit tests for power triangle calculation functions.
"""

import pandas as pd
import pytest

from utils.calculations import (
    calculate_kva_from_kw_kvar,
    calculate_kvar_from_kw_kva,
    calculate_kvar_from_kw_pf,
    calculate_kw_from_kva_pf,
    calculate_pf_from_kw_kva,
    calculate_power_angle,
    is_power_triangle_valid,
    verify_power_readings_df,
)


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


def test_calculate_pf_from_kw_kva_typical():
    """Test with typical industrial values"""
    result = calculate_pf_from_kw_kva(300, 500)
    assert result == pytest.approx(0.6, rel=1e-9)


def test_calculate_pf_from_kw_kva_perfect_pf():
    """Test with PF = 1.0 (all real power)"""
    result = calculate_pf_from_kw_kva(100, 100)
    assert result == pytest.approx(1.0, rel=1e-9)


def test_calculate_pf_from_kw_kva_good_pf():
    """Test with good industrial PF (0.9)"""
    result = calculate_pf_from_kw_kva(90, 100)
    assert result == pytest.approx(0.9, rel=1e-9)


def test_calculate_pf_from_kw_kva_zero_kva():
    """Test with zero kVA (division by zero)"""
    result = calculate_pf_from_kw_kva(100, 0)
    assert result is None


def test_calculate_pf_from_kw_kva_negative_kw():
    """Test with negative kW (invalid)"""
    result = calculate_pf_from_kw_kva(-100, 200)
    assert result is None


def test_calculate_pf_from_kw_kva_kw_greater_than_kva():
    """Test with kW > kVA (physically impossible)"""
    result = calculate_pf_from_kw_kva(600, 500)
    assert result is None


def test_calculate_kvar_from_kw_kva_3_4_5_triangle():
    """Test with known 3-4-5 triangle"""
    result = calculate_kvar_from_kw_kva(300, 500)
    assert result == pytest.approx(400.0, rel=1e-9)


def test_calculate_kvar_from_kw_kva_perfect_pf():
    """Test with PF = 1.0 (zero reactive power)"""
    result = calculate_kvar_from_kw_kva(100, 100)
    assert result == pytest.approx(0.0, rel=1e-9)


def test_calculate_kvar_from_kw_kva_typical():
    """Test with typical industrial values (PF ~0.9)"""
    result = calculate_kvar_from_kw_kva(90, 100)
    assert result == pytest.approx(43.588989, rel=1e-5)


def test_calculate_kvar_from_kw_kva_negative_kw():
    """Test with negative kW (invalid)"""
    result = calculate_kvar_from_kw_kva(-100, 200)
    assert result is None


def test_calculate_kvar_from_kw_kva_kw_greater_than_kva():
    """Test with kW > kVA (impossible - negative kVAr²)"""
    result = calculate_kvar_from_kw_kva(600, 500)
    assert result is None


def test_calculate_kw_from_kva_pf_typical():
    """Test with typical industrial values"""
    result = calculate_kw_from_kva_pf(500, 0.6)
    assert result == pytest.approx(300.0, rel=1e-9)


def test_calculate_kw_from_kva_pf_perfect():
    """Test with PF = 1.0"""
    result = calculate_kw_from_kva_pf(100, 1.0)
    assert result == pytest.approx(100.0, rel=1e-9)


def test_calculate_kw_from_kva_pf_good_industrial():
    """Test with good industrial PF (0.9)"""
    result = calculate_kw_from_kva_pf(100, 0.9)
    assert result == pytest.approx(90.0, rel=1e-9)


def test_calculate_kw_from_kva_pf_invalid_pf_high():
    """Test with PF > 1.0 (invalid)"""
    result = calculate_kw_from_kva_pf(100, 1.5)
    assert result is None


def test_calculate_kw_from_kva_pf_invalid_pf_negative():
    """Test with negative PF (invalid)"""
    result = calculate_kw_from_kva_pf(100, -0.5)
    assert result is None


def test_calculate_kw_from_kva_pf_negative_kva():
    """Test with negative kVA (invalid)"""
    result = calculate_kw_from_kva_pf(-100, 0.9)
    assert result is None


def test_calculate_kvar_from_kw_pf_3_4_5_triangle():
    """Test with known 3-4-5 triangle (PF = 0.6)"""
    result = calculate_kvar_from_kw_pf(300, 0.6)
    assert result == pytest.approx(400.0, rel=1e-5)


def test_calculate_kvar_from_kw_pf_perfect():
    """Test with PF = 1.0 (zero reactive power)"""
    result = calculate_kvar_from_kw_pf(100, 1.0)
    assert result == pytest.approx(0.0, rel=1e-9)


def test_calculate_kvar_from_kw_pf_good_industrial():
    """Test with PF = 0.9"""
    result = calculate_kvar_from_kw_pf(90, 0.9)
    assert result == pytest.approx(43.588989, rel=1e-5)


def test_calculate_kvar_from_kw_pf_invalid_pf_high():
    """Test with PF > 1.0 (invalid)"""
    result = calculate_kvar_from_kw_pf(100, 1.5)
    assert result is None


def test_calculate_kvar_from_kw_pf_invalid_pf_negative():
    """Test with negative PF (invalid)"""
    result = calculate_kvar_from_kw_pf(100, -0.5)
    assert result is None


def test_calculate_kvar_from_kw_pf_negative_kw():
    """Test with negative kW (invalid)"""
    result = calculate_kvar_from_kw_pf(-100, 0.9)
    assert result is None


def test_calculate_power_angle_perfect_pf():
    """Test with PF = 1.0 (angle = 0°)"""
    result = calculate_power_angle(1.0)
    assert result == pytest.approx(0.0, rel=1e-9)


def test_calculate_power_angle_good_industrial():
    """Test with PF = 0.9 (typical good industrial)"""
    result = calculate_power_angle(0.9)
    assert result == pytest.approx(25.84193, rel=1e-4)


def test_calculate_power_angle_3_4_5_triangle():
    """Test with PF = 0.6 (3-4-5 triangle, angle = 53.13°)"""
    result = calculate_power_angle(0.6)
    assert result == pytest.approx(53.13010, rel=1e-4)


def test_calculate_power_angle_half():
    """Test with PF = 0.5 (angle = 60°)"""
    result = calculate_power_angle(0.5)
    assert result == pytest.approx(60.0, rel=1e-4)


def test_calculate_power_angle_invalid_pf_high():
    """Test with PF > 1.0 (invalid)"""
    result = calculate_power_angle(1.5)
    assert result is None


def test_calculate_power_angle_invalid_pf_negative():
    """Test with negative PF (invalid)"""
    result = calculate_power_angle(-0.5)
    assert result is None


def test_calculate_power_angle_zero():
    """Test with PF = 0 (angle = 90°)"""
    result = calculate_power_angle(0.0)
    assert result == pytest.approx(90.0, rel=1e-4)


def test_is_power_triangle_valid_perfect_3_4_5():
    """Test with perfect 3-4-5 triangle"""
    valid, details = is_power_triangle_valid(300, 400, 500, tolerance=0.02)
    assert valid is True
    assert details['calculated_kva'] == pytest.approx(500.0, rel=1e-9)
    assert details['meter_kva'] == 500
    assert details['deviation_pct'] == pytest.approx(0.0, abs=0.01)
    assert details['within_tolerance'] is True


def test_is_power_triangle_valid_within_tolerance():
    """Test with 1% deviation (within 2% tolerance)"""
    valid, details = is_power_triangle_valid(300, 400, 505, tolerance=0.02)
    assert valid is True
    assert details['calculated_kva'] == pytest.approx(500.0, rel=1e-9)
    assert details['meter_kva'] == 505
    assert details['deviation_pct'] == pytest.approx(1.0, abs=0.1)
    assert details['within_tolerance'] is True


def test_is_power_triangle_valid_outside_tolerance():
    """Test with 5% deviation (outside 2% tolerance)"""
    valid, details = is_power_triangle_valid(300, 400, 525, tolerance=0.02)
    assert valid is False
    assert details['calculated_kva'] == pytest.approx(500.0, rel=1e-9)
    assert details['meter_kva'] == 525
    assert details['deviation_pct'] == pytest.approx(4.76, abs=0.1)
    assert details['within_tolerance'] is False


def test_is_power_triangle_valid_perfect_pf():
    """Test with PF = 1.0 (zero reactive power)"""
    valid, details = is_power_triangle_valid(100, 0, 100, tolerance=0.02)
    assert valid is True
    assert details['deviation_pct'] == pytest.approx(0.0, abs=0.01)


def test_is_power_triangle_valid_tight_tolerance():
    """Test with very tight tolerance (0.5%)"""
    valid, details = is_power_triangle_valid(300, 400, 503, tolerance=0.005)
    assert valid is False
    assert details['deviation_pct'] == pytest.approx(0.6, abs=0.1)


def test_verify_power_readings_df_all_valid():
    """Test with all valid readings"""
    df = pd.DataFrame(
        {
            "Total kW": [300, 400, 500],
            "Total kVAr": [400, 300, 0],
            "Total kVA": [500, 500, 500],
            "Average PF": [0.6, 0.8, 1.0],
        }
    )

    result = verify_power_readings_df(df, tolerance=0.02)

    assert "calculated_kva" in result.columns
    assert "calculated_pf" in result.columns
    assert "kva_deviation_pct" in result.columns
    assert "pf_deviation_pct" in result.columns
    assert "is_valid" in result.columns
    assert result["is_valid"].all()


def test_verify_power_readings_df_some_invalid():
    """Test with mix of valid and invalid readings"""
    df = pd.DataFrame(
        {
            "Total kW": [300, 300],
            "Total kVAr": [400, 400],
            "Total kVA": [500, 550],  # Second reading off by 10%
            "Average PF": [0.6, 0.6],
        }
    )

    result = verify_power_readings_df(df, tolerance=0.02)

    assert result["is_valid"].iloc[0] == True
    assert result["is_valid"].iloc[1] == False
    assert result["kva_deviation_pct"].iloc[1] > 2.0


def test_verify_power_readings_df_missing_columns():
    """Test with missing required columns"""
    df = pd.DataFrame({"Total kW": [300], "Total kVAr": [400]})

    with pytest.raises(ValueError, match="required columns"):
        verify_power_readings_df(df)


def test_verify_power_readings_df_custom_columns():
    """Test with custom column names"""
    df = pd.DataFrame({"kW": [300], "kVAr": [400], "kVA": [500], "PF": [0.6]})

    result = verify_power_readings_df(df, kw_col="kW", kvar_col="kVAr", kva_col="kVA", pf_col="PF", tolerance=0.02)

    assert result["is_valid"].iloc[0] == True


def test_verify_power_readings_df_empty():
    """Test with empty DataFrame"""
    df = pd.DataFrame(columns=["Total kW", "Total kVAr", "Total kVA", "Average PF"])

    result = verify_power_readings_df(df, tolerance=0.02)

    assert len(result) == 0
    assert "is_valid" in result.columns
