"""Tests for TOU variable energy rate helper."""

from utils.tariffs import INDUSTRIAL_LEU_TARIFF, get_time_of_day_category, variable_energy_rate_per_kwh


def test_tod_categories():
    assert get_time_of_day_category(9, INDUSTRIAL_LEU_TARIFF) == "peak"
    assert get_time_of_day_category(14, INDUSTRIAL_LEU_TARIFF) == "day"
    assert get_time_of_day_category(2, INDUSTRIAL_LEU_TARIFF) == "night"


def test_peak_rate_higher_than_day_and_night():
    peak = variable_energy_rate_per_kwh(9)
    day = variable_energy_rate_per_kwh(14)
    night = variable_energy_rate_per_kwh(2)
    assert peak > day > night
    assert night > 0
