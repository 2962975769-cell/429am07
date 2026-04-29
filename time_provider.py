from abc import ABC, abstractmethod
from datetime import datetime, date, time
from typing import Optional


class TimeProvider(ABC):
    @abstractmethod
    def now(self) -> datetime:
        pass
    
    @abstractmethod
    def today(self) -> date:
        pass


class SystemTimeProvider(TimeProvider):
    def now(self) -> datetime:
        return datetime.now()
    
    def today(self) -> date:
        return date.today()


class FixedTimeProvider(TimeProvider):
    def __init__(self, fixed_datetime: Optional[datetime] = None):
        if fixed_datetime is None:
            fixed_datetime = datetime(2024, 1, 15, 8, 0, 0)
        self._fixed_datetime = fixed_datetime
    
    def now(self) -> datetime:
        return self._fixed_datetime
    
    def today(self) -> date:
        return self._fixed_datetime.date()
    
    def set_time(self, year: int, month: int, day: int, 
                 hour: int = 0, minute: int = 0, second: int = 0) -> None:
        self._fixed_datetime = datetime(year, month, day, hour, minute, second)
    
    def set_date(self, year: int, month: int, day: int) -> None:
        self._fixed_datetime = datetime(year, month, day, 
                                        self._fixed_datetime.hour,
                                        self._fixed_datetime.minute)
    
    def advance_by(self, days: int = 0, hours: int = 0, 
                   minutes: int = 0, seconds: int = 0) -> None:
        from datetime import timedelta
        self._fixed_datetime += timedelta(days=days, hours=hours, 
                                          minutes=minutes, seconds=seconds)


_global_time_provider: Optional[TimeProvider] = None


def get_time_provider() -> TimeProvider:
    global _global_time_provider
    if _global_time_provider is None:
        _global_time_provider = SystemTimeProvider()
    return _global_time_provider


def set_time_provider(provider: TimeProvider) -> None:
    global _global_time_provider
    _global_time_provider = provider


def reset_time_provider() -> None:
    global _global_time_provider
    _global_time_provider = None


def get_fixed_time_provider_for_test(
    year: int = 2024,
    month: int = 1,
    day: int = 15,
    hour: int = 8,
    minute: int = 0,
    second: int = 0
) -> FixedTimeProvider:
    return FixedTimeProvider(datetime(year, month, day, hour, minute, second))


class TimeContext:
    def __init__(self, provider: TimeProvider):
        self._provider = provider
        self._original_provider: Optional[TimeProvider] = None
    
    def __enter__(self):
        self._original_provider = _global_time_provider
        set_time_provider(self._provider)
        return self._provider
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._original_provider is not None:
            set_time_provider(self._original_provider)
        else:
            reset_time_provider()
        return False


def with_fixed_time(year: int = 2024, month: int = 1, day: int = 15,
                    hour: int = 8, minute: int = 0, second: int = 0):
    provider = FixedTimeProvider(datetime(year, month, day, hour, minute, second))
    return TimeContext(provider)


def now() -> datetime:
    return get_time_provider().now()


def today() -> date:
    return get_time_provider().today()
