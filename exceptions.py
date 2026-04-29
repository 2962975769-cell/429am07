from typing import Optional, Any


class PetFeederBaseError(Exception):
    def __init__(self, message: str, error_code: Optional[str] = None, details: Optional[dict] = None):
        super().__init__(message)
        self.message = message
        self.error_code = error_code or "UNKNOWN_ERROR"
        self.details = details or {}
    
    def __str__(self) -> str:
        base = f"[{self.error_code}] {self.message}"
        if self.details:
            return f"{base} | 详情: {self.details}"
        return base


class ValidationError(PetFeederBaseError):
    def __init__(self, message: str, field_name: Optional[str] = None, 
                 invalid_value: Any = None, details: Optional[dict] = None):
        error_details = details or {}
        if field_name is not None:
            error_details['field'] = field_name
        if invalid_value is not None:
            error_details['value'] = str(invalid_value)
            error_details['type'] = type(invalid_value).__name__
        
        super().__init__(message, "VALIDATION_ERROR", error_details)
        self.field_name = field_name
        self.invalid_value = invalid_value


class PetValidationError(ValidationError):
    def __init__(self, message: str, field_name: Optional[str] = None,
                 invalid_value: Any = None, pet_name: Optional[str] = None):
        details = {}
        if pet_name:
            details['pet_name'] = pet_name
        
        super().__init__(message, field_name, invalid_value, details)
        self.pet_name = pet_name


class FoodValidationError(ValidationError):
    def __init__(self, message: str, field_name: Optional[str] = None,
                 invalid_value: Any = None, food_name: Optional[str] = None):
        details = {}
        if food_name:
            details['food_name'] = food_name
        
        super().__init__(message, field_name, invalid_value, details)
        self.food_name = food_name


class WeightValidationError(PetValidationError):
    def __init__(self, weight: float, min_weight: float, max_weight: float,
                 pet_name: Optional[str] = None):
        message = f"体重 {weight}kg 超出有效范围 [{min_weight}kg, {max_weight}kg]"
        super().__init__(message, "weight_kg", weight, pet_name)
        self.min_weight = min_weight
        self.max_weight = max_weight


class AgeValidationError(PetValidationError):
    def __init__(self, age: float, min_age: float, max_age: float,
                 pet_name: Optional[str] = None):
        message = f"年龄 {age}岁 超出有效范围 [{min_age}岁, {max_age}岁]"
        super().__init__(message, "age_years", age, pet_name)
        self.min_age = min_age
        self.max_age = max_age


class EatingSpeedValidationError(PetValidationError):
    def __init__(self, speed: int, min_speed: int, max_speed: int,
                 pet_name: Optional[str] = None):
        message = f"进食速度 {speed}分钟 超出有效范围 [{min_speed}分钟, {max_speed}分钟]"
        super().__init__(message, "eating_speed_minutes", speed, pet_name)
        self.min_speed = min_speed
        self.max_speed = max_speed


class CaloriesValidationError(FoodValidationError):
    def __init__(self, calories: float, min_calories: float, max_calories: float,
                 food_name: Optional[str] = None):
        message = f"卡路里含量 {calories}kcal/100g 超出有效范围 [{min_calories}, {max_calories}]"
        super().__init__(message, "calories_per_100g", calories, food_name)
        self.min_calories = min_calories
        self.max_calories = max_calories


class ScheduleValidationError(ValidationError):
    def __init__(self, message: str, field_name: Optional[str] = None,
                 invalid_value: Any = None):
        super().__init__(message, field_name, invalid_value)
        self.error_code = "SCHEDULE_VALIDATION_ERROR"


class MealsPerDayValidationError(ScheduleValidationError):
    def __init__(self, meals: int, min_meals: int, max_meals: int):
        message = f"每日喂食次数 {meals} 超出有效范围 [{min_meals}, {max_meals}]"
        super().__init__(message, "meals_per_day", meals)
        self.min_meals = min_meals
        self.max_meals = max_meals


class GapValidationError(ScheduleValidationError):
    def __init__(self, gap: int, min_gap: int, max_gap: int):
        message = f"喂食间隔时间 {gap}分钟 超出有效范围 [{min_gap}分钟, {max_gap}分钟]"
        super().__init__(message, "gap_minutes", gap)
        self.min_gap = min_gap
        self.max_gap = max_gap


class BusinessError(PetFeederBaseError):
    def __init__(self, message: str, error_code: str = "BUSINESS_ERROR", details: Optional[dict] = None):
        super().__init__(message, error_code, details)


class NoFoodSelectedError(BusinessError):
    def __init__(self, pet_name: str):
        message = f"宠物 '{pet_name}' 还没有选择食物，无法计算喂食量"
        super().__init__(message, "NO_FOOD_SELECTED", {'pet_name': pet_name})
        self.pet_name = pet_name


class InvalidFeedingCalculationError(BusinessError):
    def __init__(self, message: str, details: Optional[dict] = None):
        super().__init__(message, "INVALID_FEEDING_CALCULATION", details)


class ZeroCaloriesError(InvalidFeedingCalculationError):
    def __init__(self, food_name: str):
        message = f"食物 '{food_name}' 的卡路里含量为0，无法计算喂食量"
        super().__init__(message, {'food_name': food_name})
        self.food_name = food_name


class DataAccessError(PetFeederBaseError):
    def __init__(self, message: str, operation: Optional[str] = None,
                 source: Optional[str] = None, details: Optional[dict] = None):
        error_details = details or {}
        if operation:
            error_details['operation'] = operation
        if source:
            error_details['source'] = source
        
        super().__init__(message, "DATA_ACCESS_ERROR", error_details)
        self.operation = operation
        self.source = source


class ConfigFileError(DataAccessError):
    def __init__(self, message: str, config_path: str, operation: str = "read",
                 original_exception: Optional[Exception] = None):
        details = {}
        if original_exception:
            details['original_error'] = str(original_exception)
            details['original_type'] = type(original_exception).__name__
        
        super().__init__(message, operation, config_path, details)
        self.config_path = config_path
        self.original_exception = original_exception
        self.error_code = "CONFIG_FILE_ERROR"


class FoodDatabaseError(DataAccessError):
    def __init__(self, message: str, operation: str = "query",
                 original_exception: Optional[Exception] = None):
        details = {}
        if original_exception:
            details['original_error'] = str(original_exception)
        
        super().__init__(message, operation, "food_database", details)
        self.original_exception = original_exception
        self.error_code = "FOOD_DATABASE_ERROR"


class FoodNotFoundError(FoodDatabaseError):
    def __init__(self, food_name: str, pet_type: Optional[str] = None):
        message = f"在食物数据库中未找到食物: {food_name}"
        details = {'food_name': food_name}
        if pet_type:
            details['pet_type'] = pet_type
        
        super().__init__(message, "query")
        self.food_name = food_name
        self.pet_type = pet_type
        self.error_code = "FOOD_NOT_FOUND"
        self.details = details


class PetNotFoundError(BusinessError):
    def __init__(self, pet_name: str):
        message = f"未找到名为 '{pet_name}' 的宠物"
        super().__init__(message, "PET_NOT_FOUND", {'pet_name': pet_name})
        self.pet_name = pet_name


class EmptyPetsListError(BusinessError):
    def __init__(self, operation: str = "操作"):
        message = f"无法执行{operation}：宠物列表为空"
        super().__init__(message, "EMPTY_PETS_LIST", {'operation': operation})


class EmptyFoodListError(BusinessError):
    def __init__(self, pet_type: str = "该类型"):
        message = f"没有可用的{pet_type}食物"
        super().__init__(message, "EMPTY_FOOD_LIST", {'pet_type': pet_type})


class InvalidOperationError(BusinessError):
    def __init__(self, message: str, operation: Optional[str] = None):
        details = {}
        if operation:
            details['operation'] = operation
        super().__init__(message, "INVALID_OPERATION", details)


def wrap_exception(exception: Exception, context: str = "操作") -> PetFeederBaseError:
    if isinstance(exception, PetFeederBaseError):
        return exception
    
    if isinstance(exception, (ValueError, TypeError)):
        return ValidationError(
            message=f"{context}时发生数据类型错误: {exception}",
            details={'original_type': type(exception).__name__}
        )
    
    if isinstance(exception, (IOError, OSError, FileNotFoundError)):
        return DataAccessError(
            message=f"{context}时发生文件访问错误: {exception}",
            operation=context.lower(),
            details={'original_type': type(exception).__name__}
        )
    
    return PetFeederBaseError(
        message=f"{context}时发生未知错误: {exception}",
        error_code="UNEXPECTED_ERROR",
        details={'original_type': type(exception).__name__}
    )


class ErrorHandler:
    @staticmethod
    def get_user_friendly_message(error: Exception) -> str:
        if isinstance(error, PetFeederBaseError):
            return error.message
        elif isinstance(error, ValueError):
            return f"输入数据无效: {error}"
        elif isinstance(error, TypeError):
            return f"数据类型错误: {error}"
        elif isinstance(error, (IOError, OSError, FileNotFoundError)):
            return f"文件访问失败: {error}"
        else:
            return f"发生错误: {error}"
    
    @staticmethod
    def should_retry(error: Exception) -> bool:
        if isinstance(error, (IOError, OSError)):
            return True
        return False
    
    @staticmethod
    def get_error_code(error: Exception) -> str:
        if isinstance(error, PetFeederBaseError):
            return error.error_code
        return "UNKNOWN_ERROR"
