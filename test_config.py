from dataclasses import dataclass, field
from datetime import date, time
from typing import Dict, Any, List, Optional

from pet_feeder_manager import PetType, ActivityLevel


@dataclass
class TestPetConfig:
    name: str
    pet_type: PetType
    weight_kg: float
    age_years: float
    is_neutered: bool
    activity_level: ActivityLevel
    eating_speed_minutes: int
    expected_daily_calories_approx: Optional[float] = None


@dataclass
class TestFoodConfig:
    name: str
    pet_type: PetType
    calories_per_100g: float
    brand: str = "测试品牌"
    food_type: str = "干粮"


@dataclass
class TestScheduleConfig:
    start_hour: int = 7
    start_minute: int = 0
    gap_minutes: int = 5
    meals_per_day: int = 2


@dataclass
class TestBoundaryValues:
    min_weight_kg: float = 0.01
    max_weight_kg: float = 200.0
    min_age_years: float = 0.0
    max_age_years: float = 50.0
    min_eating_speed_minutes: int = 1
    max_eating_speed_minutes: int = 120
    min_calories_per_100g: float = 10.0
    max_calories_per_100g: float = 1000.0
    min_meals_per_day: int = 1
    max_meals_per_day: int = 4
    min_gap_minutes: int = 0
    max_gap_minutes: int = 120


@dataclass
class TestConstants:
    TEST_DATE: date = field(default_factory=lambda: date(2024, 1, 15))
    TEST_START_TIME: time = field(default_factory=lambda: time(7, 0))
    
    ADULT_DOG_WEIGHT: float = 25.0
    ADULT_DOG_AGE: float = 3.0
    ADULT_DOG_EATING_SPEED: int = 10
    
    ADULT_CAT_WEIGHT: float = 4.5
    ADULT_CAT_AGE: float = 2.0
    ADULT_CAT_EATING_SPEED: int = 5
    
    PUPPY_WEIGHT: float = 5.0
    PUPPY_AGE: float = 0.5
    PUPPY_EATING_SPEED: int = 8
    
    SENIOR_DOG_WEIGHT: float = 20.0
    SENIOR_DOG_AGE: float = 8.0
    SENIOR_DOG_EATING_SPEED: int = 12
    
    DOG_FOOD_CALORIES: float = 350.0
    CAT_FOOD_CALORIES: float = 370.0
    WET_FOOD_CALORIES: float = 95.0
    
    STANDARD_GAP_MINUTES: int = 5
    STANDARD_MEALS_PER_DAY: int = 2
    ALTERNATIVE_MEALS_PER_DAY: int = 3
    
    ZERO_VALUE: float = 0.0
    NEGATIVE_WEIGHT: float = -5.0
    NEGATIVE_AGE: float = -1.0
    NEGATIVE_SPEED: int = -5
    NEGATIVE_CALORIES: float = -100.0
    
    EXCESSIVE_WEIGHT: float = 300.0
    EXCESSIVE_AGE: float = 100.0
    EXCESSIVE_SPEED: int = 200
    EXCESSIVE_CALORIES: float = 2000.0
    EXCESSIVE_MEALS: int = 10
    EXCESSIVE_GAP: int = 300
    
    EMPTY_STRING: str = ""
    WHITESPACE_STRING: str = "   "
    INVALID_NUMERIC_STRING: str = "abc"
    
    boundary_values: TestBoundaryValues = field(default_factory=TestBoundaryValues)
    schedule_config: TestScheduleConfig = field(default_factory=TestScheduleConfig)
    
    _test_pets: Dict[str, TestPetConfig] = field(default_factory=dict)
    _test_foods: Dict[str, TestFoodConfig] = field(default_factory=dict)
    
    def __post_init__(self):
        self._initialize_test_pets()
        self._initialize_test_foods()
    
    def _initialize_test_pets(self):
        self._test_pets = {
            "adult_neutered_dog": TestPetConfig(
                name="测试成犬",
                pet_type=PetType.DOG,
                weight_kg=self.ADULT_DOG_WEIGHT,
                age_years=self.ADULT_DOG_AGE,
                is_neutered=True,
                activity_level=ActivityLevel.MODERATE,
                eating_speed_minutes=self.ADULT_DOG_EATING_SPEED,
            ),
            "adult_intact_dog": TestPetConfig(
                name="未绝育成犬",
                pet_type=PetType.DOG,
                weight_kg=self.ADULT_DOG_WEIGHT,
                age_years=self.ADULT_DOG_AGE,
                is_neutered=False,
                activity_level=ActivityLevel.MODERATE,
                eating_speed_minutes=self.ADULT_DOG_EATING_SPEED,
            ),
            "adult_neutered_cat": TestPetConfig(
                name="测试成猫",
                pet_type=PetType.CAT,
                weight_kg=self.ADULT_CAT_WEIGHT,
                age_years=self.ADULT_CAT_AGE,
                is_neutered=True,
                activity_level=ActivityLevel.LIGHT,
                eating_speed_minutes=self.ADULT_CAT_EATING_SPEED,
            ),
            "puppy": TestPetConfig(
                name="测试幼犬",
                pet_type=PetType.DOG,
                weight_kg=self.PUPPY_WEIGHT,
                age_years=self.PUPPY_AGE,
                is_neutered=False,
                activity_level=ActivityLevel.ACTIVE,
                eating_speed_minutes=self.PUPPY_EATING_SPEED,
            ),
            "senior_dog": TestPetConfig(
                name="测试老狗",
                pet_type=PetType.DOG,
                weight_kg=self.SENIOR_DOG_WEIGHT,
                age_years=self.SENIOR_DOG_AGE,
                is_neutered=True,
                activity_level=ActivityLevel.SEDENTARY,
                eating_speed_minutes=self.SENIOR_DOG_EATING_SPEED,
            ),
            "slow_eater": TestPetConfig(
                name="慢食者",
                pet_type=PetType.DOG,
                weight_kg=self.ADULT_DOG_WEIGHT,
                age_years=self.ADULT_DOG_AGE,
                is_neutered=True,
                activity_level=ActivityLevel.MODERATE,
                eating_speed_minutes=15,
            ),
            "fast_eater": TestPetConfig(
                name="快食者",
                pet_type=PetType.CAT,
                weight_kg=self.ADULT_CAT_WEIGHT,
                age_years=self.ADULT_CAT_AGE,
                is_neutered=True,
                activity_level=ActivityLevel.LIGHT,
                eating_speed_minutes=5,
            ),
        }
    
    def _initialize_test_foods(self):
        self._test_foods = {
            "standard_dog_food": TestFoodConfig(
                name="标准狗粮",
                pet_type=PetType.DOG,
                calories_per_100g=self.DOG_FOOD_CALORIES,
                brand="测试品牌",
                food_type="干粮",
            ),
            "standard_cat_food": TestFoodConfig(
                name="标准猫粮",
                pet_type=PetType.CAT,
                calories_per_100g=self.CAT_FOOD_CALORIES,
                brand="测试品牌",
                food_type="干粮",
            ),
            "dog_wet_food": TestFoodConfig(
                name="湿粮罐头",
                pet_type=PetType.DOG,
                calories_per_100g=self.WET_FOOD_CALORIES,
                brand="测试品牌",
                food_type="湿粮",
            ),
            "low_cal_dog_food": TestFoodConfig(
                name="低卡狗粮",
                pet_type=PetType.DOG,
                calories_per_100g=250.0,
                brand="测试品牌",
                food_type="干粮",
            ),
            "high_cal_dog_food": TestFoodConfig(
                name="高卡狗粮",
                pet_type=PetType.DOG,
                calories_per_100g=450.0,
                brand="测试品牌",
                food_type="干粮",
            ),
        }
    
    def get_pet_config(self, key: str) -> TestPetConfig:
        return self._test_pets[key]
    
    def get_food_config(self, key: str) -> TestFoodConfig:
        return self._test_foods[key]
    
    def get_all_pet_keys(self) -> List[str]:
        return list(self._test_pets.keys())
    
    def get_all_food_keys(self) -> List[str]:
        return list(self._test_foods.keys())


_test_constants: Optional[TestConstants] = None


def get_test_constants() -> TestConstants:
    global _test_constants
    if _test_constants is None:
        _test_constants = TestConstants()
    return _test_constants


def reset_test_constants() -> None:
    global _test_constants
    _test_constants = None
