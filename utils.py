from datetime import date
from typing import Optional


def calculate_days_until_deadline(deadline_at: Optional[date]) -> Optional[int]:
    return (deadline_at - date.today()).days if deadline_at is not None else None


def calculate_urgency(deadline_at: Optional[date]) -> bool:
    days = calculate_days_until_deadline(deadline_at)
    return days is not None and days <= 3


def determine_quadrant(is_important: bool, is_urgent: bool) -> str:
    if is_important:
        return "Q1" if is_urgent else "Q2"
    return "Q3" if is_urgent else "Q4"
