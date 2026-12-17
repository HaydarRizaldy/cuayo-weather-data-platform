select
    run_id,
    source,
    source_key as adm4,
    started_at,
    finished_at,
    status,
    rows_inserted,
    attempts,
    error
from {{ source('ops', 'ingestion_run') }}
