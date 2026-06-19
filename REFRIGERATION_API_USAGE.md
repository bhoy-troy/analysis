# Refrigeration API Integration

This application now integrates with the Refrigeration API to load live data from premises and units.

## Setup

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure Environment Variables**
   
   Copy the example environment file:
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env` and add your API credentials:
   ```env
   REFRIGERATION_API_HOST=https://live.refrigeration.sensormatic.com
   REFRIGERATION_API_TOKEN=your_actual_token_here
   ```

## Running the Application

```bash
streamlit run refrigeration.py
```

## Features

### 1. Premises Selection
- The app loads all available premises from the API
- Use the searchable dropdown to find and select a premises
- Selection is cached for 1 hour to improve performance

### 2. Date/Time Range Selection
- Select start and end dates using the date pickers
- Fine-tune with specific start and end times
- Maximum range: 31 days (API limitation)
- Default: Last 7 days

### 3. Unit Selection
- After selecting a premises, all units for that location are loaded
- Choose a specific unit from the dropdown for detailed analysis
- Units show description and ID for easy identification

### 4. Data Loading
- Readings are loaded automatically for the selected unit and time range
- Data is cached for 5 minutes to improve performance
- Temperature data is extracted from sensor 0 by default

## API Functions

The application uses the following API functions from `utils/refrigeration.py`:

- `get_premises()` - Retrieves all premises (paginated)
- `get_units_for_premises(premises_id)` - Retrieves all units for a premises (paginated)
- `get_cabinet_readings(unit_id, start_date, end_date, sensors)` - Retrieves readings for a unit

## Data Structure

### Premises Response
```json
{
  "results": [
    {
      "id": 123,
      "name": "Store Name",
      ...
    }
  ]
}
```

### Units Response
```json
{
  "results": [
    {
      "unit_id": "CFQRJ8NUQER000EO3AH0",
      "description": "Freezer 09",
      ...
    }
  ]
}
```

### Readings Response
```json
{
  "count": 45,
  "objects": [
    {
      "datetime": "2026-04-09 08:41:57",
      "timestamp": 1775724117,
      "readings": {
        "0": 1.4
      },
      ...
    }
  ]
}
```

## Troubleshooting

### API Connection Issues
- Verify `REFRIGERATION_API_HOST` and `REFRIGERATION_API_TOKEN` in `.env`
- Check that the API is accessible from your network
- Ensure the token has not expired

### No Data Available
- Verify the selected time range has data
- Try a different unit or premises
- Check that the unit was active during the selected period

### Performance Issues
- Reduce the date range (fewer days = faster loading)
- Clear Streamlit cache: Menu → Clear cache
- The app caches premises (1h), units (30m), and readings (5m)