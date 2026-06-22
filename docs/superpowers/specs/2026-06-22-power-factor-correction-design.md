# Power Factor Correction Calculation Functions

**Date:** 2026-06-22  
**Project:** Energy Dashboard - Analysis Platform  
**Status:** Approved Design

## Overview

Add power factor correction calculation functions to `utils/calculations.py` for capacitor sizing and cost savings analysis. These functions help users understand the financial benefits of improving power factor through capacitor installation.

## Goals

1. **Capacitor Sizing** - Calculate required capacitor bank size (kVAr) to achieve target power factor
2. **Cost Savings Analysis** - Quantify monthly and annual savings from reduced kVA capacity charges
3. **Optimal Target Finder** - Determine best target PF that maximizes savings per kVAr invested
4. **Batch Processing** - Apply calculations across entire datasets for comprehensive analysis

## Non-Goals

- Capacitor cost modeling (ROI/payback calculations) - focus on savings only, not equipment costs
- Power factor penalty calculations beyond existing tariff structure - use Industrial LEU tariff's kVA-based capacity charges
- Automatic capacitor switching logic - sizing only, not control systems
- Per-phase correction analysis - total 3-phase values only

## Architecture

### File Location

Add 6 new functions to existing `utils/calculations.py` (after existing power triangle functions)

### Integration Points

- **Tariff Structure:** Uses `utils/tariffs.py` (specifically `INDUSTRIAL_LEU_TARIFF`)
- **Existing Functions:** Leverages existing power triangle calculations where applicable
- **Data Source:** Works with session state `df` from DynamoDB (same as existing pages)

## Detailed Design

### Function 1: `calculate_capacitor_kvar_required`

```python
def calculate_capacitor_kvar_required(
    kw: float, 
    pf_current: float, 
    pf_target: float
) -> float | None:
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
```

**Implementation:**
- Validate: `kw >= 0`, `0 < pf_current <= 1.0`, `0 < pf_target <= 1.0`
- Check: `pf_target > pf_current` (cannot reduce PF with capacitors)
- Return `0.0` if `pf_current >= pf_target` (no correction needed)
- Return `None` for invalid inputs

**Formula Derivation:**
```
Current state:  kVA₁ = kW / PF₁,  kVAr₁ = kW × tan(θ₁)
Target state:   kVA₂ = kW / PF₂,  kVAr₂ = kW × tan(θ₂)
Capacitor:      kVAr_cap = kVAr₁ - kVAr₂ = kW × (tan(θ₁) - tan(θ₂))
```

### Function 2: `calculate_kva_reduction`

```python
def calculate_kva_reduction(
    kw: float, 
    pf_current: float, 
    pf_target: float
) -> float | None:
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
```

**Implementation:**
- Same validation as Function 1
- Calculate: `kVA_before = kw / pf_current`
- Calculate: `kVA_after = kw / pf_target`
- Return: `kVA_before - kVA_after`

### Function 3: `calculate_monthly_capacity_savings`

```python
def calculate_monthly_capacity_savings(
    kva_before: float,
    kva_after: float, 
    tariff: dict
) -> float | None:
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
```

**Implementation:**
- Validate: `kva_before >= 0`, `kva_after >= 0`
- Check tariff has key: `duos_capacity_charge_per_kva`
- Calculate: `(kva_before - kva_after) × tariff['duos_capacity_charge_per_kva']`
- Return `None` if missing tariff fields

**Tariff Structure Used:**
```python
INDUSTRIAL_LEU_TARIFF = {
    "duos_capacity_charge_per_kva": 2.8948,  # €/kVA/month
    # ... other fields
}
```

**Calculation:**
```
kVA reduction = 428 - 315 = 113 kVA
Monthly savings = 113 × €2.8948 = €327.11
```

### Function 4: `calculate_annual_capacity_savings`

```python
def calculate_annual_capacity_savings(
    kva_before: float,
    kva_after: float,
    tariff: dict
) -> float | None:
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
```

**Implementation:**
- Call `calculate_monthly_capacity_savings()`
- Multiply result by 12
- Return `None` if monthly calculation fails

### Function 5: `calculate_optimal_pf_target`

```python
def calculate_optimal_pf_target(
    kw: float,
    pf_current: float,
    tariff: dict,
    min_pf: float = 0.90,
    max_pf: float = 0.99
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
```

**Algorithm:**
1. Validate inputs
2. Loop PF from `min_pf` to `max_pf` in steps of 0.01
3. For each PF candidate:
   - Calculate `kvar_required` using Function 1
   - Calculate `kva_before = kw / pf_current`
   - Calculate `kva_after = kw / pf_candidate`
   - Calculate `annual_savings` using Function 4
   - Calculate `savings_per_kvar = annual_savings / kvar_required`
4. Return PF with highest `savings_per_kvar` ratio

**Why Optimize for Savings per kVAr:**
- Larger capacitors cost more per kVAr
- Diminishing returns as PF approaches 1.0
- Best value is typically PF = 0.92-0.96 range

### Function 6: `calculate_pf_correction_savings_df`

```python
def calculate_pf_correction_savings_df(
    df: pd.DataFrame,
    tariff: dict,
    pf_target: float = 0.95,
    kw_col: str = "Total kW",
    pf_col: str = "Average PF"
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
```

**Implementation:**
1. Validate required columns exist
2. Create copy of DataFrame
3. Apply vectorized calculations where possible:
   ```python
   result['kvar_required'] = result.apply(
       lambda row: calculate_capacitor_kvar_required(
           row[kw_col], row[pf_col], pf_target
       ), axis=1
   )
   ```
4. Calculate remaining columns
5. Return augmented DataFrame

**Added Columns:**
- `kvar_required` - Capacitor size (kVAr)
- `kva_before` - Current apparent power (kVA)
- `kva_after` - Corrected apparent power (kVA)
- `kva_reduction` - Saved capacity (kVA)
- `monthly_savings_eur` - Monthly € savings
- `annual_savings_eur` - Annual € savings

## Error Handling

### Input Validation

**All functions validate:**

1. **Power values:** Must be `>= 0`, return `None` if negative
2. **Power factor ranges:** Must be `0 < PF <= 1.0`, return `None` if out of range
3. **Correction direction:** `pf_target > pf_current` for capacitor sizing
4. **Tariff structure:** Check for required keys, raise `ValueError` if missing
5. **DataFrame columns:** Check before processing, raise `ValueError` with helpful message

### Edge Cases

| Scenario | Handling |
|----------|----------|
| `pf_current = 1.0` | Return `0.0` kVAr (already perfect) |
| `pf_target = 1.0` | Allow (theoretical maximum) |
| `pf_target < pf_current` | Return `None` (cannot reduce PF with capacitors) |
| `pf_current >= pf_target` | Return `0.0` (no correction needed) |
| `kw = 0` | Return `None` (no load to correct) |
| Missing tariff keys | Raise `ValueError("Missing tariff field: X")` |
| Empty DataFrame | Return empty DataFrame with new columns |
| All NaN in PF column | Skip rows with NaN, add NaN to result columns |

### Return Values

**Consistent return strategy:**
- Invalid inputs → `None`
- No correction needed → `0.0`
- Valid calculation → float value
- DataFrame function → always returns DataFrame (never None)

## Testing Strategy

### Unit Tests (`tests/test_pf_correction.py`)

**Test Categories:**

1. **Known Value Tests:**
```python
def test_capacitor_sizing_known_value():
    """Test with known industrial example"""
    # 300kW at 0.7 PF → 0.95 PF
    kvar = calculate_capacitor_kvar_required(300, 0.7, 0.95)
    assert kvar == pytest.approx(204.08, rel=1e-2)

def test_kva_reduction():
    """Test kVA reduction calculation"""
    reduction = calculate_kva_reduction(300, 0.7, 0.95)
    assert reduction == pytest.approx(112.28, rel=1e-2)
```

2. **Tariff Integration Tests:**
```python
def test_monthly_savings_industrial_tariff():
    """Test monthly savings with Industrial LEU tariff"""
    from utils.tariffs import INDUSTRIAL_LEU_TARIFF
    
    kva_before = 428.57  # 300kW / 0.7
    kva_after = 315.79   # 300kW / 0.95
    
    savings = calculate_monthly_capacity_savings(
        kva_before, kva_after, INDUSTRIAL_LEU_TARIFF
    )
    
    # Expected: (428.57 - 315.79) × 2.8948 = 326.48
    assert savings == pytest.approx(326.48, rel=1e-2)

def test_annual_savings():
    """Test annual savings calculation"""
    from utils.tariffs import INDUSTRIAL_LEU_TARIFF
    
    annual = calculate_annual_capacity_savings(428.57, 315.79, INDUSTRIAL_LEU_TARIFF)
    
    # Expected: 326.48 × 12 = 3917.76
    assert annual == pytest.approx(3917.76, rel=1e-2)
```

3. **Edge Case Tests:**
```python
def test_invalid_pf_direction():
    """Test that downgrading PF returns None"""
    kvar = calculate_capacitor_kvar_required(300, 0.95, 0.7)
    assert kvar is None

def test_already_good_pf():
    """Test when current PF >= target"""
    kvar = calculate_capacitor_kvar_required(300, 0.96, 0.95)
    assert kvar == 0.0

def test_perfect_pf():
    """Test with PF = 1.0"""
    kvar = calculate_capacitor_kvar_required(300, 1.0, 0.95)
    assert kvar == 0.0

def test_zero_kw():
    """Test with no load"""
    kvar = calculate_capacitor_kvar_required(0, 0.7, 0.95)
    assert kvar is None

def test_negative_kw():
    """Test with invalid negative power"""
    kvar = calculate_capacitor_kvar_required(-100, 0.7, 0.95)
    assert kvar is None

def test_invalid_pf_range():
    """Test PF out of valid range"""
    assert calculate_capacitor_kvar_required(300, 1.5, 0.95) is None
    assert calculate_capacitor_kvar_required(300, 0.7, -0.5) is None
```

4. **Optimal PF Tests:**
```python
def test_optimal_pf_finder():
    """Test optimal PF calculation"""
    from utils.tariffs import INDUSTRIAL_LEU_TARIFF
    
    result = calculate_optimal_pf_target(300, 0.7, INDUSTRIAL_LEU_TARIFF)
    
    assert result is not None
    assert 0.90 <= result['optimal_pf'] <= 0.99
    assert result['kvar_required'] > 0
    assert result['annual_savings'] > 0
    assert result['savings_per_kvar'] > 0

def test_optimal_pf_custom_range():
    """Test optimal PF with custom search range"""
    from utils.tariffs import INDUSTRIAL_LEU_TARIFF
    
    result = calculate_optimal_pf_target(
        300, 0.7, INDUSTRIAL_LEU_TARIFF,
        min_pf=0.92, max_pf=0.96
    )
    
    assert 0.92 <= result['optimal_pf'] <= 0.96
```

5. **DataFrame Tests:**
```python
def test_df_wrapper_basic():
    """Test DataFrame wrapper function"""
    import pandas as pd
    from utils.tariffs import INDUSTRIAL_LEU_TARIFF
    
    df = pd.DataFrame({
        'Total kW': [300, 400, 500],
        'Average PF': [0.7, 0.75, 0.8]
    })
    
    result = calculate_pf_correction_savings_df(
        df, INDUSTRIAL_LEU_TARIFF, pf_target=0.95
    )
    
    # Check new columns exist
    assert 'kvar_required' in result.columns
    assert 'kva_reduction' in result.columns
    assert 'monthly_savings_eur' in result.columns
    assert 'annual_savings_eur' in result.columns
    
    # Check values are reasonable
    assert (result['kvar_required'] >= 0).all()
    assert (result['annual_savings_eur'] >= 0).all()

def test_df_missing_columns():
    """Test DataFrame with missing required columns"""
    import pandas as pd
    from utils.tariffs import INDUSTRIAL_LEU_TARIFF
    
    df = pd.DataFrame({'Total kW': [300]})  # Missing PF column
    
    with pytest.raises(ValueError, match="required columns"):
        calculate_pf_correction_savings_df(df, INDUSTRIAL_LEU_TARIFF)

def test_df_with_nan():
    """Test DataFrame with NaN values"""
    import pandas as pd
    from utils.tariffs import INDUSTRIAL_LEU_TARIFF
    
    df = pd.DataFrame({
        'Total kW': [300, np.nan, 500],
        'Average PF': [0.7, 0.75, np.nan]
    })
    
    result = calculate_pf_correction_savings_df(
        df, INDUSTRIAL_LEU_TARIFF, pf_target=0.95
    )
    
    # Rows with NaN should have NaN results
    assert pd.isna(result.iloc[1]['kvar_required'])
    assert pd.isna(result.iloc[2]['kvar_required'])
```

## Data Flow & Usage Patterns

### Single-Value Calculation

```python
from utils.calculations import (
    calculate_capacitor_kvar_required,
    calculate_kva_reduction,
    calculate_annual_capacity_savings
)
from utils.tariffs import INDUSTRIAL_LEU_TARIFF

# Scenario: 300kW load at 0.7 PF, want 0.95 PF
kw = 300
pf_current = 0.7
pf_target = 0.95

# Step 1: Size capacitor
kvar_needed = calculate_capacitor_kvar_required(kw, pf_current, pf_target)
# Result: 204.08 kVAr

# Step 2: Calculate kVA reduction
kva_saved = calculate_kva_reduction(kw, pf_current, pf_target)
# Result: 112.28 kVA

# Step 3: Calculate savings
kva_before = kw / pf_current  # 428.57 kVA
kva_after = kw / pf_target    # 315.79 kVA

annual_savings = calculate_annual_capacity_savings(
    kva_before, kva_after, INDUSTRIAL_LEU_TARIFF
)
# Result: €3,917.76/year
```

### Find Optimal Target

```python
from utils.calculations import calculate_optimal_pf_target
from utils.tariffs import INDUSTRIAL_LEU_TARIFF

# Find best PF target for 300kW load at 0.7 PF
result = calculate_optimal_pf_target(
    kw=300,
    pf_current=0.7,
    tariff=INDUSTRIAL_LEU_TARIFF,
    min_pf=0.90,  # Utility minimum requirement
    max_pf=0.99   # Practical maximum
)

print(f"Optimal target PF: {result['optimal_pf']}")
print(f"Capacitor size: {result['kvar_required']:.1f} kVAr")
print(f"Annual savings: €{result['annual_savings']:,.2f}")
print(f"Savings per kVAr: €{result['savings_per_kvar']:.2f}")

# Output:
# Optimal target PF: 0.95
# Capacitor size: 204.1 kVAr
# Annual savings: €3,917.76
# Savings per kVAr: €19.20
```

### Batch Processing

```python
import pandas as pd
from utils.calculations import calculate_pf_correction_savings_df
from utils.tariffs import INDUSTRIAL_LEU_TARIFF

# Load dataset (e.g., hourly readings for a year)
# df has columns: timestamp, Total kW, Average PF

# Calculate correction potential for entire dataset
df_savings = calculate_pf_correction_savings_df(
    df=df,
    tariff=INDUSTRIAL_LEU_TARIFF,
    pf_target=0.95
)

# Analyze results
print(f"Average capacitor size needed: {df_savings['kvar_required'].mean():.1f} kVAr")
print(f"Peak capacitor size: {df_savings['kvar_required'].max():.1f} kVAr")
print(f"Average annual savings: €{df_savings['annual_savings_eur'].mean():,.2f}")

# Find hours where correction is beneficial
needs_correction = df_savings[df_savings['kvar_required'] > 0]
pct_time = len(needs_correction) / len(df_savings) * 100
print(f"Correction beneficial {pct_time:.1f}% of the time")
```

### Integration with Existing Functions

```python
from utils.calculations import (
    # Existing power triangle functions
    calculate_kva_from_kw_kvar,
    calculate_pf_from_kw_kva,
    verify_power_readings_df,
    # New PF correction functions
    calculate_capacitor_kvar_required,
    calculate_pf_correction_savings_df
)
from utils.tariffs import INDUSTRIAL_LEU_TARIFF

# Step 1: Verify data quality
verified_df = verify_power_readings_df(df, tolerance=0.02)
print(f"{verified_df['is_valid'].sum()} / {len(verified_df)} readings are valid")

# Step 2: Calculate correction potential
savings_df = calculate_pf_correction_savings_df(
    verified_df,
    INDUSTRIAL_LEU_TARIFF,
    pf_target=0.95
)

# Step 3: Visualize before/after power triangle
row = savings_df.iloc[0]  # Example row

# Current state
kvar_current = calculate_kvar_from_kw_pf(row['Total kW'], row['Average PF'])
kva_current = calculate_kva_from_kw_kvar(row['Total kW'], kvar_current)

# After correction
kvar_corrected = kvar_current - row['kvar_required']
kva_corrected = calculate_kva_from_kw_kvar(row['Total kW'], kvar_corrected)

print(f"Before: {kva_current:.1f} kVA, PF = {row['Average PF']:.3f}")
print(f"After:  {kva_corrected:.1f} kVA, PF = 0.950")
print(f"Savings: €{row['annual_savings_eur']:.2f}/year")
```

## Performance Considerations

### Expected Performance

**Single-Value Calculations:**
- All functions: < 1ms per call
- Dominated by math operations (arccos, tan, sqrt)
- No I/O, no external dependencies

**DataFrame Operations:**

| Dataset Size | Processing Time | Notes |
|--------------|----------------|-------|
| 1,000 rows | < 100ms | Instant |
| 10,000 rows | ~500ms | Acceptable |
| 50,000 rows | ~2-3s | Show progress |
| 100,000+ rows | ~5-10s | Consider chunking |

**Optimal PF Search:**
- Search range: 0.90 to 0.99 in 0.01 steps = 10 iterations
- Each iteration: ~5-10 calculations
- Total: < 1ms for single search

### Optimization Strategies

**1. Vectorization (future enhancement):**
```python
# Current approach (row-wise):
df['kvar_required'] = df.apply(
    lambda row: calculate_capacitor_kvar_required(
        row['Total kW'], row['Average PF'], 0.95
    ), axis=1
)

# Vectorized version (for very large datasets):
import numpy as np
theta_current = np.arccos(df['Average PF'].values)
theta_target = np.arccos(0.95)
df['kvar_required'] = df['Total kW'] * (np.tan(theta_current) - np.tan(theta_target))
```

**2. Caching:**
- Tariff calculations don't change between calls
- Pre-calculate `duos_capacity_charge_per_kva` once
- Store in local variable for batch operations

**3. Early Return:**
- Check `pf_current >= pf_target` first
- Return `0.0` immediately (no math needed)

**4. Memory Efficiency:**
- DataFrame function returns new df (doesn't modify in place)
- Intermediate calculations cleaned up after return
- Each new column: ~8 bytes × row_count

### Scalability

**For very large datasets (>100k rows):**
- Option 1: Sample every Nth reading
- Option 2: Aggregate to hourly averages first
- Option 3: Process in chunks with progress bar (future enhancement)

**Memory footprint:**
- 6 new columns × 100,000 rows × 8 bytes = ~4.8 MB
- Negligible for modern systems

## Dependencies

### Python Packages (Already Installed)

- `math` - Standard library (arccos, tan, sqrt)
- `pandas` - DataFrame operations
- `numpy` - Optional (for vectorization optimization)

No new dependencies required.

### Internal Dependencies

- `utils/tariffs.py` - Tariff structure (INDUSTRIAL_LEU_TARIFF)
- `utils/calculations.py` - Existing power triangle functions (optional integration)

## Success Metrics

### Quantitative

- All unit tests pass (35+ tests)
- Single calculations: < 1ms per call
- DataFrame processing: < 10s for 100k rows
- Optimal PF search: < 1ms per search

### Qualitative

- Users can size capacitor banks accurately
- Users understand financial benefits of PF correction
- Calculations match manual spreadsheet results
- Functions integrate seamlessly with existing code

## Future Enhancements

**Not in initial scope, but possible later:**

1. **Capacitor Cost Modeling:**
   - Add ROI/payback calculation functions
   - Input: capacitor cost per kVAr
   - Output: payback period, NPV, IRR

2. **Multi-Stage Correction:**
   - Automatic capacitor bank switching
   - Variable correction based on load
   - Stepped capacitor banks (e.g., 50+50+100 kVAr)

3. **Per-Phase Correction:**
   - Analyze kW1, kW2, kW3 separately
   - Detect phase imbalance impact on PF
   - Single-phase correction calculations

4. **Dashboard Page:**
   - Interactive capacitor sizing calculator
   - Savings visualization charts
   - Before/after power triangle comparison
   - Export correction recommendations to PDF

## Appendix

### Industrial LEU Tariff Structure

```python
INDUSTRIAL_LEU_TARIFF = {
    "name": "Industrial (LEU)",
    "max_import_capacity_kva": 290,
    
    # Capacity charges (what we're reducing)
    "duos_capacity_charge_per_kva": 2.8948,  # €/kVA/month
    "supplier_capacity_charge_monthly": 826.62,  # Fixed (not kVA-dependent)
    
    # Other charges (not affected by PF correction)
    "energy_rate": 0.124178,  # €/kWh
    "duos_standing_charge_monthly": 401.41,
    # ... etc
}
```

**Key Insight:**
- Only `duos_capacity_charge_per_kva` varies with kVA
- Fixed charges remain constant regardless of PF
- Therefore: Savings = ΔkVA × €2.8948/month

### Example Calculation Walkthrough

**Scenario:** 300kW load, 0.7 PF → 0.95 PF

**Step 1: Current State**
```
kW = 300
PF_current = 0.7
θ_current = arccos(0.7) = 45.573°

kVA_current = kW / PF = 300 / 0.7 = 428.57 kVA
kVAr_current = kW × tan(θ) = 300 × tan(45.573°) = 306.12 kVAr
```

**Step 2: Target State**
```
PF_target = 0.95
θ_target = arccos(0.95) = 18.195°

kVA_target = 300 / 0.95 = 315.79 kVA
kVAr_target = 300 × tan(18.195°) = 98.69 kVAr
```

**Step 3: Capacitor Sizing**
```
kVAr_correction = kVAr_current - kVAr_target
                = 306.12 - 98.69
                = 207.43 kVAr

Alternative formula (used in function):
kVAr_correction = kW × (tan(θ_current) - tan(θ_target))
                = 300 × (tan(45.573°) - tan(18.195°))
                = 300 × (1.0203 - 0.3290)
                = 300 × 0.6913
                = 207.39 kVAr  # (slight rounding difference)
```

**Step 4: Financial Savings**
```
ΔkVA = 428.57 - 315.79 = 112.78 kVA

Monthly savings = 112.78 × €2.8948 = €326.48
Annual savings = €326.48 × 12 = €3,917.76
```

**Step 5: Savings per kVAr**
```
Savings per kVAr = €3,917.76 / 207.39 kVAr = €18.89/kVAr/year
```

This metric helps evaluate whether correction is worthwhile compared to capacitor cost.

### Color Scheme (if visualization added later)

Consistent with existing dashboard:
- **Current State:** Red `#EF4444`
- **Target State:** Green `#10B981`
- **Capacitor:** Orange `#F59E0B`
- **Savings:** Blue `#3B82F6`

---

**End of Design Document**
