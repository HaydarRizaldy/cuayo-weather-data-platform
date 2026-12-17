"""Settings and the location list, shared by every ingestion job."""

from __future__ import annotations

import csv
import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCATIONS_CSV = ROOT / "dbt" / "seeds" / "locations.csv"
MIGRATIONS_DIR = ROOT / "migrations"

# Direct endpoint (BMKG docs). The older api.bmkg.go.id/publik/prakiraan-cuaca?adm4= URL
# 301-redirects here. Unknown codes return 404.
BMKG_FORECAST_URL = "https://www.bmkg.go.id/publik/cuaca/{adm4}"
USER_AGENT = "cuayo-weather-data-platform/0.1 (+https://github.com/HaydarRizaldy)"

# BMKG limit: 60 requests/minute/IP. Sequential mode paces ~1 req/s; parallel mode uses
# ingestion.http.RateLimiter (45/min, retries included). See docs/compliance/BMKG.md.
REQUEST_INTERVAL_S = 1.1


@dataclass(frozen=True)
class Location:
    adm4: str
    location_name: str
    city: str
    timezone: str
    lat: float
    lon: float


def load_locations(path: Path = LOCATIONS_CSV, include_inactive: bool = False) -> list[Location]:
    """The monitored locations. The seed keeps every location ever monitored (so history
    keeps its dimension row); only `is_active = true` rows are collected."""
    with path.open(newline="", encoding="utf-8") as f:
        return [
            Location(
                adm4=r["adm4"],
                location_name=r["location_name"],
                city=r["city"],
                timezone=r["timezone"],
                lat=float(r["lat"]),
                lon=float(r["lon"]),
            )
            for r in csv.DictReader(f)
            if include_inactive or r["is_active"].strip().lower() == "true"
        ]


def _load_dotenv(paths: tuple[Path, ...] = (ROOT / ".env.local", ROOT / ".env")) -> None:
    """Minimal .env reader so local runs work without extra tooling.
    `neon init` writes .env.local; real environment variables always win."""
    for path in paths:
        if path.exists():
            _read_env_file(path)


def _read_env_file(path: Path) -> None:
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def database_url(var: str = "DATABASE_URL") -> str:
    _load_dotenv()
    url = os.environ.get(var)
    if not url:
        raise SystemExit(f"{var} is not set (see .env.example)")
    return url
