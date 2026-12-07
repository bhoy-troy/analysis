# Power Factor Calculation & Verification Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add power triangle calculation functions and interactive verification dashboard page for validating electrical meter readings.

**Architecture:** Pure calculation functions in `utils/calculations.py` with comprehensive test coverage, new Streamlit page with 4-tab calculator, dataset verification, visualization, and educational content.

**Tech Stack:** Python 3.13+, Pandas, NumPy, Plotly, Streamlit, pytest

---

## File Structure

**Files to Create:**
- `tests/test_power_calculations.py` - Unit tests for power triangle functions
- `energy_dashboard/pages/10_⚡_Power_Triangle.py` - Interactive dashboard page

**Files to Modify:**
- `utils/calculations.py` - Add 8 new power calculation functions

---

## Task 1: Setup Test Infrastructure and First Function (calculate_kva_from_kw_kvar)

**Files:**
- Create: `tests/test_power_calculations.py`
- Modify: `utils/calculations.py`

- [ ] **Step 1: Create test file with first failing test**

Create `tests/test_power_calculations.py`:

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run:
```bash
pytest tests/test_power_calculations.py::test_calculate_kva_from_kw_kvar_3_4_5_triangle -v
```

Expected output:
```
ImportError: cannot import name 'calculate_kva_from_kw_kvar' from 'utils.calculations'
```

- [ ] **Step 3: Implement calculate_kva_from_kw_kvar function**

Add to `utils/calculations.py` (at the end of the file, after existing functions):

```python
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
    import math

    kva = math.sqrt(kw**2 + kvar**2)
    return kva
```

- [ ] **Step 4: Run all tests to verify they pass**

Run:
```bash
pytest tests/test_power_calculations.py -v
```

Expected output:
```
test_calculate_kva_from_kw_kvar_3_4_5_triangle PASSED
test_calculate_kva_from_kw_kvar_perfect_pf PASSED
test_calculate_kva_from_kw_kvar_negative_kw PASSED
test_calculate_kva_from_kw_kvar_negative_kvar PASSED
test_calculate_kva_from_kw_kvar_both_zero PASSED
```

- [ ] **Step 5: Commit**

```bash
git add tests/test_power_calculations.py utils/calculations.py
git commit -m "feat: add calculate_kva_from_kw_kvar function with tests

- Implements power triangle kVA calculation
- Validates inputs (non-negative values)
- Returns None for invalid inputs
- Includes comprehensive test coverage"
```

---

## Task 2: Add calculate_pf_from_kw_kva Function

**Files:**
- Modify: `tests/test_power_calculations.py`
- Modify: `utils/calculations.py`

- [ ] **Step 1: Write failing tests**

Add to `tests/test_power_calculations.py`:

```python
from utils.calculations import calculate_pf_from_kw_kva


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
```

- [ ] **Step 2: Run tests to verify they fail**

Run:
```bash
pytest tests/test_power_calculations.py::test_calculate_pf_from_kw_kva_typical -v
```

Expected output:
```
ImportError: cannot import name 'calculate_pf_from_kw_kva' from 'utils.calculations'
```

- [ ] **Step 3: Implement calculate_pf_from_kw_kva function**

Add to `utils/calculations.py` (after calculate_kva_from_kw_kvar):

```python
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
```

- [ ] **Step 4: Run all tests to verify they pass**

Run:
```bash
pytest tests/test_power_calculations.py -v
```

Expected output: All 11 tests pass

- [ ] **Step 5: Commit**

```bash
git add tests/test_power_calculations.py utils/calculations.py
git commit -m "feat: add calculate_pf_from_kw_kva function with tests

- Calculates power factor from kW and kVA
- Validates inputs and prevents division by zero
- Enforces physical constraint (kW <= kVA)
- Comprehensive test coverage"
```

---

## Task 3: Add calculate_kvar_from_kw_kva Function

**Files:**
- Modify: `tests/test_power_calculations.py`
- Modify: `utils/calculations.py`

- [ ] **Step 1: Write failing tests**

Add to `tests/test_power_calculations.py`:

```python
from utils.calculations import calculate_kvar_from_kw_kva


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
```

- [ ] **Step 2: Run tests to verify they fail**

Run:
```bash
pytest tests/test_power_calculations.py::test_calculate_kvar_from_kw_kva_3_4_5_triangle -v
```

Expected output:
```
ImportError: cannot import name 'calculate_kvar_from_kw_kva' from 'utils.calculations'
```

- [ ] **Step 3: Implement calculate_kvar_from_kw_kva function**

Add to `utils/calculations.py`:

```python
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

    import math

    kvar_squared = kva**2 - kw**2

    # Handle floating point precision issues
    if kvar_squared < 0:
        if kvar_squared > -1e-9:  # Very small negative due to rounding
            kvar_squared = 0
        else:
            return None

    kvar = math.sqrt(kvar_squared)
    return kvar
```

- [ ] **Step 4: Run all tests to verify they pass**

Run:
```bash
pytest tests/test_power_calculations.py -v
```

Expected output: All 16 tests pass

- [ ] **Step 5: Commit**

```bash
git add tests/test_power_calculations.py utils/calculations.py
git commit -m "feat: add calculate_kvar_from_kw_kva function with tests

- Calculates reactive power from kW and kVA
- Validates inputs and physical constraints
- Handles floating point precision
- Comprehensive test coverage"
```

---

## Task 4: Add calculate_kw_from_kva_pf Function

**Files:**
- Modify: `tests/test_power_calculations.py`
- Modify: `utils/calculations.py`

- [ ] **Step 1: Write failing tests**

Add to `tests/test_power_calculations.py`:

```python
from utils.calculations import calculate_kw_from_kva_pf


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
```

- [ ] **Step 2: Run tests to verify they fail**

Run:
```bash
pytest tests/test_power_calculations.py::test_calculate_kw_from_kva_pf_typical -v
```

Expected output:
```
ImportError: cannot import name 'calculate_kw_from_kva_pf' from 'utils.calculations'
```

- [ ] **Step 3: Implement calculate_kw_from_kva_pf function**

Add to `utils/calculations.py`:

```python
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
```

- [ ] **Step 4: Run all tests to verify they pass**

Run:
```bash
pytest tests/test_power_calculations.py -v
```

Expected output: All 22 tests pass

- [ ] **Step 5: Commit**

```bash
git add tests/test_power_calculations.py utils/calculations.py
git commit -m "feat: add calculate_kw_from_kva_pf function with tests

- Calculates real power from kVA and power factor
- Validates power factor range (0 to 1.0)
- Comprehensive test coverage"
```

---

## Task 5: Add calculate_kvar_from_kw_pf Function

**Files:**
- Modify: `tests/test_power_calculations.py`
- Modify: `utils/calculations.py`

- [ ] **Step 1: Write failing tests**

Add to `tests/test_power_calculations.py`:

```python
from utils.calculations import calculate_kvar_from_kw_pf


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
```

- [ ] **Step 2: Run tests to verify they fail**

Run:
```bash
pytest tests/test_power_calculations.py::test_calculate_kvar_from_kw_pf_3_4_5_triangle -v
```

Expected output:
```
ImportError: cannot import name 'calculate_kvar_from_kw_pf' from 'utils.calculations'
```

- [ ] **Step 3: Implement calculate_kvar_from_kw_pf function**

Add to `utils/calculations.py`:

```python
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

    import math

    # Special case: PF = 1.0 means zero reactive power
    if pf == 1.0:
        return 0.0

    # Calculate power angle (θ) in radians
    theta = math.acos(pf)

    # Calculate kVAr using tan(θ)
    kvar = kw * math.tan(theta)

    return kvar
```

- [ ] **Step 4: Run all tests to verify they pass**

Run:
```bash
pytest tests/test_power_calculations.py -v
```

Expected output: All 28 tests pass

- [ ] **Step 5: Commit**

```bash
git add tests/test_power_calculations.py utils/calculations.py
git commit -m "feat: add calculate_kvar_from_kw_pf function with tests

- Calculates reactive power from kW and power factor
- Uses trigonometric relationship (tan of power angle)
- Handles PF = 1.0 edge case
- Comprehensive test coverage"
```

---

## Task 6: Add calculate_power_angle Function

**Files:**
- Modify: `tests/test_power_calculations.py`
- Modify: `utils/calculations.py`

- [ ] **Step 1: Write failing tests**

Add to `tests/test_power_calculations.py`:

```python
from utils.calculations import calculate_power_angle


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
```

- [ ] **Step 2: Run tests to verify they fail**

Run:
```bash
pytest tests/test_power_calculations.py::test_calculate_power_angle_perfect_pf -v
```

Expected output:
```
ImportError: cannot import name 'calculate_power_angle' from 'utils.calculations'
```

- [ ] **Step 3: Implement calculate_power_angle function**

Add to `utils/calculations.py`:

```python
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

    import math

    # Calculate angle in radians
    theta_radians = math.acos(pf)

    # Convert to degrees
    theta_degrees = math.degrees(theta_radians)

    return theta_degrees
```

- [ ] **Step 4: Run all tests to verify they pass**

Run:
```bash
pytest tests/test_power_calculations.py -v
```

Expected output: All 35 tests pass

- [ ] **Step 5: Commit**

```bash
git add tests/test_power_calculations.py utils/calculations.py
git commit -m "feat: add calculate_power_angle function with tests

- Calculates power angle in degrees from power factor
- Uses arccos for conversion
- Returns degrees (0 to 90)
- Comprehensive test coverage"
```

---

## Task 7: Add is_power_triangle_valid Function

**Files:**
- Modify: `tests/test_power_calculations.py`
- Modify: `utils/calculations.py`

- [ ] **Step 1: Write failing tests**

Add to `tests/test_power_calculations.py`:

```python
from utils.calculations import is_power_triangle_valid


def test_is_power_triangle_valid_perfect_3_4_5():
    """Test with perfect 3-4-5 triangle"""
    valid, details = is_power_triangle_valid(300, 400, 500, tolerance=0.02)
    assert valid is True
    assert details["calculated_kva"] == pytest.approx(500.0, rel=1e-9)
    assert details["meter_kva"] == 500
    assert details["deviation_pct"] == pytest.approx(0.0, abs=0.01)
    assert details["within_tolerance"] is True


def test_is_power_triangle_valid_within_tolerance():
    """Test with 1% deviation (within 2% tolerance)"""
    valid, details = is_power_triangle_valid(300, 400, 505, tolerance=0.02)
    assert valid is True
    assert details["calculated_kva"] == pytest.approx(500.0, rel=1e-9)
    assert details["meter_kva"] == 505
    assert details["deviation_pct"] == pytest.approx(1.0, abs=0.1)
    assert details["within_tolerance"] is True


def test_is_power_triangle_valid_outside_tolerance():
    """Test with 5% deviation (outside 2% tolerance)"""
    valid, details = is_power_triangle_valid(300, 400, 525, tolerance=0.02)
    assert valid is False
    assert details["calculated_kva"] == pytest.approx(500.0, rel=1e-9)
    assert details["meter_kva"] == 525
    assert details["deviation_pct"] == pytest.approx(5.0, abs=0.1)
    assert details["within_tolerance"] is False


def test_is_power_triangle_valid_perfect_pf():
    """Test with PF = 1.0 (zero reactive power)"""
    valid, details = is_power_triangle_valid(100, 0, 100, tolerance=0.02)
    assert valid is True
    assert details["deviation_pct"] == pytest.approx(0.0, abs=0.01)


def test_is_power_triangle_valid_tight_tolerance():
    """Test with very tight tolerance (0.5%)"""
    valid, details = is_power_triangle_valid(300, 400, 503, tolerance=0.005)
    assert valid is False
    assert details["deviation_pct"] == pytest.approx(0.6, abs=0.1)
```

- [ ] **Step 2: Run tests to verify they fail**

Run:
```bash
pytest tests/test_power_calculations.py::test_is_power_triangle_valid_perfect_3_4_5 -v
```

Expected output:
```
ImportError: cannot import name 'is_power_triangle_valid' from 'utils.calculations'
```

- [ ] **Step 3: Implement is_power_triangle_valid function**

Add to `utils/calculations.py`:

```python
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
```

- [ ] **Step 4: Run all tests to verify they pass**

Run:
```bash
pytest tests/test_power_calculations.py -v
```

Expected output: All 40 tests pass

- [ ] **Step 5: Commit**

```bash
git add tests/test_power_calculations.py utils/calculations.py
git commit -m "feat: add is_power_triangle_valid function with tests

- Validates power triangle relationship
- Configurable tolerance (default 2%)
- Returns detailed validation results
- Comprehensive test coverage"
```

---

## Task 8: Add verify_power_readings_df Function

**Files:**
- Modify: `tests/test_power_calculations.py`
- Modify: `utils/calculations.py`

- [ ] **Step 1: Write failing tests**

Add to `tests/test_power_calculations.py`:

```python
import pandas as pd
from utils.calculations import verify_power_readings_df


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

    assert result["is_valid"].iloc[0] is True
    assert result["is_valid"].iloc[1] is False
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

    assert result["is_valid"].iloc[0] is True


def test_verify_power_readings_df_empty():
    """Test with empty DataFrame"""
    df = pd.DataFrame(columns=["Total kW", "Total kVAr", "Total kVA", "Average PF"])

    result = verify_power_readings_df(df, tolerance=0.02)

    assert len(result) == 0
    assert "is_valid" in result.columns
```

- [ ] **Step 2: Run tests to verify they fail**

Run:
```bash
pytest tests/test_power_calculations.py::test_verify_power_readings_df_all_valid -v
```

Expected output:
```
ImportError: cannot import name 'verify_power_readings_df' from 'utils.calculations'
```

- [ ] **Step 3: Implement verify_power_readings_df function**

Add to `utils/calculations.py`:

```python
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
    result["calculated_kva"] = result.apply(lambda row: calculate_kva_from_kw_kvar(row[kw_col], row[kvar_col]), axis=1)

    result["calculated_pf"] = result.apply(lambda row: calculate_pf_from_kw_kva(row[kw_col], row[kva_col]), axis=1)

    # Calculate deviations
    result["kva_deviation_pct"] = result.apply(
        lambda row: (
            abs(row["calculated_kva"] - row[kva_col]) / row[kva_col] * 100
            if row["calculated_kva"] is not None and row[kva_col] != 0
            else None
        ),
        axis=1,
    )

    result["pf_deviation_pct"] = result.apply(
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
```

- [ ] **Step 4: Run all tests to verify they pass**

Run:
```bash
pytest tests/test_power_calculations.py -v
```

Expected output: All 45 tests pass

- [ ] **Step 5: Commit**

```bash
git add tests/test_power_calculations.py utils/calculations.py
git commit -m "feat: add verify_power_readings_df function with tests

- Verifies power triangle and PF in DataFrame
- Configurable column names and tolerance
- Returns detailed validation results per row
- Comprehensive test coverage including edge cases"
```

---

## Task 9: Create Dashboard Page Structure and Session State Validation

**Files:**
- Create: `energy_dashboard/pages/10_⚡_Power_Triangle.py`

- [ ] **Step 1: Create page file with basic structure**

Create `energy_dashboard/pages/10_⚡_Power_Triangle.py`:

```python
"""
Power Triangle Calculator & Verification Page

Interactive calculators, data verification, and educational content
for understanding the relationships between kW, kVAr, kVA, and Power Factor.
"""

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# Add parent directory to path to import utils
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from utils.calculations import (
    calculate_kva_from_kw_kvar,
    calculate_pf_from_kw_kva,
    calculate_kvar_from_kw_kva,
    calculate_kw_from_kva_pf,
    calculate_kvar_from_kw_pf,
    calculate_power_angle,
    is_power_triangle_valid,
    verify_power_readings_df,
)

st.set_page_config(page_title="Power Triangle", page_icon="⚡", layout="wide")

# ── Session State Validation ──────────────────────────────────────────────────
if "data_loaded" not in st.session_state or not st.session_state.data_loaded:
    st.warning("⚠️ No data loaded. Calculator is available, but data verification requires loaded data.")
    st.info("👉 Return to the main page to load energy data for verification.")
    data_available = False
else:
    data_available = True
    df = st.session_state.df

# ── Page Header ───────────────────────────────────────────────────────────────
st.title("⚡ Power Triangle Calculator & Verification")
st.markdown(
    """
Verify electrical calculations and understand the relationship between:
- **kW (Real Power)** - Power doing actual work
- **kVAr (Reactive Power)** - Power oscillating in the system
- **kVA (Apparent Power)** - Total power supplied
- **PF (Power Factor)** - Ratio of real to apparent power (kW/kVA)
"""
)

st.markdown("---")

# Placeholder for sections (to be implemented in subsequent tasks)
st.info("🚧 Interactive calculator and verification sections coming in next steps...")
```

- [ ] **Step 2: Test page loads without errors**

Run:
```bash
streamlit run energy_dashboard/app.py
```

Navigate to "⚡ Power Triangle" page in sidebar.

Expected: Page displays header and warning message (no data loaded)

- [ ] **Step 3: Commit**

```bash
git add energy_dashboard/pages/10_⚡_Power_Triangle.py
git commit -m "feat: create power triangle dashboard page structure

- Basic page setup with imports
- Session state validation
- Page header and description
- Placeholder for future sections"
```

---

## Task 10: Implement Interactive Calculator - Tab 1 (Calculate kVA)

**Files:**
- Modify: `energy_dashboard/pages/10_⚡_Power_Triangle.py`

- [ ] **Step 1: Add interactive calculator section with Tab 1**

Replace the placeholder `st.info("🚧 ...")` line with:

```python
# ── Section 1: Interactive Calculator ────────────────────────────────────────
st.subheader("🧮 Interactive Calculator")
st.markdown("Calculate missing power values from known parameters.")

tab1, tab2, tab3, tab4 = st.tabs(["📊 Calculate kVA", "📈 Calculate PF", "⚡ Calculate kVAr", "🔋 Calculate kW"])

# ── Tab 1: Calculate kVA ──────────────────────────────────────────────────────
with tab1:
    st.markdown("### Calculate Apparent Power (kVA)")
    st.markdown("**Given:** Real Power (kW) and Reactive Power (kVAr)")
    st.markdown("**Formula:** kVA = √(kW² + kVAr²)")

    col1, col2 = st.columns(2)

    with col1:
        kw_input = st.number_input(
            "Real Power (kW)",
            min_value=0.0,
            value=300.0,
            step=10.0,
            key="tab1_kw",
            help="Enter the real power in kilowatts",
        )

    with col2:
        kvar_input = st.number_input(
            "Reactive Power (kVAr)",
            min_value=0.0,
            value=400.0,
            step=10.0,
            key="tab1_kvar",
            help="Enter the reactive power in kilovolt-amperes reactive",
        )

    # Calculate results
    if kw_input >= 0 and kvar_input >= 0:
        kva_result = calculate_kva_from_kw_kvar(kw_input, kvar_input)
        pf_result = calculate_pf_from_kw_kva(kw_input, kva_result) if kva_result else None
        angle_result = calculate_power_angle(pf_result) if pf_result else None

        st.markdown("---")
        st.markdown("### 📊 Results")

        col1, col2, col3 = st.columns(3)

        with col1:
            if kva_result is not None:
                st.metric("Apparent Power (kVA)", f"{kva_result:.2f}")
            else:
                st.error("❌ Invalid inputs")

        with col2:
            if pf_result is not None:
                st.metric("Power Factor", f"{pf_result:.3f}")
                if pf_result < 0.9:
                    st.warning("⚠️ PF < 0.9 may incur penalties")
            else:
                st.metric("Power Factor", "N/A")

        with col3:
            if angle_result is not None:
                st.metric("Power Angle (θ)", f"{angle_result:.2f}°")
            else:
                st.metric("Power Angle (θ)", "N/A")

        # Show calculation details
        if kva_result is not None:
            st.markdown("---")
            st.markdown("### 🔍 Calculation Details")
            st.code(
                f"""
Formula: kVA = √(kW² + kVAr²)

Substituting values:
  kVA = √({kw_input}² + {kvar_input}²)
  kVA = √({kw_input**2:.1f} + {kvar_input**2:.1f})
  kVA = √{kw_input**2 + kvar_input**2:.1f}
  kVA = {kva_result:.2f}

Power Factor:
  PF = kW / kVA = {kw_input} / {kva_result:.2f} = {pf_result:.3f}

Power Angle:
  θ = arccos(PF) = arccos({pf_result:.3f}) = {angle_result:.2f}°
                """,
                language="text",
            )

# Placeholder for remaining tabs
with tab2:
    st.info("🚧 Coming in next step...")

with tab3:
    st.info("🚧 Coming in next step...")

with tab4:
    st.info("🚧 Coming in next step...")

st.markdown("---")
st.info("🚧 Verification and visualization sections coming in next steps...")
```

- [ ] **Step 2: Test Tab 1 functionality**

Run:
```bash
streamlit run energy_dashboard/app.py
```

Test:
1. Navigate to Power Triangle page
2. Enter kW = 300, kVAr = 400
3. Verify results: kVA = 500, PF = 0.6, θ ≈ 53.13°
4. Change inputs and verify calculations update

Expected: Tab 1 works correctly, other tabs show placeholder

- [ ] **Step 3: Commit**

```bash
git add energy_dashboard/pages/10_⚡_Power_Triangle.py
git commit -m "feat: implement calculate kVA calculator tab

- Interactive inputs for kW and kVAr
- Real-time calculation of kVA, PF, and angle
- Detailed calculation breakdown
- Power factor warning for PF < 0.9"
```

---

## Task 11: Implement Interactive Calculator - Tab 2 (Calculate PF)

**Files:**
- Modify: `energy_dashboard/pages/10_⚡_Power_Triangle.py`

- [ ] **Step 1: Replace Tab 2 placeholder**

Replace `with tab2:` section placeholder with:

```python
# ── Tab 2: Calculate Power Factor ─────────────────────────────────────────────
with tab2:
    st.markdown("### Calculate Power Factor (PF)")
    st.markdown("**Given:** Real Power (kW) and Apparent Power (kVA)")
    st.markdown("**Formula:** PF = kW / kVA")

    col1, col2 = st.columns(2)

    with col1:
        kw_input_t2 = st.number_input(
            "Real Power (kW)",
            min_value=0.0,
            value=270.0,
            step=10.0,
            key="tab2_kw",
            help="Enter the real power in kilowatts",
        )

    with col2:
        kva_input_t2 = st.number_input(
            "Apparent Power (kVA)",
            min_value=0.0,
            value=300.0,
            step=10.0,
            key="tab2_kva",
            help="Enter the apparent power in kilovolt-amperes",
        )

    # Validate kW <= kVA
    if kw_input_t2 > kva_input_t2 and kva_input_t2 > 0:
        st.error("❌ Error: Real power (kW) cannot exceed apparent power (kVA)")
    elif kva_input_t2 == 0:
        st.error("❌ Error: kVA cannot be zero")
    else:
        # Calculate results
        pf_result_t2 = calculate_pf_from_kw_kva(kw_input_t2, kva_input_t2)
        kvar_result_t2 = calculate_kvar_from_kw_kva(kw_input_t2, kva_input_t2)
        angle_result_t2 = calculate_power_angle(pf_result_t2) if pf_result_t2 else None

        st.markdown("---")
        st.markdown("### 📊 Results")

        col1, col2, col3 = st.columns(3)

        with col1:
            if pf_result_t2 is not None:
                st.metric("Power Factor", f"{pf_result_t2:.3f}")
                if pf_result_t2 < 0.9:
                    st.warning("⚠️ PF < 0.9 may incur penalties")
                elif pf_result_t2 >= 0.95:
                    st.success("✅ Excellent power factor!")
            else:
                st.error("❌ Invalid inputs")

        with col2:
            if kvar_result_t2 is not None:
                st.metric("Reactive Power (kVAr)", f"{kvar_result_t2:.2f}")
            else:
                st.metric("Reactive Power (kVAr)", "N/A")

        with col3:
            if angle_result_t2 is not None:
                st.metric("Power Angle (θ)", f"{angle_result_t2:.2f}°")
            else:
                st.metric("Power Angle (θ)", "N/A")

        # Show calculation details
        if pf_result_t2 is not None:
            st.markdown("---")
            st.markdown("### 🔍 Calculation Details")
            st.code(
                f"""
Formula: PF = kW / kVA

Substituting values:
  PF = {kw_input_t2} / {kva_input_t2}
  PF = {pf_result_t2:.3f}

Reactive Power:
  kVAr = √(kVA² - kW²)
  kVAr = √({kva_input_t2}² - {kw_input_t2}²)
  kVAr = √({kva_input_t2**2:.1f} - {kw_input_t2**2:.1f})
  kVAr = √{kva_input_t2**2 - kw_input_t2**2:.1f}
  kVAr = {kvar_result_t2:.2f}

Power Angle:
  θ = arccos(PF) = arccos({pf_result_t2:.3f}) = {angle_result_t2:.2f}°
                """,
                language="text",
            )
```

- [ ] **Step 2: Test Tab 2 functionality**

Run:
```bash
streamlit run energy_dashboard/app.py
```

Test:
1. Navigate to Tab 2
2. Enter kW = 270, kVA = 300
3. Verify results: PF ≈ 0.9, kVAr ≈ 130.77, θ ≈ 25.84°
4. Test error: Enter kW = 400, kVA = 300
5. Verify error message appears

Expected: Tab 2 works correctly with validation

- [ ] **Step 3: Commit**

```bash
git add energy_dashboard/pages/10_⚡_Power_Triangle.py
git commit -m "feat: implement calculate power factor tab

- Interactive inputs for kW and kVA
- Input validation (kW <= kVA)
- Real-time calculation of PF, kVAr, and angle
- Status messages for PF quality
- Detailed calculation breakdown"
```

---

## Task 12: Implement Interactive Calculator - Tab 3 (Calculate kVAr)

**Files:**
- Modify: `energy_dashboard/pages/10_⚡_Power_Triangle.py`

- [ ] **Step 1: Replace Tab 3 placeholder**

Replace `with tab3:` section placeholder with:

```python
# ── Tab 3: Calculate Reactive Power ───────────────────────────────────────────
with tab3:
    st.markdown("### Calculate Reactive Power (kVAr)")

    # Option selector
    calc_option = st.radio(
        "Choose calculation method:",
        ["From kW and kVA", "From kW and Power Factor"],
        key="tab3_option",
        horizontal=True,
    )

    if calc_option == "From kW and kVA":
        st.markdown("**Given:** Real Power (kW) and Apparent Power (kVA)")
        st.markdown("**Formula:** kVAr = √(kVA² - kW²)")

        col1, col2 = st.columns(2)

        with col1:
            kw_input_t3 = st.number_input(
                "Real Power (kW)",
                min_value=0.0,
                value=300.0,
                step=10.0,
                key="tab3_kw_opt1",
            )

        with col2:
            kva_input_t3 = st.number_input(
                "Apparent Power (kVA)",
                min_value=0.0,
                value=500.0,
                step=10.0,
                key="tab3_kva",
            )

        # Validate
        if kw_input_t3 > kva_input_t3:
            st.error("❌ Error: Real power (kW) cannot exceed apparent power (kVA)")
        else:
            kvar_result_t3 = calculate_kvar_from_kw_kva(kw_input_t3, kva_input_t3)
            pf_result_t3 = calculate_pf_from_kw_kva(kw_input_t3, kva_input_t3)
            angle_result_t3 = calculate_power_angle(pf_result_t3) if pf_result_t3 else None

            st.markdown("---")
            st.markdown("### 📊 Results")

            col1, col2, col3 = st.columns(3)

            with col1:
                if kvar_result_t3 is not None:
                    st.metric("Reactive Power (kVAr)", f"{kvar_result_t3:.2f}")
                else:
                    st.error("❌ Invalid inputs")

            with col2:
                if pf_result_t3 is not None:
                    st.metric("Power Factor", f"{pf_result_t3:.3f}")
                else:
                    st.metric("Power Factor", "N/A")

            with col3:
                if angle_result_t3 is not None:
                    st.metric("Power Angle (θ)", f"{angle_result_t3:.2f}°")
                else:
                    st.metric("Power Angle (θ)", "N/A")

            if kvar_result_t3 is not None:
                st.markdown("---")
                st.markdown("### 🔍 Calculation Details")
                st.code(
                    f"""
Formula: kVAr = √(kVA² - kW²)

Substituting values:
  kVAr = √({kva_input_t3}² - {kw_input_t3}²)
  kVAr = √({kva_input_t3**2:.1f} - {kw_input_t3**2:.1f})
  kVAr = √{kva_input_t3**2 - kw_input_t3**2:.1f}
  kVAr = {kvar_result_t3:.2f}
                    """,
                    language="text",
                )

    else:  # From kW and Power Factor
        st.markdown("**Given:** Real Power (kW) and Power Factor (PF)")
        st.markdown("**Formula:** kVAr = kW × tan(arccos(PF))")

        col1, col2 = st.columns(2)

        with col1:
            kw_input_t3_opt2 = st.number_input(
                "Real Power (kW)",
                min_value=0.0,
                value=300.0,
                step=10.0,
                key="tab3_kw_opt2",
            )

        with col2:
            pf_input_t3 = st.number_input(
                "Power Factor",
                min_value=0.0,
                max_value=1.0,
                value=0.6,
                step=0.01,
                key="tab3_pf",
                format="%.3f",
            )

        kvar_result_t3_opt2 = calculate_kvar_from_kw_pf(kw_input_t3_opt2, pf_input_t3)
        kva_result_t3_opt2 = (
            calculate_kva_from_kw_kvar(kw_input_t3_opt2, kvar_result_t3_opt2) if kvar_result_t3_opt2 else None
        )
        angle_result_t3_opt2 = calculate_power_angle(pf_input_t3)

        st.markdown("---")
        st.markdown("### 📊 Results")

        col1, col2, col3 = st.columns(3)

        with col1:
            if kvar_result_t3_opt2 is not None:
                st.metric("Reactive Power (kVAr)", f"{kvar_result_t3_opt2:.2f}")
            else:
                st.error("❌ Invalid inputs")

        with col2:
            if kva_result_t3_opt2 is not None:
                st.metric("Apparent Power (kVA)", f"{kva_result_t3_opt2:.2f}")
            else:
                st.metric("Apparent Power (kVA)", "N/A")

        with col3:
            if angle_result_t3_opt2 is not None:
                st.metric("Power Angle (θ)", f"{angle_result_t3_opt2:.2f}°")
            else:
                st.metric("Power Angle (θ)", "N/A")

        if kvar_result_t3_opt2 is not None:
            st.markdown("---")
            st.markdown("### 🔍 Calculation Details")
            st.code(
                f"""
Formula: kVAr = kW × tan(arccos(PF))

Substituting values:
  θ = arccos({pf_input_t3:.3f}) = {angle_result_t3_opt2:.2f}°
  kVAr = {kw_input_t3_opt2} × tan({angle_result_t3_opt2:.2f}°)
  kVAr = {kvar_result_t3_opt2:.2f}

Apparent Power:
  kVA = √(kW² + kVAr²) = √({kw_input_t3_opt2}² + {kvar_result_t3_opt2:.2f}²)
  kVA = {kva_result_t3_opt2:.2f}
                """,
                language="text",
            )
```

- [ ] **Step 2: Test Tab 3 functionality**

Run:
```bash
streamlit run energy_dashboard/app.py
```

Test:
1. Navigate to Tab 3
2. Test Option 1: kW = 300, kVA = 500
3. Verify: kVAr = 400, PF = 0.6
4. Switch to Option 2: kW = 300, PF = 0.6
5. Verify: kVAr = 400, kVA = 500

Expected: Both options work correctly

- [ ] **Step 3: Commit**

```bash
git add energy_dashboard/pages/10_⚡_Power_Triangle.py
git commit -m "feat: implement calculate kVAr tab with dual options

- Two calculation methods (from kVA or from PF)
- Radio button to switch between methods
- Real-time calculations for both approaches
- Detailed calculation breakdowns
- Input validation"
```

---

## Task 13: Implement Interactive Calculator - Tab 4 (Calculate kW)

**Files:**
- Modify: `energy_dashboard/pages/10_⚡_Power_Triangle.py`

- [ ] **Step 1: Replace Tab 4 placeholder**

Replace `with tab4:` section placeholder with:

```python
# ── Tab 4: Calculate Real Power ───────────────────────────────────────────────
with tab4:
    st.markdown("### Calculate Real Power (kW)")
    st.markdown("**Given:** Apparent Power (kVA) and Power Factor (PF)")
    st.markdown("**Formula:** kW = kVA × PF")

    col1, col2 = st.columns(2)

    with col1:
        kva_input_t4 = st.number_input(
            "Apparent Power (kVA)",
            min_value=0.0,
            value=500.0,
            step=10.0,
            key="tab4_kva",
            help="Enter the apparent power in kilovolt-amperes",
        )

    with col2:
        pf_input_t4 = st.number_input(
            "Power Factor",
            min_value=0.0,
            max_value=1.0,
            value=0.9,
            step=0.01,
            key="tab4_pf",
            format="%.3f",
            help="Enter the power factor (0 to 1.0)",
        )

    # Calculate results
    kw_result_t4 = calculate_kw_from_kva_pf(kva_input_t4, pf_input_t4)
    kvar_result_t4 = calculate_kvar_from_kw_pf(kw_result_t4, pf_input_t4) if kw_result_t4 else None
    angle_result_t4 = calculate_power_angle(pf_input_t4)

    st.markdown("---")
    st.markdown("### 📊 Results")

    col1, col2, col3 = st.columns(3)

    with col1:
        if kw_result_t4 is not None:
            st.metric("Real Power (kW)", f"{kw_result_t4:.2f}")
        else:
            st.error("❌ Invalid inputs")

    with col2:
        if kvar_result_t4 is not None:
            st.metric("Reactive Power (kVAr)", f"{kvar_result_t4:.2f}")
        else:
            st.metric("Reactive Power (kVAr)", "N/A")

    with col3:
        if angle_result_t4 is not None:
            st.metric("Power Angle (θ)", f"{angle_result_t4:.2f}°")
        else:
            st.metric("Power Angle (θ)", "N/A")

    # Show calculation details
    if kw_result_t4 is not None:
        st.markdown("---")
        st.markdown("### 🔍 Calculation Details")
        st.code(
            f"""
Formula: kW = kVA × PF

Substituting values:
  kW = {kva_input_t4} × {pf_input_t4:.3f}
  kW = {kw_result_t4:.2f}

Reactive Power:
  θ = arccos(PF) = arccos({pf_input_t4:.3f}) = {angle_result_t4:.2f}°
  kVAr = kW × tan(θ)
  kVAr = {kw_result_t4:.2f} × tan({angle_result_t4:.2f}°)
  kVAr = {kvar_result_t4:.2f}

Verification:
  kVA = √(kW² + kVAr²)
  kVA = √({kw_result_t4:.2f}² + {kvar_result_t4:.2f}²)
  kVA = {calculate_kva_from_kw_kvar(kw_result_t4, kvar_result_t4):.2f}
            """,
            language="text",
        )
```

- [ ] **Step 2: Test Tab 4 functionality**

Run:
```bash
streamlit run energy_dashboard/app.py
```

Test:
1. Navigate to Tab 4
2. Enter kVA = 500, PF = 0.9
3. Verify results: kW = 450, kVAr ≈ 217.94, θ ≈ 25.84°
4. Test with PF = 1.0
5. Verify: kW = 500, kVAr = 0

Expected: Tab 4 works correctly, all 4 tabs functional

- [ ] **Step 3: Commit**

```bash
git add energy_dashboard/pages/10_⚡_Power_Triangle.py
git commit -m "feat: implement calculate kW tab

- Interactive inputs for kVA and PF
- Real-time calculation of kW, kVAr, and angle
- Detailed calculation breakdown with verification
- Completes all 4 calculator tabs"
```

---

## Task 14: Implement Verify Current Dataset Section

**Files:**
- Modify: `energy_dashboard/pages/10_⚡_Power_Triangle.py`

- [ ] **Step 1: Replace verification placeholder**

Replace the last `st.info("🚧 Verification...")` line with:

```python
# ── Section 2: Verify Current Dataset ─────────────────────────────────────────
st.markdown("---")
st.subheader("📊 Verify Current Dataset")

if not data_available:
    st.info("📋 Load energy data from the main page to verify meter readings.")
else:
    st.markdown(
        """
    Verify that your meter readings satisfy the power triangle relationship.
    Deviations may indicate meter calibration issues or data quality problems.
    """
    )

    # Tolerance slider
    tolerance = (
        st.slider(
            "Tolerance (%)",
            min_value=0.5,
            max_value=5.0,
            value=2.0,
            step=0.1,
            help="Acceptable deviation percentage (typical meter accuracy: 0.5-2%)",
        )
        / 100
    )

    # Verify button
    if st.button("🔍 Verify Data", type="primary", use_container_width=True):
        with st.spinner(f"Analyzing {len(df)} readings..."):
            # Check for required columns
            required_cols = ["Total kW", "Total kVAr", "Total kVA", "Average PF"]
            missing = [col for col in required_cols if col not in df.columns]

            if missing:
                st.error(f"❌ Missing required columns: {', '.join(missing)}")
                st.info(
                    "Required columns: Total kW, Total kVAr, Total kVA, Average PF. "
                    "Check that your data includes power factor measurements."
                )
            else:
                # Run verification
                verified_df = verify_power_readings_df(df, tolerance=tolerance)

                # Cache results
                st.session_state.verification_results = verified_df

                # Calculate summary statistics
                total_readings = len(verified_df)
                valid_readings = verified_df["is_valid"].sum()
                invalid_readings = total_readings - valid_readings
                valid_pct = (valid_readings / total_readings * 100) if total_readings > 0 else 0

                avg_kva_dev = verified_df["kva_deviation_pct"].mean()
                avg_pf_dev = verified_df["pf_deviation_pct"].mean()

                # Display summary
                st.markdown("### 📈 Verification Summary")

                col1, col2, col3, col4 = st.columns(4)

                with col1:
                    st.metric("Total Readings", f"{total_readings:,}")

                with col2:
                    st.metric(
                        "Valid Readings",
                        f"{valid_readings:,}",
                        delta=f"{valid_pct:.1f}%",
                        delta_color="normal",
                    )

                with col3:
                    invalid_pct = 100 - valid_pct
                    st.metric(
                        "Invalid Readings",
                        f"{invalid_readings:,}",
                        delta=f"{invalid_pct:.1f}%",
                        delta_color="inverse",
                    )

                with col4:
                    st.metric("Avg Deviation", f"{avg_kva_dev:.2f}%")

                # Status message
                if invalid_pct > 5:
                    st.error(
                        f"🚨 {invalid_pct:.1f}% of readings failed verification. "
                        "Investigate meter calibration or data quality issues."
                    )
                elif invalid_pct > 1:
                    st.warning(
                        f"⚠️ {invalid_pct:.1f}% of readings have discrepancies. "
                        "Minor deviations detected - monitor for trends."
                    )
                else:
                    st.success(f"✅ {valid_pct:.1f}% of readings are valid. Data quality is excellent!")

    # Display cached results if available
    if "verification_results" in st.session_state:
        verified_df = st.session_state.verification_results

        st.markdown("---")
        st.markdown("### 📋 Detailed Results")

        # Filter toggle
        show_invalid_only = st.checkbox("Show only invalid readings", value=False)

        if show_invalid_only:
            display_df = verified_df[~verified_df["is_valid"]].copy()
        else:
            display_df = verified_df.copy()

        # Format for display
        if len(display_df) > 0:
            # Select columns to display
            display_cols = [
                "timestamp",
                "Total kW",
                "Total kVA",
                "calculated_kva",
                "kva_deviation_pct",
                "Average PF",
                "calculated_pf",
                "pf_deviation_pct",
                "is_valid",
            ]

            # Filter to existing columns
            display_cols = [col for col in display_cols if col in display_df.columns]

            st.dataframe(
                display_df[display_cols]
                .style.format(
                    {
                        "Total kW": "{:.2f}",
                        "Total kVA": "{:.2f}",
                        "calculated_kva": "{:.2f}",
                        "kva_deviation_pct": "{:.2f}%",
                        "Average PF": "{:.3f}",
                        "calculated_pf": "{:.3f}",
                        "pf_deviation_pct": "{:.2f}%",
                    }
                )
                .applymap(
                    lambda x: "background-color: #ffcccc" if x == False else "",
                    subset=["is_valid"] if "is_valid" in display_df.columns else [],
                ),
                use_container_width=True,
                height=400,
            )

            st.markdown(f"Showing {len(display_df):,} of {len(verified_df):,} readings")

            # Download button
            csv = display_df.to_csv(index=False)
            st.download_button(
                label="📥 Download Verification Report (CSV)",
                data=csv,
                file_name=f"power_verification_{st.session_state.start_date}_{st.session_state.end_date}.csv",
                mime="text/csv",
                use_container_width=True,
            )
        else:
            st.info("No invalid readings found!" if show_invalid_only else "No data to display")

st.markdown("---")
st.info("🚧 Visualization and educational sections coming in next steps...")
```

- [ ] **Step 2: Test verification functionality**

Run:
```bash
streamlit run energy_dashboard/app.py
```

Test:
1. Load data from main page first
2. Navigate to Power Triangle page
3. Adjust tolerance slider
4. Click "Verify Data" button
5. Check summary statistics
6. Toggle "Show only invalid readings"
7. Download CSV report

Expected: Verification runs and displays results

- [ ] **Step 3: Commit**

```bash
git add energy_dashboard/pages/10_⚡_Power_Triangle.py
git commit -m "feat: implement dataset verification section

- Tolerance slider for configurable validation
- Summary statistics with color-coded metrics
- Detailed results table with filtering
- CSV export functionality
- Status messages based on data quality"
```

---

## Task 15: Implement Power Triangle Visualization

**Files:**
- Modify: `energy_dashboard/pages/10_⚡_Power_Triangle.py`

- [ ] **Step 1: Add visualization section**

Replace the last `st.info("🚧 Visualization...")` line with:

```python
# ── Section 3: Power Triangle Visualization ───────────────────────────────────
st.markdown("---")
st.subheader("📐 Power Triangle Visualization")

st.markdown(
    """
Visual representation of the power triangle relationship.
The right triangle shows how real power (kW), reactive power (kVAr),
and apparent power (kVA) relate geometrically.
"""
)

# Use values from Tab 1 calculator or dataset average
if data_available and len(df) > 0:
    use_data = st.radio(
        "Visualization source:",
        ["Calculator values (Tab 1)", "Dataset average"],
        key="viz_source",
        horizontal=True,
    )

    if use_data == "Dataset average":
        viz_kw = df["Total kW"].mean()
        viz_kvar = df["Total kVAr"].mean()
        viz_kva = df["Total kVA"].mean()
        viz_pf = df["Average PF"].mean()
    else:
        # Use Tab 1 values
        viz_kw = kw_input
        viz_kvar = kvar_input
        viz_kva = kva_result if kva_result else 0
        viz_pf = pf_result if pf_result else 0
else:
    # Use Tab 1 values
    viz_kw = kw_input
    viz_kvar = kvar_input
    viz_kva = kva_result if kva_result else 0
    viz_pf = pf_result if pf_result else 0

# Calculate angle
viz_angle = calculate_power_angle(viz_pf) if viz_pf and viz_pf > 0 else 0

# Create power triangle visualization
fig_triangle = go.Figure()

# Add triangle shape (right triangle)
fig_triangle.add_trace(
    go.Scatter(
        x=[0, viz_kw, viz_kw, 0],
        y=[0, 0, viz_kvar, 0],
        fill="toself",
        fillcolor="rgba(59, 130, 246, 0.1)",
        line={"color": "rgba(59, 130, 246, 0)", "width": 0},
        showlegend=False,
        hoverinfo="skip",
    )
)

# Add kW line (horizontal - blue)
fig_triangle.add_trace(
    go.Scatter(
        x=[0, viz_kw],
        y=[0, 0],
        mode="lines+text",
        line={"color": "#3B82F6", "width": 4},
        text=["", f"kW = {viz_kw:.1f}"],
        textposition="bottom center",
        textfont={"size": 14, "color": "#3B82F6"},
        name="Real Power (kW)",
        showlegend=True,
    )
)

# Add kVAr line (vertical - red)
fig_triangle.add_trace(
    go.Scatter(
        x=[viz_kw, viz_kw],
        y=[0, viz_kvar],
        mode="lines+text",
        line={"color": "#EF4444", "width": 4},
        text=["", f"kVAr = {viz_kvar:.1f}"],
        textposition="middle right",
        textfont={"size": 14, "color": "#EF4444"},
        name="Reactive Power (kVAr)",
        showlegend=True,
    )
)

# Add kVA line (hypotenuse - green)
fig_triangle.add_trace(
    go.Scatter(
        x=[0, viz_kw],
        y=[0, viz_kvar],
        mode="lines+text",
        line={"color": "#10B981", "width": 4},
        text=["", f"kVA = {viz_kva:.1f}"],
        textposition="top center",
        textfont={"size": 14, "color": "#10B981"},
        name="Apparent Power (kVA)",
        showlegend=True,
    )
)

# Add angle arc annotation
import math
import numpy as np

if viz_angle > 0:
    # Create arc for angle
    arc_radius = min(viz_kw, viz_kvar) * 0.2
    arc_angles = np.linspace(0, math.radians(viz_angle), 30)
    arc_x = arc_radius * np.cos(arc_angles)
    arc_y = arc_radius * np.sin(arc_angles)

    fig_triangle.add_trace(
        go.Scatter(
            x=arc_x,
            y=arc_y,
            mode="lines",
            line={"color": "#F59E0B", "width": 2, "dash": "dot"},
            showlegend=False,
            hoverinfo="skip",
        )
    )

    # Add angle label
    label_angle = math.radians(viz_angle / 2)
    label_x = arc_radius * 1.5 * math.cos(label_angle)
    label_y = arc_radius * 1.5 * math.sin(label_angle)

    fig_triangle.add_annotation(
        x=label_x,
        y=label_y,
        text=f"θ = {viz_angle:.1f}°",
        showarrow=False,
        font={"size": 12, "color": "#F59E0B"},
    )

# Update layout
max_val = max(viz_kw, viz_kvar, viz_kva)
margin = max_val * 0.1

fig_triangle.update_layout(
    xaxis={
        "title": "Real Power (kW)",
        "range": [-margin, max_val + margin],
        "showgrid": True,
        "gridcolor": "lightgray",
    },
    yaxis={
        "title": "Reactive Power (kVAr)",
        "range": [-margin, max_val + margin],
        "showgrid": True,
        "gridcolor": "lightgray",
        "scaleanchor": "x",
        "scaleratio": 1,
    },
    height=500,
    hovermode="closest",
    legend={
        "orientation": "h",
        "yanchor": "bottom",
        "y": -0.2,
        "xanchor": "center",
        "x": 0.5,
    },
)

st.plotly_chart(fig_triangle, use_container_width=True)

# Display values
col1, col2, col3, col4 = st.columns(4)
col1.metric("kW", f"{viz_kw:.2f}")
col2.metric("kVAr", f"{viz_kvar:.2f}")
col3.metric("kVA", f"{viz_kva:.2f}")
col4.metric("PF", f"{viz_pf:.3f}")

st.markdown("---")
st.info("🚧 Educational content section coming in next step...")
```

- [ ] **Step 2: Test visualization**

Run:
```bash
streamlit run energy_dashboard/app.py
```

Test:
1. Check visualization with calculator values
2. Load data and switch to "Dataset average"
3. Verify triangle proportions look correct
4. Check angle arc and labels

Expected: Interactive triangle visualization displays correctly

- [ ] **Step 3: Commit**

```bash
git add energy_dashboard/pages/10_⚡_Power_Triangle.py
git commit -m "feat: implement power triangle visualization

- Interactive Plotly right triangle diagram
- Color-coded lines for kW, kVAr, kVA
- Power angle arc with label
- Source selector (calculator vs dataset average)
- Responsive scaling and proportions"
```

---

## Task 16: Implement Educational Content Section

**Files:**
- Modify: `energy_dashboard/pages/10_⚡_Power_Triangle.py`

- [ ] **Step 1: Replace final placeholder with educational content**

Replace the last `st.info("🚧 Educational...")` line with:

```python
# ── Section 4: Educational Content ────────────────────────────────────────────
st.markdown("---")

with st.expander("ℹ️ Understanding the Power Triangle", expanded=False):
    st.markdown(
        """
    ## What is the Power Triangle?

    The **power triangle** is a visual representation of the relationship between three types of electrical power
    in AC (alternating current) systems:

    - **Real Power (kW)** - Power that performs actual work (runs motors, lights, computers)
    - **Reactive Power (kVAr)** - Power that oscillates between source and load, required for magnetic fields
    - **Apparent Power (kVA)** - Total power supplied by the utility (combination of real and reactive)

    ### The Mathematical Relationship

    These three quantities form a right triangle, following the Pythagorean theorem:

    ```
    kVA² = kW² + kVAr²
    ```

    This means:
    - **kVA** is the hypotenuse (longest side)
    - **kW** is the adjacent side (horizontal)
    - **kVAr** is the opposite side (vertical)
    - **Power Angle (θ)** is the angle between kW and kVA

    ### Power Factor

    **Power Factor (PF)** is the ratio of real power to apparent power:

    ```
    PF = kW / kVA = cos(θ)
    ```

    - **PF = 1.0** (100%) - Perfect efficiency, no reactive power (kVAr = 0)
    - **PF = 0.9** (90%) - Good industrial standard
    - **PF < 0.9** - May incur utility penalties in many tariffs

    ### Why Power Factor Matters

    **Financial Impact:**
    - Many utilities charge penalties for low power factor (<0.9)
    - Industrial LEU tariff includes capacity charges based on kVA, not kW
    - Improving PF from 0.7 to 0.95 can save 10-20% on electricity bills

    **Operational Impact:**
    - Low PF means higher current for the same real power
    - Higher current causes more heating in cables and transformers
    - Equipment must be oversized to handle apparent power (kVA) rather than real power (kW)
    - Reduced system capacity and efficiency

    ### Real-World Analogy: The Beer Mug

    Imagine ordering a beer:
    - **kW (Real Power)** = Actual beer (what you want)
    - **kVAr (Reactive Power)** = Foam on top (necessary but not useful)
    - **kVA (Apparent Power)** = Total mug contents (what you pay for)
    - **Power Factor** = Beer / (Beer + Foam)

    A perfect pour (PF = 1.0) gives you all beer, no foam.
    A poor pour (PF = 0.6) means 40% of your mug is foam!

    ### Common Causes of Low Power Factor

    **Inductive Loads (Lagging PF):**
    - Electric motors (especially when lightly loaded)
    - Transformers
    - Fluorescent lighting with magnetic ballasts
    - Welding equipment
    - Induction furnaces

    **How to Improve Power Factor:**
    - Install power factor correction capacitors
    - Replace oversized motors with properly sized ones
    - Use variable frequency drives (VFDs) on motors
    - Avoid running motors at no-load or light-load
    - Replace old magnetic ballasts with electronic ones

    ### Understanding Deviations in Verification

    When verifying meter readings, small deviations are normal:

    **Acceptable Deviations (< 2%):**
    - Meter accuracy class (typically 0.5% to 2% for industrial meters)
    - Rounding differences in calculations
    - Time synchronization between measurements
    - Floating-point precision in calculations

    **Investigate if Deviation > 2%:**
    - Meter calibration issues
    - Faulty current transformers (CTs) or voltage transformers (VTs)
    - Data transmission errors
    - Meter settings or configuration problems

    ### Lagging vs Leading Power Factor

    **Lagging Power Factor (Most Common):**
    - Caused by inductive loads (motors, transformers)
    - Current lags behind voltage
    - Positive kVAr
    - Most industrial facilities have lagging PF

    **Leading Power Factor (Less Common):**
    - Caused by capacitive loads (over-corrected systems, long cables)
    - Current leads voltage
    - Can be represented as negative kVAr
    - Usually indicates too much power factor correction

    ### Example Calculations

    **Example 1: Typical Industrial Load**
    ```
    Given: kW = 270, kVAr = 130

    Calculate kVA:
      kVA = √(270² + 130²)
      kVA = √(72,900 + 16,900)
      kVA = √89,800
      kVA ≈ 299.7

    Calculate PF:
      PF = 270 / 299.7
      PF ≈ 0.901 (90.1%)

    Calculate Power Angle:
      θ = arccos(0.901)
      θ ≈ 25.6°
    ```

    **Example 2: Verifying Meter Readings**
    ```
    Meter Readings:
      - kW = 245
      - kVAr = 115
      - kVA = 270 (from meter)
      - PF = 0.91 (from meter)

    Calculated Values:
      - kVA = √(245² + 115²) = 270.6
      - PF = 245 / 270 = 0.907

    Deviations:
      - kVA: |270.6 - 270| / 270 × 100 = 0.22% ✅ Valid
      - PF: |0.907 - 0.91| / 0.91 × 100 = 0.33% ✅ Valid

    Conclusion: Readings are consistent within tolerance.
    ```

    ### Key Takeaways

    1. ✅ **Power triangle relationship**: kVA² = kW² + kVAr²
    2. ✅ **Power factor**: PF = kW / kVA (aim for ≥0.9)
    3. ✅ **Low PF costs money**: Higher kVA charges, equipment oversizing
    4. ✅ **Verification tolerance**: ±2% is typical for industrial meters
    5. ✅ **Improve PF**: Capacitors, VFDs, proper motor sizing

    ---

    **📚 Further Reading:**
    - Industrial tariffs often include kVA-based charges
    - Check your utility contract for power factor penalty clauses
    - Power factor correction can provide 1-3 year payback period
    """
    )

st.markdown("---")
st.success("✅ Power Triangle Calculator & Verification - Complete")
```

- [ ] **Step 2: Test educational content**

Run:
```bash
streamlit run energy_dashboard/app.py
```

Test:
1. Scroll to bottom
2. Expand educational content
3. Verify all sections display correctly
4. Check formatting and readability

Expected: Complete educational content displays

- [ ] **Step 3: Commit**

```bash
git add energy_dashboard/pages/10_⚡_Power_Triangle.py
git commit -m "feat: implement educational content section

- Comprehensive power triangle explanation
- Real-world beer mug analogy
- Formulas with worked examples
- Power factor importance and costs
- Troubleshooting guidance
- Lagging vs leading PF explanation"
```

---

## Task 17: Final Integration Testing and Documentation

**Files:**
- Modify: `README.md` (add note about new page)
- Modify: `energy_dashboard/pages/10_⚡_Power_Triangle.py` (final polish)

- [ ] **Step 1: End-to-end testing**

Run complete test suite:

```bash
# Run all unit tests
pytest tests/test_power_calculations.py -v

# Start dashboard
streamlit run energy_dashboard/app.py
```

Manual testing checklist:
- [ ] All 4 calculator tabs work correctly
- [ ] Input validation catches errors
- [ ] Verification runs on loaded data
- [ ] Tolerance slider affects results
- [ ] CSV download works
- [ ] Visualization updates correctly
- [ ] Educational content displays
- [ ] Page works without data loaded (calculator only)
- [ ] Page works with data loaded (all features)

- [ ] **Step 2: Update README**

Add to `README.md` under energy dashboard section:

```markdown
### New Features

**Power Triangle Calculator & Verification** (Page 10)
- Interactive calculators for kW, kVA, kVAr, and Power Factor
- Dataset verification to validate meter readings
- Power triangle visualization
- Educational content on power factor and electrical efficiency
```

- [ ] **Step 3: Run code quality checks**

```bash
# Format code
make format

# Run linting
make lint

# Type checking
make type-check
```

Fix any issues reported.

- [ ] **Step 4: Final commit**

```bash
git add README.md energy_dashboard/pages/10_⚡_Power_Triangle.py
git commit -m "feat: finalize power triangle implementation

- Complete integration testing
- Update documentation
- Code quality checks passed
- All features functional"
```

- [ ] **Step 5: Create summary of changes**

Document what was implemented:

```bash
git log --oneline --graph --decorate HEAD~17..HEAD
```

Expected: 17 commits showing incremental TDD implementation

---

## Implementation Complete

**Summary:**
- ✅ 8 power calculation functions in `utils/calculations.py`
- ✅ 45+ unit tests with comprehensive coverage
- ✅ Interactive dashboard page with 4-tab calculator
- ✅ Dataset verification with tolerance controls
- ✅ Power triangle visualization
- ✅ Educational content
- ✅ All code formatted and type-checked

**Files Modified:**
- `utils/calculations.py` - Added 8 power functions
- `tests/test_power_calculations.py` - Created with 45+ tests
- `energy_dashboard/pages/10_⚡_Power_Triangle.py` - New page (600+ lines)
- `README.md` - Updated documentation

**Next Steps:**
- Run dashboard and verify functionality
- Test with real energy data
- Gather user feedback
- Consider future enhancements (per-phase analysis, historical trending)
