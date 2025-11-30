"""
BONUS: Date Intelligence Module
Considers weekends and holidays when calculating urgency
"""

from datetime import datetime, timedelta
from typing import Set


class DateIntelligence:
    """
    Provides intelligent date calculations considering weekends and holidays.
    """
    
    def __init__(self):
        # Common US holidays for 2025 (can be extended)
        self.holidays_2025 = {
            datetime(2025, 1, 1),   # New Year's Day
            datetime(2025, 1, 20),  # Martin Luther King Jr. Day
            datetime(2025, 2, 17),  # Presidents' Day
            datetime(2025, 5, 26),  # Memorial Day
            datetime(2025, 7, 4),   # Independence Day
            datetime(2025, 9, 1),   # Labor Day
            datetime(2025, 10, 13), # Columbus Day
            datetime(2025, 11, 11), # Veterans Day
            datetime(2025, 11, 27), # Thanksgiving
            datetime(2025, 12, 25), # Christmas
        }
    
    def is_weekend(self, date: datetime) -> bool:
        """Check if date falls on weekend (Saturday=5, Sunday=6)"""
        return date.weekday() >= 5
    
    def is_holiday(self, date: datetime) -> bool:
        """Check if date is a holiday"""
        date_only = datetime(date.year, date.month, date.day)
        return date_only in self.holidays_2025
    
    def is_working_day(self, date: datetime) -> bool:
        """Check if date is a working day (not weekend or holiday)"""
        return not (self.is_weekend(date) or self.is_holiday(date))
    
    def get_working_days_until(self, start_date: datetime, end_date: datetime) -> int:
        """
        Calculate number of working days between two dates.
        Excludes weekends and holidays.
        """
        if start_date > end_date:
            return -self.get_working_days_until(end_date, start_date)
        
        working_days = 0
        current = start_date
        
        while current <= end_date:
            if self.is_working_day(current):
                working_days += 1
            current += timedelta(days=1)
        
        return working_days
    
    def get_next_working_day(self, date: datetime) -> datetime:
        """Get the next working day after the given date"""
        next_day = date + timedelta(days=1)
        while not self.is_working_day(next_day):
            next_day += timedelta(days=1)
        return next_day
    
    def adjust_urgency_for_weekends(self, due_date: datetime, current_date: datetime) -> float:
        """
        Adjust urgency score based on working days instead of calendar days.
        Returns a multiplier (0.8 to 1.2) to adjust urgency.
        """
        calendar_days = (due_date - current_date).days
        working_days = self.get_working_days_until(current_date, due_date)
        
        if calendar_days <= 0:
            return 1.0  # No adjustment for overdue or due today
        
        # If working days are significantly less than calendar days,
        # increase urgency (less time to actually work on it)
        if working_days < calendar_days * 0.6:  # More than 40% non-working days
            return 1.2  # Increase urgency by 20%
        elif working_days < calendar_days * 0.8:  # 20-40% non-working days
            return 1.1  # Increase urgency by 10%
        else:
            return 1.0  # Normal urgency
    
    def get_date_context(self, date: datetime) -> str:
        """Get human-readable context about a date"""
        contexts = []
        
        if self.is_weekend(date):
            day_name = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"][date.weekday()]
            contexts.append(f"Weekend ({day_name})")
        
        if self.is_holiday(date):
            contexts.append("Holiday")
        
        return " • ".join(contexts) if contexts else "Working day"
