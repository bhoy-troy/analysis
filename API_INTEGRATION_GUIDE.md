# API Integration Guide

## Overview

The Supermarket Cabinet Temperature Analysis System has been updated to load data from the Refrigeration API instead of CSV files. This enables real-time monitoring and analysis of cabinet temperature data across multiple premises.

## Setup Instructions

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure API Credentials

Create a `.env` file in the project root:

```bash
cp .env.example .env
```

Edit `.env` and add your API credentials:

```env
REFRIGERATION_API_HOST=https://live.refrigeration.sensormatic.com
REFRIGERATION_API_TOKEN=your_actual_token_here
```

### 3. Run the Application

```bash
streamlit run app.py
```

## How to Use

### Step 1: Select Premises
1. Open the application in your browser
2. Use the sidebar to select a premises from the dropdown
3. The dropdown is searchable - type to filter

### Step 2: Choose Date Range
1. Select start date and time
2. Select end date and time
3. Maximum range: 31 days (API limitation)
4. Default: Last 7 days

### Step 3: Load Data
1. Click the "🔄 Load Data" button in the sidebar
2. The app will:
   - Load all units for the selected premises
   - Fetch temperature readings for each unit
   - Display progress during loading
3. Once loaded, data is cached for 5 minutes

### Step 4: Analyze
1. Select a cabinet type filter (Freezers, Chillers, M&P, etc.)
2. Choose a specific cabinet from the dropdown
3. Navigate to different pages for detailed analysis

## Application Structure

### Main Entry Point
**`app.py`** - Main page with data loading and cabinet selection

### Analysis Pages (pages/)

All pages now use data from session state loaded via the API:

1. **📊 Overview** (`01_📊_Overview.py`)
   - Temperature distribution
   - Daily statistics
   - Summary metrics

2. **🔄 Cooling Cycles** (`02_🔄_Cooling_Cycles.py`)
   - Compressor cycle analysis
   - Cycle duration trends

3. **❄️ Defrost Cycles** (`03_❄️_Defrost_Cycles.py`)
   - Defrost event detection
   - Recovery time analysis

4. **📈 Temperature Trends** (`04_📈_Temperature_Trends.py`)
   - Time-series visualization
   - Hourly patterns

5. **🎯 Time-in-Range** (`05_🎯_Time_in_Range.py`)
   - Food safety compliance
   - Temperature range analysis

6. **🏥 Health Score** (`06_🏥_Health_Score.py`)
   - Predictive maintenance
   - Equipment health monitoring

7. **🔍 Multi-Cabinet Comparison** (`07_🔍_Multi_Cabinet_Comparison.py`)
   - Fleet-wide comparison
   - Problem unit identification

8. **📄 PDF Reports** (`08_📄_PDF_Reports.py`)
   - Generate comprehensive reports
   - Single and multi-cabinet reports

## API Integration Details

### Data Loading Functions

#### `load_premises()`
- Loads all available premises
- Cached for 1 hour
- Returns list of premises with name and ID

#### `load_units(premises_id)`
- Loads all units for a specific premises
- Handles pagination (15 units per page)
- Cached for 30 minutes
- Returns list of units with description and unit_id

#### `load_readings_for_unit(unit_id, unit_description, start_dt, end_dt)`
- Loads temperature readings for a single unit
- Returns standardized DataFrame with:
  - `timestamp` - Reading datetime
  - `temperature_celsius` - Temperature value
  - `cabinet` - Unit description
  - `unit_id` - Unit identifier
  - `date`, `week`, `year` - Date components
- Cached for 5 minutes

#### `load_all_readings(units, start_dt, end_dt)`
- Loads readings for all units
- Shows progress bar during loading
- Combines data into single DataFrame
- Returns combined dataset ready for analysis

### Data Structure

The API data is transformed to match the original CSV format:

```python
{
    'timestamp': datetime,
    'temperature_celsius': float,
    'cabinet': str,              # Unit description
    'name_label': str,           # cabinet + '_temperature'
    'unit_id': str,              # API unit identifier
    'date': date,
    'week': int,
    'year': int
}
```

### Session State Variables

The application uses Streamlit session state to share data across pages:

- `st.session_state.df` - Main DataFrame with all temperature readings
- `st.session_state.data_loaded` - Boolean flag indicating if data is loaded
- `st.session_state.selected_cabinet` - Currently selected cabinet
- `st.session_state.is_freezer` - Boolean indicating if selected cabinet is a freezer
- `st.session_state.premises_name` - Name of loaded premises
- `st.session_state.start_datetime` - Start of loaded date range
- `st.session_state.end_datetime` - End of loaded date range

## Error Handling

### Common Issues

#### No data available
- **Cause**: Selected date range has no readings
- **Solution**: Try a different date range or premises

#### API connection failed
- **Cause**: Invalid credentials or network issues
- **Solution**: Check `.env` file and network connectivity

#### Date range too large
- **Cause**: Selected range exceeds 31 days
- **Solution**: Reduce date range to 31 days or less

### Data Validation

All pages include validation checks:
1. Check if data is loaded in session state
2. Check if DataFrame is not empty
3. Display helpful error messages with instructions

## Performance Optimization

### Caching Strategy

- **Premises**: Cached for 1 hour (changes infrequently)
- **Units**: Cached for 30 minutes (relatively stable)
- **Readings**: Cached for 5 minutes (data updates frequently)

### Tips for Best Performance

1. **Start with smaller date ranges** (1-7 days) for initial exploration
2. **Load data once** and navigate between pages
3. **Use the cabinet type filter** to narrow down selection
4. **Clear cache** if you need fresh data (Settings → Clear cache)

## API Endpoints Used

### Premises
```
GET /api/v4/premises/
```
Returns paginated list of all premises.

### Units
```
GET /api/v4/unit/?premises_id={id}
```
Returns paginated list of units for a premises.

### Readings
```
GET /titan/v2/readings/{unit_id}/?from={timestamp}&to={timestamp}&sensors=0
```
Returns temperature readings for a unit in a date range.

## Troubleshooting

### "No premises available"
1. Check `REFRIGERATION_API_HOST` in `.env`
2. Check `REFRIGERATION_API_TOKEN` in `.env`
3. Verify network connectivity
4. Ensure token hasn't expired

### "No units found"
1. Verify the selected premises has units
2. Check if units are enabled in the API
3. Try a different premises

### "No readings found"
1. Verify the date range has data
2. Check if units were active during that period
3. Try a different date range
4. Verify sensor data is being collected

### Performance is slow
1. Reduce date range (fewer days = faster)
2. Select specific cabinets instead of loading all
3. Check network speed
4. Clear browser cache

## Migration Notes

### For Users

**Before**: Upload CSV file with temperature data  
**After**: Select premises and date range, click "Load Data"

The analysis functionality remains the same - only the data loading method has changed.

### For Developers

**Key Changes**:
1. `app.py` - Complete rewrite with API integration
2. All pages - Added data validation checks
3. New file: `utils/refrigeration.py` - API client functions
4. New file: `requirements.txt` - Updated dependencies
5. New file: `.env.example` - Environment variable template

**Backward Compatibility**:
- Data structure remains the same
- All calculation functions unchanged
- Page layouts and visualizations unchanged

## Support

For issues or questions:
1. Check this guide
2. Review error messages carefully
3. Verify API credentials
4. Check network connectivity

## Future Enhancements

Potential improvements:
- Real-time data streaming
- Automatic data refresh
- Custom alert thresholds
- Historical data comparison
- Export to multiple formats
- Scheduled report generation