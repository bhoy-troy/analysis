# Power Factor Calculation & Verification System

**Date:** 2026-06-18  
**Project:** Energy Dashboard - Analysis Platform  
**Status:** Approved Design

## Overview

Add power triangle calculation functions to `utils/calculations.py` and create a new dashboard page (`10_⚡_Power_Triangle.py`) that provides interactive calculators, data verification, and educational content for understanding the relationships between kW, kVAr, kVA, and Power Factor.

## Goals

1. **Cross-verify meter readings** - Validate that DynamoDB energy data satisfies power triangle relationships
2. **Educational tool** - Help users understand power factor, reactive power, and electrical efficiency
3. **Interactive calculator** - Provide utilities for calculating missing values from known parameters
4. **Reusable functions** - Create calculation utilities that can be used across the dashboard

## Non-Goals

- Per-phase power triangle calculations (kW1/kW2/kW3) - can be added later if needed
- Automatic alerts/notifications on other pages - initial scope is manual verification only
- Power factor correction equipment recommendations - focus is on understanding, not prescriptive solutions
- Historical trending of power factor over time - analysis pages already cover this

## Architecture

### Component Structure

```
analysis/
├── utils/
│   └── calculations.py          # Extended with power functions
└── energy_dashboard/
    └── pages/
        └── 10_⚡_Power_Triangle.py  # New verification page
```

### Integration Points

- **Data Source:** Session state `df` from DynamoDB (columns: `Total kW`, `Total kVA`, `Total kVAr`, `Average PF`)
- **Dependencies:** Same as existing pages (Pandas, Plotly, Streamlit)
- **Session State:** Follows existing contract (`data_loaded`, `df`, `raw`)

## Detailed Design

### 1. Calculation Functions (`utils/calculations.py`)

All functions follow pure functional design - no side effects, no Streamlit dependencies.

#### Core Calculators

```python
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
```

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
```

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
```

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
```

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
```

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
```

#### Validation Functions

```python
def is_power_triangle_valid(
    kw: float, 
    kvar: float, 
    kva: float, 
    tolerance: float = 0.02
) -> tuple[bool, dict]:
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
        (True, {
            'calculated_kva': 500.0,
            'meter_kva': 500,
            'deviation_pct': 0.0,
            'within_tolerance': True,
            'formula_used': '√(300² + 400²) = 500'
        })
    """
```

```python
def verify_power_readings_df(
    df: pd.DataFrame,
    kw_col: str = "Total kW",
    kvar_col: str = "Total kVAr", 
    kva_col: str = "Total kVA",
    pf_col: str = "Average PF",
    tolerance: float = 0.02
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
        
    Example:
        >>> df_verified = verify_power_readings_df(df, tolerance=0.02)
        >>> invalid_readings = df_verified[~df_verified['is_valid']]
        >>> print(f"{len(invalid_readings)} readings failed verification")
    """
```

#### Error Handling

All functions implement:
- **Type validation:** Check inputs are numeric
- **Range validation:** 
  - Power values must be ≥ 0
  - Power factor must be 0 ≤ PF ≤ 1.0
- **Division by zero:** Return None when kVA = 0
- **Domain errors:** Return None for invalid square roots (kW > kVA)
- **NaN/None inputs:** Return None gracefully

### 2. Dashboard Page (`10_⚡_Power_Triangle.py`)

#### Page Structure

```
┌─────────────────────────────────────────────────┐
│ ⚡ Power Triangle Calculator & Verification     │
│ Verify electrical calculations and understand   │
│ the relationship between kW, kVAr, kVA, and PF │
├─────────────────────────────────────────────────┤
│                                                 │
│ [Tab: Calculate kVA] [Tab: Calculate PF]       │
│ [Tab: Calculate kVAr] [Tab: Calculate kW]      │
│                                                 │
│  Input: kW [____]  kVAr [____]                 │
│                                                 │
│  Results:                                       │
│  ✓ kVA = 500.0                                 │
│  ✓ Power Factor = 0.60                         │
│  ✓ Power Angle = 53.13°                        │
│                                                 │
│  Formula: kVA = √(kW² + kVAr²)                 │
│           kVA = √(300² + 400²) = 500           │
│                                                 │
├─────────────────────────────────────────────────┤
│ 📊 Verify Current Dataset                      │
│                                                 │
│ [Verify Data] button                           │
│ Tolerance: [====2%====] slider                 │
│                                                 │
│ Summary:                                        │
│  Total Readings: 1,234                         │
│  Valid: 1,198 (97.1%)                          │
│  Invalid: 36 (2.9%)                            │
│                                                 │
│ [Show only invalid readings] checkbox          │
│                                                 │
│ Detailed Results Table                         │
│ [Download Verification Report CSV]             │
│                                                 │
├─────────────────────────────────────────────────┤
│ 📐 Power Triangle Visualization                │
│                                                 │
│  [Interactive Plotly diagram]                  │
│                                                 │
├─────────────────────────────────────────────────┤
│ ℹ️ Understanding the Power Triangle (expander) │
└─────────────────────────────────────────────────┘
```

#### Section 1: Interactive Calculator (Tabs)

**Tab 1: Calculate kVA**
- Inputs: 
  - kW (number input)
  - kVAr (number input)
- Outputs (calculated in real-time):
  - kVA
  - Power Factor
  - Power Angle (θ)
- Shows formula with substituted values
- Mini power triangle diagram

**Tab 2: Calculate Power Factor**
- Inputs:
  - kW (number input)
  - kVA (number input)
- Outputs:
  - Power Factor
  - kVAr
  - Power Angle (θ)
- Warnings for PF < 0.9 (industrial penalty threshold)

**Tab 3: Calculate kVAr**
- Inputs (switchable):
  - Option A: kW + kVA
  - Option B: kW + PF
- Outputs:
  - kVAr
  - Power Angle (θ)
  - (Plus PF if using option A, or kVA if using option B)

**Tab 4: Calculate kW**
- Inputs:
  - kVA (number input)
  - Power Factor (number input, range 0-1.0)
- Outputs:
  - kW
  - kVAr
  - Power Angle (θ)

Each tab includes:
- Input validation with error messages
- Example values button (pre-fills with sample data)
- Clear/reset button

#### Section 2: Verify Current Dataset

**Prerequisites Check:**
```python
if "df" not in st.session_state or not st.session_state.get("data_loaded", False):
    st.error("⚠️ No data loaded. Please return to main page and load data first.")
    st.stop()
```

**Verification Flow:**
1. User clicks "Verify Data" button
2. Show progress spinner: "Analyzing {len(df)} readings..."
3. Call `verify_power_readings_df(df, tolerance=tolerance_value)`
4. Cache results in `st.session_state.verification_results`
5. Display summary metrics

**Summary Metrics (4 columns):**
- Total readings analyzed
- Valid readings count + percentage (green)
- Invalid readings count + percentage (red if >5%, orange if 1-5%)
- Average deviation percentage

**Tolerance Slider:**
- Range: 0.5% to 5%
- Default: 2%
- Real-time recalculation when changed

**Results Table:**
- Columns:
  - Timestamp
  - Meter kVA vs Calculated kVA (with deviation %)
  - Meter PF vs Calculated PF (with deviation %)
  - Status (✅ Valid / ❌ Invalid)
- Sortable by any column
- Filter checkbox: "Show only invalid readings"
- Highlight rows exceeding tolerance (red background)
- Pagination for large datasets (50 rows per page)

**Download Button:**
- Exports full verification results to CSV
- Includes all original columns plus verification columns
- Filename: `power_verification_{start_date}_{end_date}.csv`

**Performance Optimization:**
- For datasets >10,000 rows: Show progress bar during verification
- Cache verification results in session state
- Option to sample every Nth reading for very large datasets (>50,000 rows)

#### Section 3: Power Triangle Visualization

**Interactive Plotly Diagram:**

Visual representation using Plotly shapes/annotations:
- Right triangle with labeled sides:
  - Horizontal (adjacent): kW (blue)
  - Vertical (opposite): kVAr (red)
  - Hypotenuse: kVA (green)
- Power angle θ displayed with arc
- Values labeled on each side
- Grid background for scale reference

**Data Source for Visualization:**
- **Calculator mode:** Uses current tab inputs
- **Verification mode:** Shows selected row from table (click to update)
- **Default:** Uses average values from loaded dataset

**Phasor Diagram (Optional Enhancement):**
- Voltage phasor (reference, 0°)
- Current phasor (lagging by angle θ)
- Real and reactive components shown

#### Section 4: Educational Content (Expander)

**Content Structure:**

1. **What is the Power Triangle?**
   - Simple explanation with diagram
   - Real-world analogy (beer mug: beer = kW, foam = kVAr, mug = kVA)

2. **The Formulas:**
   ```
   kVA = √(kW² + kVAr²)
   PF = kW / kVA
   kVAr = √(kVA² - kW²)
   kW = kVA × PF
   θ = arccos(PF)
   ```

3. **Why Power Factor Matters:**
   - Financial impact (penalties for PF < 0.9 in Industrial LEU tariff)
   - Efficiency implications
   - Equipment stress and lifespan

4. **Understanding Deviations:**
   - Meter accuracy classes (0.5%, 1%, 2%)
   - Calculation rounding
   - Time synchronization between readings
   - When to investigate discrepancies

5. **Example Calculations:**
   - Worked example with real numbers
   - Show all formulas applied step-by-step

6. **Lagging vs Leading Power Factor:**
   - Inductive loads (motors, transformers) → lagging PF
   - Capacitive loads (power factor correction) → leading PF
   - Most industrial facilities have lagging PF

### 3. Data Flow

```
User Action              System Response                  State Change
───────────              ───────────────                  ────────────
Page load             → Check session_state.data_loaded → None (just validation)
                        Load df from session_state
                        
Enter values in       → Call calculate_kva_from_kw_kvar → Display results
calculator              validate inputs                    (ephemeral, no state)
                        
Click "Verify Data"   → Call verify_power_readings_df   → st.session_state
                        with current tolerance              .verification_results
                        Display summary + table            = results_df
                        
Adjust tolerance      → Recalculate from cached raw     → Update verification
slider                  verification DataFrame              display
                        
Click table row       → Update power triangle viz       → Update viz only
                        with row's values                  (ephemeral)
                        
Click "Download       → Generate CSV from                → Browser download
Report"                 verification_results
```

### 4. Error Handling & Edge Cases

#### Input Validation (Calculator)

| Scenario | Handling |
|----------|----------|
| Negative values | Show error: "Power values must be positive" |
| PF out of range (>1.0 or <0) | Show error: "Power Factor must be between 0 and 1.0" |
| kW > kVA | Show error: "Real power cannot exceed apparent power" |
| Zero kVA | Show error: "kVA cannot be zero" |
| Empty inputs | Disable calculation, show placeholder text |

#### DataFrame Verification

| Scenario | Handling |
|----------|----------|
| Missing columns | ValueError with message listing required columns |
| Empty DataFrame | Info message: "No data to verify" |
| All NaN in column | Warning: "Column X has no valid data (N rows skipped)" |
| Mixed valid/invalid | Process valid rows, count invalid separately |

#### Tolerance Edge Cases

| Scenario | Behavior |
|----------|----------|
| tolerance = 0 | Exact match required (unlikely to pass) |
| tolerance > 0.05 | Warning: "High tolerance may hide genuine issues" |
| Very small deviations (<0.01%) | Consider valid even if technically outside tolerance |

### 5. Testing Strategy

#### Unit Tests (`tests/test_calculations.py`)

```python
import pytest
from utils.calculations import (
    calculate_kva_from_kw_kvar,
    calculate_pf_from_kw_kva,
    is_power_triangle_valid,
)

def test_calculate_kva_3_4_5_triangle():
    """Test with known Pythagorean triple"""
    assert calculate_kva_from_kw_kvar(300, 400) == pytest.approx(500.0)

def test_calculate_pf_perfect_efficiency():
    """Test PF = 1.0 when kVAr = 0"""
    assert calculate_pf_from_kw_kva(100, 100) == pytest.approx(1.0)

def test_calculate_pf_zero_division():
    """Test division by zero handling"""
    assert calculate_pf_from_kw_kva(100, 0) is None

def test_power_triangle_valid():
    """Test validation with perfect triangle"""
    valid, details = is_power_triangle_valid(300, 400, 500, tolerance=0.02)
    assert valid is True
    assert details['deviation_pct'] == pytest.approx(0.0)

def test_power_triangle_invalid():
    """Test validation with incorrect values"""
    valid, details = is_power_triangle_valid(300, 400, 600, tolerance=0.02)
    assert valid is False
    assert details['deviation_pct'] > 2.0
```

#### Integration Tests (Manual Dashboard Testing)

1. **Calculator Accuracy:**
   - Enter known values (e.g., 300kW, 400kVAr)
   - Verify outputs: kVA=500, PF=0.6, θ≈53.13°
   - Test all four tabs

2. **Verification with Sample Data:**
   - Create test CSV with intentional discrepancies
   - Load into dashboard
   - Run verification
   - Confirm flagged rows match expected

3. **Edge Cases:**
   - Load dataset with all perfect readings (should pass 100%)
   - Load dataset with all invalid readings (should fail 100%)
   - Mixed dataset (should show percentage breakdown)

4. **Visual Verification:**
   - Power triangle diagram updates with calculator inputs
   - Angles and proportions look correct
   - Values labeled clearly

5. **Performance:**
   - Test with 1,000 rows (should be instant)
   - Test with 10,000 rows (should show progress bar)
   - Test with 50,000+ rows (should complete within reasonable time)

### 6. Known Limitations & Future Enhancements

#### Current Limitations

1. **Assumes Lagging Power Factor:**
   - Calculations assume inductive loads (typical for industrial)
   - Leading PF (capacitive) uses same formulas but different interpretation
   - Note added to educational section

2. **No Per-Phase Analysis:**
   - Calculations only for total (3-phase) values
   - Per-phase power triangle (kW1/kW2/kW3) not included
   - Can be added as future enhancement

3. **Manual Verification:**
   - User must click "Verify Data" button
   - No automatic alerts on other dashboard pages
   - Future: Add inline warnings when viewing other pages

4. **No Historical Tracking:**
   - Verification is snapshot of current loaded data
   - No trending of verification results over time
   - Future: Store verification history in DynamoDB

#### Future Enhancements

**Phase 2 (Post-Initial Release):**
- Add verification warnings to other pages (inline alerts)
- Per-phase power triangle calculations
- Automated verification on data load (optional setting)
- Export verification summary to PDF

**Phase 3 (Advanced Features):**
- Historical trending of power factor quality
- Anomaly detection using machine learning
- Power factor correction equipment sizing calculator
- Cost savings calculator for PF improvement

## Dependencies

### Python Packages (Already Installed)

- `pandas` - DataFrame operations
- `numpy` - Mathematical calculations (sqrt, arccos, tan)
- `plotly` - Interactive visualizations
- `streamlit` - Dashboard framework

No new dependencies required.

### External Data

- DynamoDB energy readings (existing)
- Session state from main app (existing)

## Performance Considerations

### Expected Performance

| Dataset Size | Verification Time | Notes |
|--------------|-------------------|-------|
| 1,000 rows | <1 second | Instant |
| 10,000 rows | 1-2 seconds | Show progress bar |
| 50,000 rows | 5-10 seconds | Offer sampling option |
| 100,000+ rows | 15+ seconds | Recommend date range filter |

### Optimization Strategies

1. **Vectorized Operations:** Use pandas/numpy vectorization (no Python loops)
2. **Caching:** Store verification results in session state
3. **Lazy Loading:** Run verification on button click, not page load
4. **Sampling:** For very large datasets, offer "verify every Nth reading" option
5. **Progress Feedback:** Show spinner/progress bar for operations >2 seconds

## Security & Privacy

### Data Security

- **No external API calls** - all calculations performed locally
- **No data persistence** - verification results stored only in session state
- **CSV downloads** - user-initiated, contains only their data

### Input Validation

- All user inputs sanitized before calculations
- Type checking prevents injection attacks
- Range validation prevents nonsensical results

## Deployment

### Rollout Plan

1. **Development:**
   - Implement functions in `utils/calculations.py`
   - Write unit tests
   - Create dashboard page

2. **Testing:**
   - Run unit tests
   - Manual testing with sample data
   - Code review

3. **Staging:**
   - Deploy to test environment
   - User acceptance testing
   - Performance validation

4. **Production:**
   - Merge to main branch
   - Deploy to production
   - Monitor for errors

### Rollback Plan

- Page is isolated (no changes to existing code)
- Can disable by removing from `pages/` directory
- Functions in `utils/calculations.py` are pure (no side effects)

## Success Metrics

### Qualitative

- ✅ Users can verify their meter readings
- ✅ Users understand power triangle relationships
- ✅ Calculator provides accurate results
- ✅ Educational content improves user knowledge

### Quantitative

- All unit tests pass
- Verification completes in <10 seconds for typical datasets
- <2% deviation considered valid (meter accuracy)
- Page loads without errors

## Open Questions

None - all design decisions finalized and approved.

## Appendix

### Power Triangle Reference

```
         kVA (Apparent Power)
        /|
       / |
      /  | kVAr (Reactive Power)
     /   |
    /θ   |
   /_____|
     kW (Real Power)

Relationships:
- kVA² = kW² + kVAr²
- PF = kW / kVA = cos(θ)
- tan(θ) = kVAr / kW
```

### Example Calculations

**Example 1: Industrial Load**
```
Given: kW = 270, kVAr = 130
Find: kVA, PF, θ

kVA = √(270² + 130²) = √(72,900 + 16,900) = √89,800 ≈ 299.7
PF = 270 / 299.7 ≈ 0.901
θ = arccos(0.901) ≈ 25.6°
```

**Example 2: Verification**
```
Meter Readings:
- kW = 245
- kVAr = 115
- kVA = 270 (from meter)
- PF = 0.91 (from meter)

Calculated:
- kVA = √(245² + 115²) = √73,250 ≈ 270.6
- PF = 245 / 270 ≈ 0.907

Deviations:
- kVA: (270.6 - 270) / 270 × 100 = 0.22% ✅ Valid
- PF: (0.907 - 0.91) / 0.91 × 100 = -0.33% ✅ Valid
```

### Color Scheme

Consistent with existing dashboard:
- **kW (Real Power):** Blue `#3B82F6`
- **kVAr (Reactive Power):** Red `#EF4444`
- **kVA (Apparent Power):** Green `#10B981`
- **Valid readings:** Green `#10B981`
- **Invalid readings:** Red `#EF4444`
- **Warning:** Orange `#F59E0B`

---

**End of Design Document**
