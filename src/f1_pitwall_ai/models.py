from datetime import datetime

from pydantic import BaseModel


class Race(BaseModel):
    session_key: int
    location: str
    country_name: str | None
    date_start: datetime


class Driver(BaseModel):
    driver_number: int
    full_name: str
    team_name: str | None


class FastestLap(BaseModel):
    location: str
    full_name: str
    lap_number: int
    lap_duration: float
