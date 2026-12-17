"""Validation of BMKG payloads (failure scenario F3: schema change).

Only the fields the platform depends on are required; extra fields are allowed,
so BMKG adding a field doesn't quarantine anything, but removing or renaming
one we use does.
"""

from __future__ import annotations

from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict, field_validator


class _Lenient(BaseModel):
    model_config = ConfigDict(extra="allow")


class ForecastStep(_Lenient):
    # Required: the step can't be placed or used without these. Missing → quarantine (F3).
    datetime: str  # e.g. "2026-12-17T06:00:00Z" (UTC)
    local_datetime: str
    analysis_date: str  # e.g. "2026-12-17T00:00:00": model run, UTC (no offset given)
    t: float | None  # air temperature, °C — the core measure; key must be present

    # Optional measures: BMKG omits some keys on some runs (seen 2026-12-17: `tp` missing
    # for 10 of 15 locations while `weather_desc` said "Hujan Ringan"). Missing means
    # unknown — stored as null, never assumed to be 0. dbt tests watch null rates.
    hu: float | None = None  # relative humidity, %
    tcc: float | None = None  # total cloud cover, %
    tp: float | None = None  # precipitation, mm
    weather: int | None = None  # BMKG weather code
    ws: float | None = None  # wind speed, km/h
    wd_deg: float | None = None  # wind direction, degrees
    vs_text: str | None = None  # visibility, km (use this, not `vs`)


class LocationInfo(_Lenient):
    adm4: str
    provinsi: str
    kotkab: str
    timezone: str
    lat: float
    lon: float


class ForecastEntry(_Lenient):
    lokasi: LocationInfo
    cuaca: list[list[ForecastStep]]

    @field_validator("cuaca")
    @classmethod
    def not_empty(cls, v: list[list[ForecastStep]]) -> list[list[ForecastStep]]:
        if not any(v):
            raise ValueError("forecast contains no time steps")
        return v


class ForecastPayload(_Lenient):
    lokasi: LocationInfo
    data: list[ForecastEntry]

    @field_validator("data")
    @classmethod
    def one_entry(cls, v: list[ForecastEntry]) -> list[ForecastEntry]:
        if len(v) != 1:
            raise ValueError(f"expected 1 data entry, got {len(v)}")
        return v

    @property
    def steps(self) -> list[ForecastStep]:
        return [s for day in self.data[0].cuaca for s in day]

    @property
    def analysis_date(self) -> datetime:
        """BMKG issue time. All steps of one payload must agree on it."""
        dates = {s.analysis_date for s in self.steps}
        if len(dates) != 1:
            raise ValueError(f"steps disagree on analysis_date: {sorted(dates)}")
        return datetime.fromisoformat(dates.pop()).replace(tzinfo=UTC)
