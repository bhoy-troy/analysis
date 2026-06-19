# Logging Guide

## Overview

The application includes comprehensive logging for debugging, monitoring, and auditing API interactions and data processing operations.

## Log Locations

### Application Log
- **File**: `app.log`
- **Format**: `%(asctime)s - %(name)s - %(levelname)s - %(message)s`
- **Contents**: All application and API events
- **Rotation**: Manual (file grows indefinitely)

### Console Output
- Logs are also written to console (stdout) for real-time monitoring

## Log Levels

The application uses standard Python logging levels:

- **DEBUG**: Detailed information for diagnosing problems
  - Individual API requests and responses
  - Data transformation steps
  - Cache operations
  
- **INFO**: General informational messages
  - User actions (button clicks, selections)
  - Data loading operations
  - Successfully completed operations
  
- **WARNING**: Warning messages for potentially problematic situations
  - Missing data
  - Configuration issues
  - Empty results
  
- **ERROR**: Error messages for serious problems
  - API failures
  - Data processing errors
  - Invalid configurations

## What Gets Logged

### API Interactions

**Premises Loading** (`utils/refrigeration.py`)
```
INFO - Fetching premises for company_id: 23
DEBUG - Starting paginated fetch from: https://...
DEBUG - Page 1: Retrieved 15 results
INFO - Paginated fetch complete: 15 total results from 1 pages
INFO - Successfully fetched 15 premises
```

**Units Loading** (`utils/refrigeration.py`)
```
INFO - Fetching units for premises_id: 355
DEBUG - Request params: {'premises_id': '355'}
INFO - Successfully fetched 58 units for premises 355
```

**Readings Loading** (`utils/refrigeration.py`)
```
INFO - Fetching readings for cabinet: CG43G8PHFG7G00DFBI5G from 2026-04-02 to 2026-04-09
DEBUG - Date range: 7 days
DEBUG - Request URL: https://api.live.refrigeration.sensormatic.com/titan/v2/readings/...
DEBUG - Request params: {'from': '1775710004', 'to': '1775724406', ...}
INFO - Successfully fetched 45 readings for cabinet CG43G8PHFG7G00DFBI5G
```

### User Actions (`app.py`)

**Data Loading**
```
INFO - User clicked 'Load Data' for premises 355 (Cobh SuperValu)
INFO - Date range: 2026-04-02 10:00:00 to 2026-04-09 10:00:00 (7 days)
INFO - Found 58 units for premises 355
INFO - Successfully loaded 2640 readings for 58 cabinets
INFO - Data stored in session state, triggering rerun
```

**Cabinet Selection**
```
INFO - User selected cabinet: Freezer 09
```

### Cache Operations (`app.py`)

```
INFO - Loading premises from API
INFO - Loaded 15 premises (cached for 1 hour)
INFO - Loading units for premises 355
INFO - Loaded 58 units for premises 355 (cached for 30 minutes)
INFO - Loading readings for unit CG43G8PHFG7G00DFBI5G (Freezer 09) from 2026-04-02 to 2026-04-09
INFO - Converted 45 readings for Freezer 09 (cached for 5 minutes)
```

### Errors and Warnings

**API Errors**
```
ERROR - Failed to fetch paginated results: 401 Client Error: Unauthorized
ERROR - Failed to load premises: REFRIGERATION_API_TOKEN environment variable not set
```

**Data Warnings**
```
WARNING - No valid readings found for Freezer 25
WARNING - No data loaded for any units
```

## Configuring Logging

### Change Log Level

Edit `app.py`:

```python
# For more detailed logs (includes DEBUG messages)
logging.basicConfig(
    level=logging.DEBUG,  # Changed from INFO
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('app.log'),
        logging.StreamHandler()
    ]
)
```

### Change Log Format

```python
# More concise format
format='%(levelname)s - %(message)s'

# Include function name
format='%(asctime)s - %(name)s.%(funcName)s - %(levelname)s - %(message)s'

# Include line numbers
format='%(asctime)s - %(name)s:%(lineno)d - %(levelname)s - %(message)s'
```

### Disable Console Logging

```python
# Only log to file, not console
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('app.log')
        # Removed StreamHandler()
    ]
)
```

### Add Log Rotation

```python
from logging.handlers import RotatingFileHandler

# Rotate log file when it reaches 10MB, keep 5 backups
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        RotatingFileHandler('app.log', maxBytes=10*1024*1024, backupCount=5),
        logging.StreamHandler()
    ]
)
```

### Add Timestamp to Log Filename

```python
from datetime import datetime

log_filename = f"app_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_filename),
        logging.StreamHandler()
    ]
)
```

## Viewing Logs

### Real-time Monitoring

**Unix/Linux/Mac:**
```bash
tail -f app.log
```

**Windows PowerShell:**
```powershell
Get-Content app.log -Wait -Tail 20
```

### Search Logs

**Find all errors:**
```bash
grep "ERROR" app.log
```

**Find API calls for specific cabinet:**
```bash
grep "CG43G8PHFG7G00DFBI5G" app.log
```

**Find user actions:**
```bash
grep "User" app.log
```

**Count errors:**
```bash
grep -c "ERROR" app.log
```

### Analyze Logs

**Show only timestamps and messages:**
```bash
cut -d'-' -f1,4- app.log
```

**View last 50 lines:**
```bash
tail -50 app.log
```

**View logs from specific time period:**
```bash
grep "2026-04-09" app.log
```

## Performance Analysis

### Identify Slow Operations

Look for time gaps between log entries:
```
2026-04-09 10:15:30 - INFO - Loading readings for unit ABC...
2026-04-09 10:16:45 - INFO - Converted 5000 readings...  # 1m 15s delay
```

### Track API Call Volume

Count API calls:
```bash
grep "Fetching" app.log | wc -l
```

### Monitor Cache Effectiveness

```bash
grep "cached" app.log
```

## Troubleshooting with Logs

### No Data Loaded

1. Check API configuration:
   ```bash
   grep "API Host configured" app.log
   grep "API Token configured" app.log
   ```

2. Check for API errors:
   ```bash
   grep "ERROR.*API" app.log
   ```

3. Check data retrieval:
   ```bash
   grep "Successfully fetched" app.log
   ```

### Slow Performance

1. Check number of units being loaded:
   ```bash
   grep "Loaded.*units" app.log
   ```

2. Check readings volume:
   ```bash
   grep "Successfully loaded.*readings" app.log
   ```

3. Look for timeout errors:
   ```bash
   grep "timeout" app.log -i
   ```

### API Authentication Issues

```bash
grep "401\|Unauthorized\|REFRIGERATION_API_TOKEN" app.log
```

## Best Practices

### Production Deployment

1. **Use INFO level** for normal operations
2. **Enable log rotation** to prevent disk space issues
3. **Monitor error rate** with automated tools
4. **Archive old logs** regularly

### Development/Debugging

1. **Use DEBUG level** for detailed troubleshooting
2. **Watch logs in real-time** with `tail -f`
3. **Add custom log messages** for specific scenarios
4. **Review logs after each test run**

### Privacy Considerations

Logs may contain:
- Premises names and IDs
- Cabinet descriptions and IDs
- Date ranges being queried
- User actions

**Do not log:**
- API tokens
- Personally identifiable information (PII)
- Sensitive temperature data values

## Log Retention

Recommended retention periods:

- **Development**: 7 days
- **Testing**: 30 days
- **Production**: 90 days (or as required by compliance)

Implement automatic cleanup:
```bash
# Delete logs older than 90 days
find . -name "app*.log" -mtime +90 -delete
```

## Integration with Monitoring Tools

### Ship logs to centralized logging

**Example with rsyslog:**
```python
from logging.handlers import SysLogHandler

handler = SysLogHandler(address=('logs.example.com', 514))
logger.addHandler(handler)
```

**Example with cloud logging (AWS CloudWatch):**
```python
import watchtower

logger.addHandler(watchtower.CloudWatchLogHandler(
    log_group='refrigeration-app',
    stream_name='production'
))
```

## Support

If you encounter issues:
1. Check `app.log` for error messages
2. Increase log level to DEBUG for more details
3. Search logs for specific error messages
4. Include relevant log excerpts when reporting issues