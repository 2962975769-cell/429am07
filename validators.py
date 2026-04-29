from typing import Any, TypeVar, Optional, Callable, Union
from config import get_config, AppConfig
from exceptions import (
    ValidationError,
    WeightValidationError, AgeValidationError, EatingSpeedValidationError,
    CaloriesValidationError,
    MealsPerDayValidationError, GapValidationError,
    ScheduleValidationError,
    PetValidationError, FoodValidationError
)

T = TypeVar('T')


class BaseValidator:
    def __init__(self, config: Optional[AppConfig] = None):
        self._config = config or get_config()
    
    @property
    def config(self) -> AppConfig:
        return self._config
    
    def _validate_range(
        self,
        value: Union[int, float],
        min_val: Union[int, float],
        max_val: Union[int, float],
        error_class: type,
        *error_args
    ) -> None:
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise TypeError(f"期望数值类型，实际得到: {type(value).__name__}")
        
        if value < min_val or value > max_val:
            raise error_class(value, min_val, max_val, *error_args)


class PetValidator(BaseValidator):
    def validate_weight(self, weight_kg: float, pet_name: Optional[str] = None) -> float:
        if weight_kg is None:
            raise PetValidationError(
                message="体重不能为空",
                field_name="weight_kg",
                invalid_value=None,
                pet_name=pet_name
            )
        
        try:
            weight = float(weight_kg)
        except (TypeError, ValueError):
            raise PetValidationError(
                message=f"体重必须是有效的数值，实际得到: {type(weight_kg).__name__}",
                field_name="weight_kg",
                invalid_value=weight_kg,
                pet_name=pet_name
            )
        
        self._validate_range(
            weight,
            self.config.validation.min_weight_kg,
            self.config.validation.max_weight_kg,
            WeightValidationError,
            pet_name
        )
        
        return weight
    
    def validate_age(self, age_years: float, pet_name: Optional[str] = None) -> float:
        if age_years is None:
            raise PetValidationError(
                message="年龄不能为空",
                field_name="age_years",
                invalid_value=None,
                pet_name=pet_name
            )
        
        try:
            age = float(age_years)
        except (TypeError, ValueError):
            raise PetValidationError(
                message=f"年龄必须是有效的数值，实际得到: {type(age_years).__name__}",
                field_name="age_years",
                invalid_value=age_years,
                pet_name=pet_name
            )
        
        self._validate_range(
            age,
            self.config.validation.min_age_years,
            self.config.validation.max_age_years,
            AgeValidationError,
            pet_name
        )
        
        return age
    
    def validate_eating_speed(self, speed_minutes: int, pet_name: Optional[str] = None) -> int:
        if speed_minutes is None:
            raise PetValidationError(
                message="进食速度不能为空",
                field_name="eating_speed_minutes",
                invalid_value=None,
                pet_name=pet_name
            )
        
        try:
            speed = int(speed_minutes)
        except (TypeError, ValueError):
            raise PetValidationError(
                message=f"进食速度必须是有效的整数，实际得到: {type(speed_minutes).__name__}",
                field_name="eating_speed_minutes",
                invalid_value=speed_minutes,
                pet_name=pet_name
            )
        
        self._validate_range(
            speed,
            self.config.validation.min_eating_speed_minutes,
            self.config.validation.max_eating_speed_minutes,
            EatingSpeedValidationError,
            pet_name
        )
        
        return speed
    
    def validate_pet_name(self, name: str) -> str:
        if name is None:
            raise PetValidationError(
                message="宠物名称不能为空",
                field_name="name",
                invalid_value=None
            )
        
        if not isinstance(name, str):
            raise PetValidationError(
                message=f"宠物名称必须是字符串，实际得到: {type(name).__name__}",
                field_name="name",
                invalid_value=name
            )
        
        stripped = name.strip()
        if not stripped:
            raise PetValidationError(
                message="宠物名称不能为空或仅包含空白字符",
                field_name="name",
                invalid_value=name
            )
        
        return stripped
    
    def validate_all(
        self,
        weight_kg: float,
        age_years: float,
        eating_speed_minutes: int,
        pet_name: Optional[str] = None
    ) -> dict:
        return {
            'weight_kg': self.validate_weight(weight_kg, pet_name),
            'age_years': self.validate_age(age_years, pet_name),
            'eating_speed_minutes': self.validate_eating_speed(eating_speed_minutes, pet_name)
        }


class FoodValidator(BaseValidator):
    def validate_calories(self, calories_per_100g: float, food_name: Optional[str] = None) -> float:
        if calories_per_100g is None:
            raise FoodValidationError(
                message="卡路里含量不能为空",
                field_name="calories_per_100g",
                invalid_value=None,
                food_name=food_name
            )
        
        try:
            calories = float(calories_per_100g)
        except (TypeError, ValueError):
            raise FoodValidationError(
                message=f"卡路里必须是有效的数值，实际得到: {type(calories_per_100g).__name__}",
                field_name="calories_per_100g",
                invalid_value=calories_per_100g,
                food_name=food_name
            )
        
        if calories <= 0:
            raise CaloriesValidationError(calories, 0.01, self.config.validation.max_calories_per_100g, food_name)
        
        self._validate_range(
            calories,
            self.config.validation.min_calories_per_100g,
            self.config.validation.max_calories_per_100g,
            CaloriesValidationError,
            food_name
        )
        
        return calories
    
    def validate_food_name(self, name: str) -> str:
        if name is None:
            raise FoodValidationError(
                message="食物名称不能为空",
                field_name="name",
                invalid_value=None
            )
        
        if not isinstance(name, str):
            raise FoodValidationError(
                message=f"食物名称必须是字符串，实际得到: {type(name).__name__}",
                field_name="name",
                invalid_value=name
            )
        
        stripped = name.strip()
        if not stripped:
            raise FoodValidationError(
                message="食物名称不能为空或仅包含空白字符",
                field_name="name",
                invalid_value=name
            )
        
        return stripped


class ScheduleValidator(BaseValidator):
    def validate_meals_per_day(self, meals: int) -> int:
        if meals is None:
            raise ScheduleValidationError(
                message="每日喂食次数不能为空",
                field_name="meals_per_day",
                invalid_value=None
            )
        
        try:
            meals_int = int(meals)
        except (TypeError, ValueError):
            raise ScheduleValidationError(
                message=f"每日喂食次数必须是整数，实际得到: {type(meals).__name__}",
                field_name="meals_per_day",
                invalid_value=meals
            )
        
        self._validate_range(
            meals_int,
            self.config.schedule.min_meals_per_day,
            self.config.schedule.max_meals_per_day,
            MealsPerDayValidationError
        )
        
        return meals_int
    
    def validate_gap_minutes(self, gap: int) -> int:
        if gap is None:
            raise ScheduleValidationError(
                message="喂食间隔时间不能为空",
                field_name="gap_minutes",
                invalid_value=None
            )
        
        try:
            gap_int = int(gap)
        except (TypeError, ValueError):
            raise ScheduleValidationError(
                message=f"喂食间隔时间必须是整数，实际得到: {type(gap).__name__}",
                field_name="gap_minutes",
                invalid_value=gap
            )
        
        self._validate_range(
            gap_int,
            self.config.schedule.min_gap_minutes,
            self.config.schedule.max_gap_minutes,
            GapValidationError
        )
        
        return gap_int
    
    def validate_hour(self, hour: int) -> int:
        if hour is None:
            raise ScheduleValidationError(
                message="小时值不能为空",
                field_name="hour",
                invalid_value=None
            )
        
        try:
            hour_int = int(hour)
        except (TypeError, ValueError):
            raise ScheduleValidationError(
                message=f"小时值必须是整数，实际得到: {type(hour).__name__}",
                field_name="hour",
                invalid_value=hour
            )
        
        if not (0 <= hour_int <= 23):
            raise ScheduleValidationError(
                message=f"小时值必须在 0-23 范围内，实际得到: {hour_int}",
                field_name="hour",
                invalid_value=hour_int
            )
        
        return hour_int
    
    def validate_minute(self, minute: int) -> int:
        if minute is None:
            raise ScheduleValidationError(
                message="分钟值不能为空",
                field_name="minute",
                invalid_value=None
            )
        
        try:
            minute_int = int(minute)
        except (TypeError, ValueError):
            raise ScheduleValidationError(
                message=f"分钟值必须是整数，实际得到: {type(minute).__name__}",
                field_name="minute",
                invalid_value=minute
            )
        
        if not (0 <= minute_int <= 59):
            raise ScheduleValidationError(
                message=f"分钟值必须在 0-59 范围内，实际得到: {minute_int}",
                field_name="minute",
                invalid_value=minute_int
            )
        
        return minute_int


_pet_validator: Optional[PetValidator] = None
_food_validator: Optional[FoodValidator] = None
_schedule_validator: Optional[ScheduleValidator] = None


def get_pet_validator() -> PetValidator:
    global _pet_validator
    if _pet_validator is None:
        _pet_validator = PetValidator()
    return _pet_validator


def get_food_validator() -> FoodValidator:
    global _food_validator
    if _food_validator is None:
        _food_validator = FoodValidator()
    return _food_validator


def get_schedule_validator() -> ScheduleValidator:
    global _schedule_validator
    if _schedule_validator is None:
        _schedule_validator = ScheduleValidator()
    return _schedule_validator


def validate_weight(value: float, pet_name: Optional[str] = None) -> float:
    return get_pet_validator().validate_weight(value, pet_name)


def validate_age(value: float, pet_name: Optional[str] = None) -> float:
    return get_pet_validator().validate_age(value, pet_name)


def validate_eating_speed(value: int, pet_name: Optional[str] = None) -> int:
    return get_pet_validator().validate_eating_speed(value, pet_name)


def validate_calories(value: float, food_name: Optional[str] = None) -> float:
    return get_food_validator().validate_calories(value, food_name)


def validate_meals_per_day(value: int) -> int:
    return get_schedule_validator().validate_meals_per_day(value)


def validate_gap_minutes(value: int) -> int:
    return get_schedule_validator().validate_gap_minutes(value)
