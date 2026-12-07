# Power Factor Correction Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add power factor correction calculation functions to utils/calculations.py for capacitor sizing and cost savings analysis.

**Architecture:** Six pure functions in utils/calculations.py with comprehensive test coverage. Functions calculate capacitor requirements, kVA reduction, and financial savings using existing tariff structure.

**Tech Stack:** Python 3.13+, pytest, pandas, math (stdlib)

---

## File Structure

**Files to Create:**
- `tests/test_pf_correction.py` - Unit tests for power factor correction functions

**Files to Modify:**
- `utils/calculations.py` - Add 6 new PF correction functions (after existing power triangle functions)

---

## Task 1: Setup Test Infrastructure and First Function (calculate_capacitor_kvar_required)

**Files:**
- Create: `tests/test_pf_correction.py`
- Modify: `utils/calculations.py`

- [ ] **Step 1: Create test file with first failing test**

Create `tests/test_pf_correction.py`:

```python
"""
Unit tests for power factor correction calculation functions.
"""

import pytest
from utils.calculations import calculate_capacitor_kvar_required


def test_calculate_capacitor_kvar_required_known_value():
    """Test with known industrial example (300kW, 0.7→0.95 PF)"""
    result = calculate_capacitor_kvar_required(300, 0.7, 0.95)
    assert result == pytest.approx(204.08, rel=1e-2)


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
```

- [ ] **Step 2: Run test to verify it fails**

Run:
```bash
pytest tests/test_pf_correction.py::test_calculate_capacitor_kvar_required_known_value -v
```

Expected output:
```
ImportError: cannot import name 'calculate_capacitor_kvar_required' from 'utils.calculations'
```

- [ ] **Step 3: Implement calculate_capacitor_kvar_required function**

Add to `utils/calculations.py` (at the end of the file, after existing power triangle functions):

```python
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
        204.08  # Need ~204 kVAr capacitor
    """
    # Validate inputs
    if kw < 0:
        return None

    if pf_current <= 0 or pf_current > 1.0:
        return None

    if pf_target <= 0 or pf_target > 1.0:
        return None

    # Check correction direction (cannot reduce PF with capacitors)
    if pf_target < pf_current:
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
```

- [ ] **Step 4: Run all tests to verify they pass**

Run:
```bash
pytest tests/test_pf_correction.py -v
```

Expected output:
```
test_calculate_capacitor_kvar_required_known_value PASSED
test_calculate_capacitor_kvar_required_no_correction_needed PASSED
test_calculate_capacitor_kvar_required_current_better_than_target PASSED
test_calculate_capacitor_kvar_required_perfect_current_pf PASSED
test_calculate_capacitor_kvar_required_invalid_pf_direction PASSED
test_calculate_capacitor_kvar_required_negative_kw PASSED
test_calculate_capacitor_kvar_required_invalid_pf_range PASSED
test_calculate_capacitor_kvar_required_zero_kw PASSED
```

- [ ] **Step 5: Commit**

```bash
git add tests/test_pf_correction.py utils/calculations.py
git commit -m "feat: add calculate_capacitor_kvar_required function with tests

- Calculates capacitor size needed for PF improvement
- Validates inputs (non-negative kW, valid PF range)
- Returns None for invalid inputs, 0.0 if no correction needed
- Comprehensive test coverage (8 tests)"
```

---

## Task 2: Add calculate_kva_reduction Function

**Files:**
- Modify: `tests/test_pf_correction.py`
- Modify: `utils/calculations.py`

- [ ] **Step 1: Write failing tests**

Add to `tests/test_pf_correction.py`:

```python
from utils.calculations import calculate_kva_reduction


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
    """Test that downgrading PF returns None"""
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run:
```bash
pytest tests/test_pf_correction.py::test_calculate_kva_reduction_known_value -v
```

Expected output:
```
ImportError: cannot import name 'calculate_kva_reduction' from 'utils.calculations'
```

- [ ] **Step 3: Implement calculate_kva_reduction function**

Add to `utils/calculations.py` (after calculate_capacitor_kvar_required):

```python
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

    # Check correction direction
    if pf_target < pf_current:
        return None

    # No reduction if current PF >= target
    if pf_current >= pf_target:
        return 0.0

    # Calculate kVA before and after
    kva_before = kw / pf_current
    kva_after = kw / pf_target

    return kva_before - kva_after
```

- [ ] **Step 4: Run all tests to verify they pass**

Run:
```bash
pytest tests/test_pf_correction.py -v
```

Expected output: All 14 tests pass

- [ ] **Step 5: Commit**

```bash
git add tests/test_pf_correction.py utils/calculations.py
git commit -m "feat: add calculate_kva_reduction function with tests

- Calculates kVA savings from PF improvement
- Validates inputs and correction direction
- Returns 0.0 if no improvement, None if invalid
- Comprehensive test coverage (6 new tests)"
```

---

## Task 3: Add calculate_monthly_capacity_savings Function

**Files:**
- Modify: `tests/test_pf_correction.py`
- Modify: `utils/calculations.py`

- [ ] **Step 1: Write failing tests**

Add to `tests/test_pf_correction.py`:

```python
from utils.calculations import calculate_monthly_capacity_savings
from utils.tariffs import INDUSTRIAL_LEU_TARIFF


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
```

- [ ] **Step 2: Run tests to verify they fail**

Run:
```bash
pytest tests/test_pf_correction.py::test_calculate_monthly_capacity_savings_known_value -v
```

Expected output:
```
ImportError: cannot import name 'calculate_monthly_capacity_savings' from 'utils.calculations'
```

- [ ] **Step 3: Implement calculate_monthly_capacity_savings function**

Add to `utils/calculations.py`:

```python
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

    return monthly_savings
```

- [ ] **Step 4: Run all tests to verify they pass**

Run:
```bash
pytest tests/test_pf_correction.py -v
```

Expected output: All 19 tests pass

- [ ] **Step 5: Commit**

```bash
git add tests/test_pf_correction.py utils/calculations.py
git commit -m "feat: add calculate_monthly_capacity_savings function with tests

- Calculates monthly € savings from kVA reduction
- Uses INDUSTRIAL_LEU_TARIFF capacity charge rate
- Validates tariff structure and inputs
- Handles negative savings (PF degradation case)
- Comprehensive test coverage (5 new tests)"
```

---

## Task 4: Add calculate_annual_capacity_savings Function

**Files:**
- Modify: `tests/test_pf_correction.py`
- Modify: `utils/calculations.py`

- [ ] **Step 1: Write failing tests**

Add to `tests/test_pf_correction.py`:

```python
from utils.calculations import calculate_annual_capacity_savings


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
```

- [ ] **Step 2: Run tests to verify they fail**

Run:
```bash
pytest tests/test_pf_correction.py::test_calculate_annual_capacity_savings_known_value -v
```

Expected output:
```
ImportError: cannot import name 'calculate_annual_capacity_savings' from 'utils.calculations'
```

- [ ] **Step 3: Implement calculate_annual_capacity_savings function**

Add to `utils/calculations.py`:

```python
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
```

- [ ] **Step 4: Run all tests to verify they pass**

Run:
```bash
pytest tests/test_pf_correction.py -v
```

Expected output: All 22 tests pass

- [ ] **Step 5: Commit**

```bash
git add tests/test_pf_correction.py utils/calculations.py
git commit -m "feat: add calculate_annual_capacity_savings function with tests

- Wrapper around monthly savings (× 12)
- Propagates None from monthly calculation
- Simple implementation leveraging existing function
- Comprehensive test coverage (3 new tests)"
```

---

## Task 5: Add calculate_optimal_pf_target Function

**Files:**
- Modify: `tests/test_pf_correction.py`
- Modify: `utils/calculations.py`

- [ ] **Step 1: Write failing tests**

Add to `tests/test_pf_correction.py`:

```python
from utils.calculations import calculate_optimal_pf_target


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
```

- [ ] **Step 2: Run tests to verify they fail**

Run:
```bash
pytest tests/test_pf_correction.py::test_calculate_optimal_pf_target_default_range -v
```

Expected output:
```
ImportError: cannot import name 'calculate_optimal_pf_target' from 'utils.calculations'
```

- [ ] **Step 3: Implement calculate_optimal_pf_target function**

Add to `utils/calculations.py`:

```python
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
    best_ratio = -1  # Savings per kVAr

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
                    best_ratio = ratio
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
```

- [ ] **Step 4: Run all tests to verify they pass**

Run:
```bash
pytest tests/test_pf_correction.py -v
```

Expected output: All 27 tests pass

- [ ] **Step 5: Commit**

```bash
git add tests/test_pf_correction.py utils/calculations.py
git commit -m "feat: add calculate_optimal_pf_target function with tests

- Finds PF target that maximizes savings per kVAr
- Iterates 0.90-0.99 in 0.01 steps (configurable range)
- Returns optimal PF, kVAr needed, savings, and ratio
- Handles edge cases (already optimal, invalid inputs)
- Comprehensive test coverage (5 new tests)"
```

---

## Task 6: Add calculate_pf_correction_savings_df Function

**Files:**
- Modify: `tests/test_pf_correction.py`
- Modify: `utils/calculations.py`

- [ ] **Step 1: Write failing tests**

Add to `tests/test_pf_correction.py`:

```python
import pandas as pd
import numpy as np
from utils.calculations import calculate_pf_correction_savings_df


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
    assert result["kvar_required"].iloc[0] == pytest.approx(204.08, rel=1e-2)


def test_calculate_pf_correction_savings_df_with_nan():
    """Test DataFrame with NaN values"""
    df = pd.DataFrame({"Total kW": [300, np.nan, 500], "Average PF": [0.7, 0.75, np.nan]})

    result = calculate_pf_correction_savings_df(df, INDUSTRIAL_LEU_TARIFF, pf_target=0.95)

    # Rows with NaN should have NaN results
    assert pd.isna(result.iloc[1]["kvar_required"])
    assert pd.isna(result.iloc[2]["kvar_required"])

    # First row should have valid results
    assert result.iloc[0]["kvar_required"] == pytest.approx(204.08, rel=1e-2)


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
```

- [ ] **Step 2: Run tests to verify they fail**

Run:
```bash
pytest tests/test_pf_correction.py::test_calculate_pf_correction_savings_df_basic -v
```

Expected output:
```
ImportError: cannot import name 'calculate_pf_correction_savings_df' from 'utils.calculations'
```

- [ ] **Step 3: Implement calculate_pf_correction_savings_df function**

Add to `utils/calculations.py`:

```python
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
    result["kvar_required"] = result.apply(
        lambda row: (
            calculate_capacitor_kvar_required(row[kw_col], row[pf_col], pf_target)
            if pd.notna(row[kw_col]) and pd.notna(row[pf_col])
            else None
        ),
        axis=1,
    )

    # Calculate kVA before correction
    result["kva_before"] = result.apply(
        lambda row: (
            row[kw_col] / row[pf_col] if pd.notna(row[kw_col]) and pd.notna(row[pf_col]) and row[pf_col] > 0 else None
        ),
        axis=1,
    )

    # Calculate kVA after correction
    result["kva_after"] = result.apply(lambda row: row[kw_col] / pf_target if pd.notna(row[kw_col]) else None, axis=1)

    # Calculate kVA reduction
    result["kva_reduction"] = result.apply(
        lambda row: (
            calculate_kva_reduction(row[kw_col], row[pf_col], pf_target)
            if pd.notna(row[kw_col]) and pd.notna(row[pf_col])
            else None
        ),
        axis=1,
    )

    # Calculate monthly savings
    result["monthly_savings_eur"] = result.apply(
        lambda row: (
            calculate_monthly_capacity_savings(row["kva_before"], row["kva_after"], tariff)
            if pd.notna(row["kva_before"]) and pd.notna(row["kva_after"])
            else None
        ),
        axis=1,
    )

    # Calculate annual savings
    result["annual_savings_eur"] = result.apply(
        lambda row: row["monthly_savings_eur"] * 12 if pd.notna(row["monthly_savings_eur"]) else None, axis=1
    )

    return result
```

- [ ] **Step 4: Run all tests to verify they pass**

Run:
```bash
pytest tests/test_pf_correction.py -v
```

Expected output: All 33 tests pass

- [ ] **Step 5: Commit**

```bash
git add tests/test_pf_correction.py utils/calculations.py
git commit -m "feat: add calculate_pf_correction_savings_df function with tests

- DataFrame wrapper for batch PF correction analysis
- Adds 6 new columns: kvar, kva_before/after, reduction, savings
- Handles NaN values gracefully
- Validates required columns, raises ValueError if missing
- Configurable column names and target PF
- Comprehensive test coverage (6 new tests)"
```

---

## Task 7: Final Integration Testing and Code Quality

**Files:**
- Modify: `tests/test_pf_correction.py`
- Modify: `utils/calculations.py`

- [ ] **Step 1: Add integration test combining multiple functions**

Add to `tests/test_pf_correction.py`:

```python
def test_integration_full_workflow():
    """Test complete workflow: find optimal PF, size capacitor, calculate savings"""
    from utils.tariffs import INDUSTRIAL_LEU_TARIFF

    # Scenario: 300kW load at 0.7 PF
    kw = 300
    pf_current = 0.7

    # Step 1: Find optimal target PF
    optimal = calculate_optimal_pf_target(kw, pf_current, INDUSTRIAL_LEU_TARIFF)
    assert optimal is not None

    # Step 2: Use optimal PF to size capacitor
    kvar_needed = calculate_capacitor_kvar_required(kw, pf_current, optimal["optimal_pf"])
    assert kvar_needed == pytest.approx(optimal["kvar_required"], rel=1e-2)

    # Step 3: Calculate kVA reduction
    kva_reduction = calculate_kva_reduction(kw, pf_current, optimal["optimal_pf"])
    assert kva_reduction > 0

    # Step 4: Calculate savings
    kva_before = kw / pf_current
    kva_after = kw / optimal["optimal_pf"]
    annual_savings = calculate_annual_capacity_savings(kva_before, kva_after, INDUSTRIAL_LEU_TARIFF)
    assert annual_savings == pytest.approx(optimal["annual_savings"], rel=1e-2)


def test_integration_dataframe_workflow():
    """Test DataFrame workflow with real-world scenario"""
    from utils.tariffs import INDUSTRIAL_LEU_TARIFF

    # Create dataset with varying loads and PF
    df = pd.DataFrame(
        {
            "Total kW": [250, 300, 350, 400, 300],
            "Average PF": [0.65, 0.70, 0.75, 0.80, 0.85],
        }
    )

    # Calculate correction potential
    result = calculate_pf_correction_savings_df(df, INDUSTRIAL_LEU_TARIFF, pf_target=0.95)

    # All rows should have valid results
    assert result["kvar_required"].notna().all()
    assert result["annual_savings_eur"].notna().all()

    # Worse PF should require more correction
    assert result.iloc[0]["kvar_required"] > result.iloc[4]["kvar_required"]

    # Higher kW with same PF should require more correction
    assert result.iloc[3]["kvar_required"] > result.iloc[1]["kvar_required"]

    # Total annual savings should be sum of all rows
    total_annual = result["annual_savings_eur"].sum()
    assert total_annual > 0
```

- [ ] **Step 2: Run complete test suite**

Run:
```bash
pytest tests/test_pf_correction.py -v
```

Expected output: All 35 tests pass

- [ ] **Step 3: Run code quality checks**

Run:
```bash
# Format code
make format

# Run linting
make lint

# Type checking
make type-check
```

Expected: All checks pass

- [ ] **Step 4: Verify imports in calculations.py**

Ensure `utils/calculations.py` has necessary imports at top of file:

```python
import math

import pandas as pd
import logging

logger = logging.getLogger(__name__)
```

If `import math` is missing from the imports section, add it.

- [ ] **Step 5: Final commit**

```bash
git add tests/test_pf_correction.py utils/calculations.py
git commit -m "test: add integration tests for PF correction workflow

- Full workflow test (optimal finder → sizing → savings)
- DataFrame workflow test (batch processing)
- Validates function composition and data flow
- All 35 tests passing"
```

---

## Implementation Complete

**Summary:**
- ✅ 6 power factor correction functions in `utils/calculations.py`
- ✅ 35+ unit tests with comprehensive coverage
- ✅ Integration tests for complete workflows
- ✅ All code formatted and type-checked

**Files Modified:**
- `utils/calculations.py` - Added 6 PF correction functions (~200 lines)
- `tests/test_pf_correction.py` - Created with 35+ tests (~400 lines)

**Functions Implemented:**
1. `calculate_capacitor_kvar_required` - Capacitor sizing
2. `calculate_kva_reduction` - kVA savings calculation
3. `calculate_monthly_capacity_savings` - Monthly € savings
4. `calculate_annual_capacity_savings` - Annual € savings
5. `calculate_optimal_pf_target` - Optimal PF finder
6. `calculate_pf_correction_savings_df` - DataFrame batch processor

**Next Steps:**
- Functions ready to use in dashboard pages
- Consider adding PF correction calculator page (separate project)
- Monitor real-world usage and gather feedback
