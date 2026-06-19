# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Supermarket and Factory analysis system with two independent Streamlit applications sharing common utilities:
- **Refrigeration Dashboard** - Multi-page temperature monitoring for cabinet health analysis
- **Energy Dashboard** - Multi-page energy consumption monitoring with authentication, uses modbus data retrieved from registers in an electrical meter.

## Running Applications

```bash
# Refrigeration cabinet analysis (no auth)
streamlit run refrigeration_dashboard/app.py

# Energy monitoring (requires login: energy/energy)
streamlit run energy_dashboard/app.py
```

## Development Commands

```bash
# Setup
make install          # Production dependencies
make install-dev      # Dev dependencies + pre-commit hooks

# Code quality (run before committing)
make format          # Black + isort auto-formatting
make lint            # Ruff linting
make lint-fix        # Auto-fix linting issues
make type-check      # mypy type checking
make security-check  # Bandit + safety scan
make all             # Format + lint + type-check + security

# Cleanup
make clean           # Remove __pycache__, .pytest_cache, etc.
```

## Architecture

### Two-App Structure

This is **not** a monolithic Streamlit app with tabs. Two separate `streamlit run` processes:

**refrigeration_dashboard/**
- `app.py` - Main entry point, handles data loading & cabinet selection
- `pages/` - Multi-page navigation (01-08), auto-discovered by Streamlit
- Data flow: API → session state → pages access via `st.session_state.df`

**energy_dashboard/**
- `app.py` - Main entry point with authentication, data loading & configuration
- `pages/` - Multi-page navigation (01-08), auto-discovered by Streamlit
- Authentication check runs before any content renders
- Data flow: DynamoDB → session state → pages access via `st.session_state.df`

**utils/** (shared)
- `refrigeration.py` - Refrigeration API client (premises, units, readings)
- `dynamodb.py` - DynamoDB client for energy meter data
- `tariffs.py` - Energy tariff configurations (Energia Industrial LEU)
- `calculations.py` - Temperature analysis algorithms (cooling cycles, defrost detection, health scores)

### Session State Contract (Refrigeration Dashboard)

Pages depend on main app setting these in `st.session_state`:
- `df` - Main DataFrame with temperature readings
- `data_loaded` - Boolean flag
- `selected_cabinet` - Currently selected cabinet name
- `is_freezer` - Boolean (affects thresholds in calculations)
- `premises_name`, `start_datetime`, `end_datetime` - Context for loaded data

All pages validate `data_loaded` and show error message if false. Main app loads data on button click and sets these variables before rerun.

### Session State Contract (Energy Dashboard)

Pages depend on main app setting these in `st.session_state`:
- `df` - Main DataFrame with pivoted energy metrics (kW, kVA, kVAr, PF)
- `raw` - Raw unpivoted data from DynamoDB
- `data_loaded` - Boolean flag
- `MIC` - Maximum Import Capacity (kW)
- `demand_warning_pct` - Demand warning threshold percentage
- `pf_target` - Power factor target (0.90 default)
- `start_date`, `end_date` - Date range for loaded data

All pages validate `data_loaded` and show error message if false. Main app loads data on page load (after authentication) and sets these variables.

### API Integration

**Refrigeration API** (utils/refrigeration.py):
- Uses Token-based auth from `REFRIGERATION_API_TOKEN` env var
- Two separate hosts: main API (premises/units) + readings API (time-series data)
- Automatic pagination handling via `_fetch_paginated_results()`
- 31-day max date range limitation (API constraint)
- Readings endpoint returns generator, not list

**DynamoDB** (utils/dynamodb.py):
- Energy meter data from Rayleigh RIF-400 Modbus registers
- Single fixed gateway ID: `69a58037-ff2b-5a9c-8fe2-9adf3d3b08a2`
- Boto3 client with scan/query operations
- Collects 16 metrics including phase-specific data:
  - Totals: kW, kVA, kVAr, PF
  - Per-phase power: kW1, kW2, kW3
  - Per-phase currents: I1, I2, I3
  - Per-phase voltages: V1-N, V2-N, V3-N
  - Additional: Frequency, Neutral Current

### Caching Strategy

Refrigeration dashboard uses `@st.cache_data` with tiered TTLs:
- Premises: 24 hours (rarely changes)
- Units: 24 hours (relatively stable)  
- Readings: 1 hour (updates frequently)

Cache keys include all parameters. Changing date range = new cache entry.

### Data Transformation

API readings → standardized DataFrame schema:
```python
{
    'timestamp': datetime,           # Converted from Unix timestamp
    'temperature_celsius': float,
    'cabinet': str,                  # Unit description from API
    'name_label': str,              # '{cabinet}_temperature'
    'unit_id': str,                 # API identifier
    'date': date,                   # Derived from timestamp
    'week': int, 'year': int
}
```

This schema matches legacy CSV format, so all analysis pages work unchanged.

### Dashboard Pages

**Refrigeration Dashboard Pages** (`refrigeration_dashboard/pages/`):
1. **01_📊_Overview.py** - Summary stats, time-series charts, key metrics
2. **02_🔄_Cooling_Cycles.py** - Peak detection, cycle duration analysis
3. **03_❄️_Defrost_Cycles.py** - Defrost event detection, recovery time
4. **04_📈_Temperature_Trends.py** - Rolling averages, trend analysis
5. **05_🎯_Time_in_Range.py** - Temperature range compliance analysis
6. **06_🏥_Health_Score.py** - Overall cabinet health scoring
7. **07_🔍_Multi_Cabinet_Comparison.py** - Side-by-side cabinet comparison
8. **08_📄_PDF_Reports.py** - Generate PDF reports (uses legacy app_cobh_analysis.py)

**Energy Dashboard Pages** (`energy_dashboard/pages/`):
1. **01_⚡_Energy_Overview.py** - Daily summaries, costs, week-over-week comparison
2. **02_📊_Peak_Demand.py** - Hourly peaks vs MIC analysis
3. **03_📈_Load_Analysis.py** - 24-hour profiles, weekday/weekend patterns
4. **04_⭐_Efficiency_Score.py** - Daily power factor and efficiency heatmaps
5. **05_🔮_Load_Forecasting.py** - 7-day ahead predictions using Holt-Winters
6. **06_🚨_Anomaly_Detection.py** - Isolation Forest & Z-Score anomaly detection
7. **07_📊_Period_Comparison.py** - Compare consumption across time periods
8. **08_📄_Raw_Data.py** - View and download raw/pivoted data
9. **09_⚖️_Phase_Balance.py** - 3-phase current/voltage/power balance analysis and imbalance detection

## Environment Configuration

Required `.env` file (see `.env.example`):
```bash
# Refrigeration API
REFRIGERATION_API_HOST=https://live.refrigeration.sensormatic.com
REFRIGERATION_READINGS_API_HOST=https://api.live.refrigeration.sensormatic.com
REFRIGERATION_API_TOKEN=your_token_here

# AWS DynamoDB (Energy Dashboard)
AWS_REGION=eu-west-1
AWS_ACCESS_KEY_ID=your_key
AWS_SECRET_ACCESS_KEY=your_secret
DYNAMODB_TABLE_ENERGY=energy
DYNAMODB_TABLE_ENERGY_DEV=energy_dev
```

Missing env vars cause `RefrigerationAPIError` or failed DynamoDB connections.

## Code Quality Standards

All code must pass GitHub Actions checks (`.github/workflows/code-quality.yml`):
- **Black** - Line length 120, Python 3.13
- **isort** - Black-compatible profile
- **Ruff** - Enabled: E, W, F, I, C, B, UP rules
- **mypy** - Type hints encouraged, missing imports ignored
- **Bandit** - Security scanning
- **Safety** - Dependency vulnerability scanning (using deprecated `check` command until `scan` supports non-interactive mode)

Configuration in `pyproject.toml`. Pre-commit hooks auto-format on commit.

**Note**: `safety check` shows deprecation warnings but still works. The newer `safety scan` requires authentication and cannot run in automated CI/CD contexts.

### Local Testing of GitHub Actions

Use `act` to run workflows locally:
```bash
brew install act
act push                    # Run all push-triggered jobs
act -j formatting-and-linting  # Run specific job
act --reuse                 # Reuse containers for speed
```

## Logging

Both apps log to `app.log` + stdout. Format: `%(asctime)s - %(name)s - %(levelname)s - %(message)s`

Key logging locations:
- API requests/responses in `utils/refrigeration.py` (INFO level)
- User actions in `app.py` (INFO level: "User clicked...", "User selected...")
- Cache operations (INFO level: "cached for X minutes")
- Errors with full context (ERROR level)

Change log level in app.py `logging.basicConfig(level=logging.DEBUG)` for detailed API debugging.

## Important Constraints

1. **Streamlit multi-page caveat**: Pages are separate modules. They don't inherit variables from main app. Must use `st.session_state` for all shared data.

2. **API date range limit**: Refrigeration API enforces 31-day max. Code validates in `get_cabinet_readings()` and raises `ValueError` if exceeded.

3. **Energy dashboard auth**: Login check happens at module level before any Streamlit content. If not authenticated, `st.stop()` prevents rendering. Credentials hardcoded (USERNAME/PASSWORD constants).

4. **Path management**: Both apps add parent directory to sys.path for utils imports. This is required because Streamlit runs from the app directory.

5. **Cabinet type detection**: Freezer vs. chiller affects thresholds in `calculations.py` (defrost detection, optimal ranges, health scoring). Detection happens in main app, passed via `st.session_state.is_freezer`.

## Analysis Algorithms (utils/calculations.py)

- `detect_cooling_cycles()` - Finds temperature peaks (local maxima), measures peak-to-peak duration
- `detect_defrost_cycles()` - Threshold-based (freezer: >-10°C spike, chiller: >10°C)
- `calculate_recovery_time()` - Time to return to operating temp after defrost
- `calculate_time_in_range()` - % in optimal/warning/critical ranges
- `calculate_health_score()` - Weighted score: 30% stability, 35% range compliance, 20% trend, 15% critical events

All functions accept `is_freezer` parameter to adjust thresholds.

## Migration Notes

Project reorganized from single-file `app.py` + `pages/` in root to multi-app structure:
- Old: `app.py`, `pages/01_*.py` in root
- New: `refrigeration_dashboard/app.py`, `refrigeration_dashboard/pages/01_*.py`

The `app_cobh_analysis.py` in refrigeration_dashboard is original single-file version, kept for PDF generation functions reference.

## Python Version

Target: Python >=3.13 (specified in pyproject.toml and GitHub Actions)