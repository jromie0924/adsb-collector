# adsb-collector

Collects aircraft tracking data from a Raspberry Pi running [adsb.im](https://adsb.im) and stores it for later analysis.

- **Retriever**: every 10 seconds, saves a snapshot of all currently tracked aircraft as raw JSON.
- **Aggregator**: every hour, combines the accumulated snapshots into one Parquet file and archives the raw JSON.

Both are short-lived Python scripts run by systemd timers.

```
adsb.im (aircraft.json)
   │  every 10 seconds
   ▼
retriever.py ──► raw/*.json
                    │  hourly, at 5 minutes past
                    ▼
               aggregator.py ──► aggregated/*.parquet
                             └─► raw/*.tar.zst
```

## Requirements

- A Raspberry Pi (or other systemd-based Linux machine) running adsb.im
- Python 3.13 and [Pipenv](https://pipenv.pypa.io)
- A drive mounted at `/mnt/tracker-data`, writable by the user running the services. Both scripts exit if nothing is mounted there, so data never lands on the SD card by mistake.

## Installation

1. Clone the repo and install the dependencies:

   ```bash
   cd ~
   git clone https://github.com/jromie0924/adsb-collector.git
   cd adsb-collector
   pipenv install
   ```

2. Review [`config.py`](#configuration), then update the values specific to your machine:

   - `scripts/*.sh`: the path to the virtualenv's Python. Run `pipenv --venv` to find the virtualenv.
   - `daemon-configs/*.service`: `User`, `Group`, the `ExecStart` path and, if you changed the mount point, `RequiresMountsFor`.

3. Test the retriever:

   ```bash
   ./scripts/startRetriever.sh
   ```

4. Install and start the timers:

   ```bash
   sudo cp daemon-configs/adsb-* /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable --now adsb-retriever.timer adsb-aggregator.timer
   ```

## Configuration

Settings are in `config.py`:

| Setting | Default | Description |
| --- | --- | --- |
| `DATA_ENDPOINT` | `http://localhost:1090/data/aircraft.json` | Source of the aircraft data |
| `MOUNT_POINT` | `/mnt/tracker-data` | Drive that must be mounted |
| `TARGET_DIR` | `/mnt/tracker-data/adsb-collector` | Root directory for data and logs |
| `TIMEZONE` | `America/Chicago` | Time zone used in filenames |
| `LOGGER_LEVEL` | `INFO` | Log level |
| `APP_NAME` | `ADSB-Collector` | Logger name |

The schedules are set by `OnCalendar` in `daemon-configs/*.timer`.

## Data layout

Everything is stored under `TARGET_DIR`:

```
adsb-collector/
├── raw/
│   ├── 20251231T110510_data.json                              # snapshot awaiting aggregation
│   └── 20251231T100500__20251231T110450.tar.zst               # archived snapshots
├── aggregated/
│   └── 20251231T100500__20251231T110450_aggregated.parquet
└── logs/
    ├── retriever/
    └── aggregator/
```

Filenames use local time. Archives and Parquet files are named for the first and last snapshots they contain. A snapshot that can't be parsed is renamed with an `.error` suffix and left in `raw/`.

### Parquet schema

Each row is one snapshot, not one aircraft:

| Column | Type | Description |
| --- | --- | --- |
| `now` | double | Snapshot time, in Unix seconds (UTC) |
| `messages` | integer | Message count reported by the receiver |
| `aircraft` | list of structs | Tracked aircraft, with fields such as `hex`, `flight`, `lat`, `lon` and `gs` |

The schema is inferred for each file, so the aircraft fields can vary from one file to the next.

## Monitoring

```bash
systemctl list-timers 'adsb-*'
journalctl -u adsb-retriever.service -f
journalctl -u adsb-aggregator.service
```

Logs are also written to `logs/` and rotated at midnight, keeping 5 old files for the retriever and 30 for the aggregator.

## Analysis

Analysis with DuckDB or Spark is planned. As a starting point, this DuckDB query lists the most frequently seen aircraft:

```sql
WITH positions AS (
  SELECT to_timestamp(now) AS seen_at, unnest(aircraft) AS ac
  FROM read_parquet('/mnt/tracker-data/adsb-collector/aggregated/*.parquet', union_by_name = true)
)
SELECT
  ac.hex,
  trim(ac.flight) AS flight,
  count(*) AS snapshots,
  min(seen_at) AS first_seen,
  max(seen_at) AS last_seen
FROM positions
GROUP BY ALL
ORDER BY snapshots DESC
LIMIT 20;
```
