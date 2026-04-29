from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from enum import Enum
from datetime import datetime, date, time, timedelta
import os

from config import get_config, AppConfig, DefaultFoodItem
from exceptions import (
    NoFoodSelectedError, ZeroCaloriesError,
    InvalidFeedingCalculationError,
    FoodDatabaseError, FoodNotFoundError,
    PetNotFoundError, EmptyPetsListError,
    EmptyFoodListError, InvalidOperationError,
    wrap_exception
)
from validators import (
    get_pet_validator, get_food_validator, get_schedule_validator,
    PetValidator, FoodValidator, ScheduleValidator
)
from time_provider import (
    TimeProvider, SystemTimeProvider, get_time_provider,
    today as provider_today
)


class PetType(Enum):
    DOG = "狗"
    CAT = "猫"


class ActivityLevel(Enum):
    SEDENTARY = 1.2
    LIGHT = 1.4
    MODERATE = 1.6
    ACTIVE = 1.8
    VERY_ACTIVE = 2.0


class LifeStage(Enum):
    PUPPY_KITTEN = "幼年"
    ADULT = "成年"
    SENIOR = "老年"


@dataclass
class Food:
    name: str
    pet_type: PetType
    calories_per_100g: float
    brand: str = "未知品牌"
    food_type: str = "干粮"
    
    def __post_init__(self):
        from validators import validate_calories
        validator = get_food_validator()
        self.name = validator.validate_food_name(self.name)
        self.calories_per_100g = validator.validate_calories(
            self.calories_per_100g,
            food_name=self.name
        )
    
    def __str__(self):
        return f"{self.brand} - {self.name} ({self.food_type}) | {self.calories_per_100g} kcal/100g"


@dataclass
class Pet:
    name: str
    pet_type: PetType
    weight_kg: float
    age_years: float
    is_neutered: bool
    activity_level: ActivityLevel
    eating_speed_minutes: int = 5
    preferred_food: Optional[Food] = None
    
    def __post_init__(self):
        validator = get_pet_validator()
        self.name = validator.validate_pet_name(self.name)
        validated = validator.validate_all(
            weight_kg=self.weight_kg,
            age_years=self.age_years,
            eating_speed_minutes=self.eating_speed_minutes,
            pet_name=self.name
        )
        self.weight_kg = validated['weight_kg']
        self.age_years = validated['age_years']
        self.eating_speed_minutes = validated['eating_speed_minutes']
        
        if not isinstance(self.is_neutered, bool):
            self.is_neutered = bool(self.is_neutered)
    
    @property
    def config(self) -> AppConfig:
        return get_config()
    
    def get_life_stage(self) -> LifeStage:
        ls = self.config.life_stage
        
        if self.pet_type == PetType.DOG:
            if self.age_years < ls.dog_puppy_max_years:
                return LifeStage.PUPPY_KITTEN
            elif self.age_years >= ls.dog_senior_min_years:
                return LifeStage.SENIOR
            else:
                return LifeStage.ADULT
        else:
            if self.age_years < ls.cat_kitten_max_years:
                return LifeStage.PUPPY_KITTEN
            elif self.age_years >= ls.cat_senior_min_years:
                return LifeStage.SENIOR
            else:
                return LifeStage.ADULT
    
    def get_age_factor(self) -> float:
        af = self.config.age_factors
        life_stage = self.get_life_stage()
        
        if life_stage == LifeStage.PUPPY_KITTEN:
            return af.puppy_under_6_months if self.age_years < 0.5 else af.puppy_6_to_12_months
        elif life_stage == LifeStage.SENIOR:
            return af.senior
        else:
            return af.adult_neutered if self.is_neutered else af.adult_intact
    
    def calculate_rer(self) -> float:
        rer_cfg = self.config.rer
        result = rer_cfg.base_multiplier * (self.weight_kg ** rer_cfg.weight_exponent)
        
        if result <= 0:
            raise InvalidFeedingCalculationError(
                f"RER计算结果异常: {result}",
                details={
                    'weight': self.weight_kg,
                    'base_multiplier': rer_cfg.base_multiplier,
                    'exponent': rer_cfg.weight_exponent
                }
            )
        
        return result
    
    def calculate_daily_calories(self) -> float:
        try:
            rer = self.calculate_rer()
            age_factor = self.get_age_factor()
            activity_factor = self.activity_level.value
            result = rer * age_factor * activity_factor
            
            if result <= 0:
                raise InvalidFeedingCalculationError(
                    f"每日卡路里计算结果异常: {result}",
                    details={
                        'rer': rer,
                        'age_factor': age_factor,
                        'activity_factor': activity_factor
                    }
                )
            
            return result
        
        except Exception as e:
            raise wrap_exception(e, "计算每日卡路里")
    
    def calculate_feeding_amount(self, food: Optional[Food] = None) -> float:
        if food is None:
            food = self.preferred_food
        
        if food is None:
            raise NoFoodSelectedError(pet_name=self.name)
        
        if food.calories_per_100g <= 0:
            raise ZeroCaloriesError(food_name=food.name)
        
        try:
            daily_calories = self.calculate_daily_calories()
            grams = (daily_calories / food.calories_per_100g) * 100
            
            if grams <= 0:
                raise InvalidFeedingCalculationError(
                    f"喂食量计算结果异常: {grams}克",
                    details={
                        'daily_calories': daily_calories,
                        'food_calories': food.calories_per_100g
                    }
                )
            
            return grams
        
        except Exception as e:
            if isinstance(e, (NoFoodSelectedError, ZeroCaloriesError, InvalidFeedingCalculationError)):
                raise
            raise wrap_exception(e, "计算喂食量")
    
    def __str__(self):
        sterilized = "已绝育" if self.is_neutered else "未绝育"
        return (f"{self.name} | {self.pet_type.value} | {self.age_years}岁 | "
                f"{self.weight_kg}kg | {sterilized} | 进食速度: {self.eating_speed_minutes}分钟")


@dataclass
class FeedingSlot:
    pet_name: str
    start_time: time
    end_time: time
    feeding_grams: float
    food_name: str
    
    def __str__(self):
        grams_str = f"{self.feeding_grams:.1f}" if self.feeding_grams > 0 else "0.0"
        return (f"{self.start_time.strftime('%H:%M')} - {self.end_time.strftime('%H:%M')}: "
                f"{self.pet_name} | {self.food_name} | {grams_str}克")


@dataclass
class DailySchedule:
    date: datetime.date
    slots: List[FeedingSlot] = field(default_factory=list)
    
    def add_slot(self, slot: FeedingSlot):
        self.slots.append(slot)
        self.slots.sort(key=lambda x: x.start_time)
    
    def display(self):
        print(f"\n=== {self.date} 喂食时间表 ===")
        if not self.slots:
            print("没有安排任何喂食时段")
        else:
            for i, slot in enumerate(self.slots, 1):
                print(f"{i}. {slot}")
        print("=" * 50)


class FoodDatabase:
    def __init__(self, config: Optional[AppConfig] = None):
        self._config = config or get_config()
        self.foods: Dict[str, List[Food]] = {}
        self._initialize_default_foods()
    
    @property
    def config(self) -> AppConfig:
        return self._config
    
    def _initialize_default_foods(self):
        try:
            dog_foods = []
            for item in self.config.default_dog_foods:
                try:
                    dog_foods.append(Food(
                        name=item.name,
                        pet_type=PetType.DOG,
                        calories_per_100g=item.calories_per_100g,
                        brand=item.brand,
                        food_type=item.food_type
                    ))
                except Exception as e:
                    print(f"警告: 跳过无效的狗粮配置 '{item.name}': {e}")
            
            cat_foods = []
            for item in self.config.default_cat_foods:
                try:
                    cat_foods.append(Food(
                        name=item.name,
                        pet_type=PetType.CAT,
                        calories_per_100g=item.calories_per_100g,
                        brand=item.brand,
                        food_type=item.food_type
                    ))
                except Exception as e:
                    print(f"警告: 跳过无效的猫粮配置 '{item.name}': {e}")
            
            self.foods["狗"] = dog_foods
            self.foods["猫"] = cat_foods
        
        except Exception as e:
            raise FoodDatabaseError(
                message="初始化食物数据库失败",
                operation="initialize",
                original_exception=e
            )
    
    def get_foods_by_type(self, pet_type: PetType) -> List[Food]:
        return self.foods.get(pet_type.value, [])
    
    def get_food_by_index(self, pet_type: PetType, index: int) -> Food:
        foods = self.get_foods_by_type(pet_type)
        
        if not foods:
            raise EmptyFoodListError(pet_type=pet_type.value)
        
        if index < 0 or index >= len(foods):
            raise FoodNotFoundError(
                food_name=f"索引 {index}",
                pet_type=pet_type.value
            )
        
        return foods[index]
    
    def add_food(self, food: Food):
        if not isinstance(food, Food):
            raise TypeError(f"期望 Food 类型，实际得到: {type(food).__name__}")
        
        pet_type_str = food.pet_type.value
        if pet_type_str not in self.foods:
            self.foods[pet_type_str] = []
        self.foods[pet_type_str].append(food)
    
    def display_foods(self, pet_type: PetType):
        foods = self.get_foods_by_type(pet_type)
        if not foods:
            print(f"没有找到{pet_type.value}的食物")
            return
        
        print(f"\n=== {pet_type.value}食物列表 ===")
        for i, food in enumerate(foods, 1):
            print(f"{i}. {food}")
        print("=" * 50)


class ScheduleGenerator:
    def __init__(
        self, 
        gap_minutes: int = 5, 
        config: Optional[AppConfig] = None,
        time_provider: Optional[TimeProvider] = None
    ):
        self._config = config or get_config()
        self._time_provider = time_provider or get_time_provider()
        validator = get_schedule_validator()
        self.gap_minutes = validator.validate_gap_minutes(gap_minutes)
    
    @property
    def config(self) -> AppConfig:
        return self._config
    
    @property
    def time_provider(self) -> TimeProvider:
        return self._time_provider
    
    def _get_current_date(self) -> date:
        return self._time_provider.today()
    
    def generate_schedule(
        self,
        pets: List[Pet],
        start_time: Optional[time] = None,
        meals_per_day: int = 2,
        date: Optional[date] = None
    ) -> DailySchedule:
        
        validator = get_schedule_validator()
        
        if start_time is None:
            start_time = self.config.default_start_time
        
        try:
            meals_per_day = validator.validate_meals_per_day(meals_per_day)
        except Exception as e:
            raise wrap_exception(e, "验证每日喂食次数")
        
        if date is None:
            date = self._get_current_date()
        
        if not pets:
            raise EmptyPetsListError(operation="生成排班表")
        
        schedule = DailySchedule(date=date)
        
        meals_interval_hours = self.config.get_meals_interval(meals_per_day)
        pets_sorted = sorted(pets, key=lambda p: p.eating_speed_minutes, reverse=True)
        
        pets_with_food = [p for p in pets_sorted if p.preferred_food is not None]
        
        if not pets_with_food:
            raise NoFoodSelectedError(pet_name="所有宠物")
        
        try:
            for meal_num in range(meals_per_day):
                current_start = datetime.combine(date, start_time) + timedelta(hours=meal_num * meals_interval_hours)
                
                for pet in pets_with_food:
                    try:
                        end_time = current_start + timedelta(minutes=pet.eating_speed_minutes)
                        grams = pet.calculate_feeding_amount() / meals_per_day
                        
                        slot = FeedingSlot(
                            pet_name=pet.name,
                            start_time=current_start.time(),
                            end_time=end_time.time(),
                            feeding_grams=grams,
                            food_name=pet.preferred_food.name
                        )
                        schedule.add_slot(slot)
                        
                        current_start = end_time + timedelta(minutes=self.gap_minutes)
                    
                    except Exception as e:
                        print(f"警告: 为宠物 '{pet.name}' 生成喂食时段时出错: {e}")
                        continue
        
        except Exception as e:
            raise wrap_exception(e, "生成排班表")
        
        return schedule


class PetFeederManager:
    def __init__(
        self, 
        config: Optional[AppConfig] = None,
        time_provider: Optional[TimeProvider] = None
    ):
        self._config = config or get_config()
        self._time_provider = time_provider or get_time_provider()
        self.pets: List[Pet] = []
        
        try:
            self.food_db = FoodDatabase(self._config)
        except Exception as e:
            print(f"警告: 食物数据库初始化失败，使用空数据库: {e}")
            self.food_db = FoodDatabase(self._config)
            self.food_db.foods = {"狗": [], "猫": []}
        
        try:
            self.schedule_generator = ScheduleGenerator(
                gap_minutes=self._config.schedule.default_gap_minutes,
                config=self._config,
                time_provider=self._time_provider
            )
        except Exception as e:
            print(f"警告: 排班器初始化失败，使用默认设置: {e}")
            self.schedule_generator = ScheduleGenerator(
                gap_minutes=5, 
                time_provider=self._time_provider
            )
    
    @property
    def config(self) -> AppConfig:
        return self._config
    
    @property
    def time_provider(self) -> TimeProvider:
        return self._time_provider
    
    def add_pet(self, pet: Pet):
        if not isinstance(pet, Pet):
            raise TypeError(f"期望 Pet 类型，实际得到: {type(pet).__name__}")
        
        existing = self.find_pet(pet.name)
        if existing is not None:
            raise InvalidOperationError(
                message=f"已存在名为 '{pet.name}' 的宠物",
                operation="添加宠物"
            )
        
        self.pets.append(pet)
    
    def remove_pet(self, name: str) -> bool:
        for i, pet in enumerate(self.pets):
            if pet.name == name:
                del self.pets[i]
                return True
        return False
    
    def find_pet(self, name: str) -> Optional[Pet]:
        for pet in self.pets:
            if pet.name == name:
                return pet
        return None
    
    def get_pet_by_index(self, index: int) -> Pet:
        if not self.pets:
            raise EmptyPetsListError(operation="获取宠物")
        
        if index < 0 or index >= len(self.pets):
            raise PetNotFoundError(pet_name=f"索引 {index}")
        
        return self.pets[index]
    
    def display_pets(self):
        if not self.pets:
            print("还没有添加宠物")
            return
        
        print("\n=== 宠物列表 ===")
        for i, pet in enumerate(self.pets, 1):
            print(f"{i}. {pet}")
            try:
                calories = pet.calculate_daily_calories()
                print(f"   每日所需卡路里: {calories:.1f} kcal")
                if pet.preferred_food:
                    grams = pet.calculate_feeding_amount()
                    print(f"   每日喂食量({pet.preferred_food.name}): {grams:.1f} 克")
            except Exception as e:
                print(f"   警告: 计算营养数据时出错: {e}")
        print("=" * 50)
    
    def display_pet_details(self, pet: Pet):
        if not isinstance(pet, Pet):
            raise TypeError(f"期望 Pet 类型，实际得到: {type(pet).__name__}")
        
        print(f"\n=== {pet.name} 详细信息 ===")
        print(f"品种类型: {pet.pet_type.value}")
        print(f"年龄: {pet.age_years} 岁")
        print(f"体重: {pet.weight_kg} kg")
        print(f"绝育状态: {'已绝育' if pet.is_neutered else '未绝育'}")
        
        try:
            life_stage = pet.get_life_stage()
            print(f"生命阶段: {life_stage.value}")
        except Exception as e:
            print(f"生命阶段: 计算出错 ({e})")
        
        print(f"活动水平系数: {pet.activity_level.value}")
        
        try:
            rer = pet.calculate_rer()
            print(f"静息能量消耗(RER): {rer:.1f} kcal/天")
        except Exception as e:
            print(f"静息能量消耗(RER): 计算出错 ({e})")
        
        try:
            daily_cal = pet.calculate_daily_calories()
            print(f"每日所需总卡路里: {daily_cal:.1f} kcal")
        except Exception as e:
            print(f"每日所需总卡路里: 计算出错 ({e})")
        
        print(f"进食速度: {pet.eating_speed_minutes} 分钟")
        
        if pet.preferred_food:
            try:
                grams = pet.calculate_feeding_amount()
                print(f"\n--- 喂食建议 ({pet.preferred_food.name}) ---")
                print(f"食物热量: {pet.preferred_food.calories_per_100g} kcal/100g")
                print(f"每日总喂食量: {grams:.1f} 克")
                print(f"分2次喂食: 每次 {grams/2:.1f} 克")
                print(f"分3次喂食: 每次 {grams/3:.1f} 克")
            except Exception as e:
                print(f"\n--- 喂食建议计算出错 ---")
                print(f"错误: {e}")
        else:
            print("\n提示: 尚未为该宠物选择食物，无法计算喂食量")
        
        print("=" * 50)
