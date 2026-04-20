from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class TimeSlot:
    start: datetime
    end: datetime

    def __post_init__(self) -> None:
        if self.end <= self.start:
            raise ValueError(
                f"La fin du créneau ({self.end}) doit être postérieure au début ({self.start})."
            )

    def overlaps(self, other: TimeSlot) -> bool:
        """Retourne True si ce créneau chevauche l'autre."""
        return self.start < other.end and other.start < self.end

    def duration_hours(self) -> float:
        return (self.end - self.start).total_seconds() / 3600

    def hours_until_start(self, now: datetime) -> float:
        delta = self.start - now
        return delta.total_seconds() / 3600

    def __repr__(self) -> str:
        fmt = "%Y-%m-%d %H:%M"
        return f"TimeSlot({self.start.strftime(fmt)} → {self.end.strftime(fmt)})"
