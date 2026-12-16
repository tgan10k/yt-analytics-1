CREATE TABLE IF NOT EXISTS `raw.raw_artist_chart` (
    run_id STRING NOT NULL,
    extracted_at TIMESTAMP NOT NULL,
    ingested_at TIMESTAMP,
    source STRING,
    payload JSON
)
PARTITION BY DATE(ingested_at)
CLUSTER BY source, run_id
OPTIONS (partition_expiration_days = 7);

CREATE TABLE IF NOT EXISTS `raw.raw_artist_map` (
    run_id STRING NOT NULL,
    extracted_at TIMESTAMP NOT NULL,
    ingested_at TIMESTAMP,
    source STRING,
    payload JSON
)
PARTITION BY DATE(ingested_at)
CLUSTER BY source, run_id
OPTIONS (partition_expiration_days = 7);

CREATE TABLE IF NOT EXISTS `raw.raw_music_chart` (
    run_id STRING NOT NULL,
    extracted_at TIMESTAMP NOT NULL,
    ingested_at TIMESTAMP,
    source STRING,
    payload JSON
)
PARTITION BY DATE(ingested_at)
CLUSTER BY source, run_id
OPTIONS (partition_expiration_days = 7);

CREATE TABLE IF NOT EXISTS `raw.raw_channel` (
    run_id STRING NOT NULL,
    extracted_at TIMESTAMP NOT NULL,
    ingested_at TIMESTAMP,
    source STRING,
    payload JSON
)
PARTITION BY DATE(ingested_at)
CLUSTER BY source, run_id
OPTIONS (partition_expiration_days = 7);

CREATE TABLE IF NOT EXISTS `raw.raw_init_video` (
    run_id STRING NOT NULL,
    extracted_at TIMESTAMP NOT NULL,
    ingested_at TIMESTAMP NOT NULL,
    source STRING,
    payload JSON NOT NULL
)
PARTITION BY DATE(ingested_at)
CLUSTER BY source, run_id
OPTIONS (partition_expiration_days = 7);

CREATE TABLE IF NOT EXISTS `raw.raw_video` (
    run_id STRING NOT NULL,
    extracted_at TIMESTAMP NOT NULL,
    ingested_at TIMESTAMP NOT NULL,
    source STRING,
    payload JSON NOT NULL
)
PARTITION BY DATE(ingested_at)
CLUSTER BY source, run_id
OPTIONS (partition_expiration_days = 7);

CREATE TABLE IF NOT EXISTS `raw.raw_comment` (
    run_id STRING NOT NULL,
    extracted_at TIMESTAMP NOT NULL,
    ingested_at TIMESTAMP NOT NULL,
    source STRING,
    payload JSON NOT NULL
)
PARTITION BY DATE(ingested_at)
CLUSTER BY source, run_id
OPTIONS (partition_expiration_days = 7);