select source, to_char(run_date_wib, 'YYYY-MM-DD') as run_date_wib, runs, location_runs,
       success, unchanged, skipped, quarantined, failed, precipitation_null_rate
from marts.mart_pipeline_health
