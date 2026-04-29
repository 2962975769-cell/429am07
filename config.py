from datetime import time
from typing import Dict, List, Any, Optional
import json
import os
from dataclasses import dataclass, field


@dataclass
class PetValidationConfig:
    min_weight_kg: float = 0.01
    max_weight_kg: float = 200.0
    min_age_years: float = 0.0
    max_age_years: float = 50.0
    min_eating_speed_minutes: int = 1
    max_eating_speed_minutes: int = 120
    min_calories_per_100g: float = 10.0
    max_calories_per_100g: float = 1000.0


@dataclass
class AgeFactorConfig:
    puppy_under_6_months: float = 2.0
    puppy_6_to_12_months: float = 1.6
    adult_neutered: float = 1.2
    adult_intact: float = 1.4
    senior: float = 0.8


@dataclass
class RERConfig:
    base_multiplier: float = 70.0
    weight_exponent: float = 0.75


@dataclass
class ScheduleConfig:
    default_start_time_hour: int = 7
    default_start_time_minute: int = 0
    default_gap_minutes: int = 5
    default_meals_per_day: int = 2
    meals_2_interval_hours: int = 12
    meals_3_interval_hours: int = 8
    min_gap_minutes: int = 0
    max_gap_minutes: int = 120
    min_meals_per_day: int = 1
    max_meals_per_day: int = 4


@dataclass
class LifeStageThreshold:
    dog_puppy_max_years: float = 1.0
    dog_senior_min_years: float = 7.0
    cat_kitten_max_years: float = 1.0
    cat_senior_min_years: float = 10.0


@dataclass
class DefaultFoodItem:
    name: str
    calories_per_100g: float
    brand: str
    food_type: str


@dataclass
class AppConfig:
    validation: PetValidationConfig = field(default_factory=PetValidationConfig)
    age_factors: AgeFactorConfig = field(default_factory=AgeFactorConfig)
    rer: RERConfig = field(default_factory=RERConfig)
    schedule: ScheduleConfig = field(default_factory=ScheduleConfig)
    life_stage: LifeStageThreshold = field(default_factory=LifeStageThreshold)
    
    _default_dog_foods: List[DefaultFoodItem] = field(default_factory=lambda: [
        DefaultFoodItem("成犬通用粮", 350, "皇家", "干粮"),
        DefaultFoodItem("幼犬粮", 380, "皇家", "干粮"),
        DefaultFoodItem("老年犬粮", 320, "皇家", "干粮"),
        DefaultFoodItem("牛肉成犬粮", 360, "渴望", "干粮"),
        DefaultFoodItem("无谷低敏粮", 340, "百利", "干粮"),
        DefaultFoodItem("鸡肉罐头", 95, "希尔斯", "湿粮"),
    ])
    
    _default_cat_foods: List[DefaultFoodItem] = field(default_factory=lambda: [
        DefaultFoodItem("成猫通用粮", 370, "皇家", "干粮"),
        DefaultFoodItem("幼猫粮", 390, "皇家", "干粮"),
        DefaultFoodItem("老年猫粮", 330, "皇家", "干粮"),
        DefaultFoodItem("鸡肉猫粮", 365, "渴望", "干粮"),
        DefaultFoodItem("无谷猫粮", 355, "百利", "干粮"),
        DefaultFoodItem("金枪鱼罐头", 100, "希尔斯", "湿粮"),
    ])
    
    @property
    def default_dog_foods(self) -> List[DefaultFoodItem]:
        return self._default_dog_foods
    
    @property
    def default_cat_foods(self) -> List[DefaultFoodItem]:
        return self._default_cat_foods
    
    @property
    def default_start_time(self) -> time:
        return time(
            hour=self.schedule.default_start_time_hour,
            minute=self.schedule.default_start_time_minute
        )
    
    def get_meals_interval(self, meals_per_day: int) -> int:
        if meals_per_day == 2:
            return self.schedule.meals_2_interval_hours
        elif meals_per_day == 3:
            return self.schedule.meals_3_interval_hours
        else:
            return 24 // meals_per_day


_global_config: Optional[AppConfig] = None


def get_config() -> AppConfig:
    global _global_config
    if _global_config is None:
        _global_config = AppConfig()
    return _global_config


def load_config_from_file(config_path: str) -> AppConfig:
    try:
        if not os.path.exists(config_path):
            raise FileNotFoundError(f"配置文件不存在: {config_path}")
        
        with open(config_path, 'r', encoding='utf-8') as f:
            config_dict = json.load(f)
        
        return _dict_to_config(config_dict)
    
    except json.JSONDecodeError as e:
        raise ValueError(f"配置文件JSON格式错误: {e}")
    except KeyError as e:
        raise ValueError(f"配置文件缺少必要字段: {e}")


def _dict_to_config(config_dict: Dict[str, Any]) -> AppConfig:
    config = AppConfig()
    
    if 'validation' in config_dict:
        v = config_dict['validation']
        config.validation = PetValidationConfig(
            min_weight_kg=v.get('min_weight_kg', 0.01),
            max_weight_kg=v.get('max_weight_kg', 200.0),
            min_age_years=v.get('min_age_years', 0.0),
            max_age_years=v.get('max_age_years', 50.0),
            min_eating_speed_minutes=v.get('min_eating_speed_minutes', 1),
            max_eating_speed_minutes=v.get('max_eating_speed_minutes', 120),
            min_calories_per_100g=v.get('min_calories_per_100g', 10.0),
            max_calories_per_100g=v.get('max_calories_per_100g', 1000.0),
        )
    
    if 'age_factors' in config_dict:
        af = config_dict['age_factors']
        config.age_factors = AgeFactorConfig(
            puppy_under_6_months=af.get('puppy_under_6_months', 2.0),
            puppy_6_to_12_months=af.get('puppy_6_to_12_months', 1.6),
            adult_neutered=af.get('adult_neutered', 1.2),
            adult_intact=af.get('adult_intact', 1.4),
            senior=af.get('senior', 0.8),
        )
    
    if 'rer' in config_dict:
        r = config_dict['rer']
        config.rer = RERConfig(
            base_multiplier=r.get('base_multiplier', 70.0),
            weight_exponent=r.get('weight_exponent', 0.75),
        )
    
    if 'schedule' in config_dict:
        s = config_dict['schedule']
        config.schedule = ScheduleConfig(
            default_start_time_hour=s.get('default_start_time_hour', 7),
            default_start_time_minute=s.get('default_start_time_minute', 0),
            default_gap_minutes=s.get('default_gap_minutes', 5),
            default_meals_per_day=s.get('default_meals_per_day', 2),
            meals_2_interval_hours=s.get('meals_2_interval_hours', 12),
            meals_3_interval_hours=s.get('meals_3_interval_hours', 8),
            min_gap_minutes=s.get('min_gap_minutes', 0),
            max_gap_minutes=s.get('max_gap_minutes', 120),
            min_meals_per_day=s.get('min_meals_per_day', 1),
            max_meals_per_day=s.get('max_meals_per_day', 4),
        )
    
    if 'life_stage' in config_dict:
        ls = config_dict['life_stage']
        config.life_stage = LifeStageThreshold(
            dog_puppy_max_years=ls.get('dog_puppy_max_years', 1.0),
            dog_senior_min_years=ls.get('dog_senior_min_years', 7.0),
            cat_kitten_max_years=ls.get('cat_kitten_max_years', 1.0),
            cat_senior_min_years=ls.get('cat_senior_min_years', 10.0),
        )
    
    if 'dog_foods' in config_dict:
        config._default_dog_foods = [
            DefaultFoodItem(**item) for item in config_dict['dog_foods']
        ]
    
    if 'cat_foods' in config_dict:
        config._default_cat_foods = [
            DefaultFoodItem(**item) for item in config_dict['cat_foods']
        ]
    
    return config


def save_config_to_file(config: AppConfig, config_path: str) -> None:
    config_dict = {
        'validation': {
            'min_weight_kg': config.validation.min_weight_kg,
            'max_weight_kg': config.validation.max_weight_kg,
            'min_age_years': config.validation.min_age_years,
            'max_age_years': config.validation.max_age_years,
            'min_eating_speed_minutes': config.validation.min_eating_speed_minutes,
            'max_eating_speed_minutes': config.validation.max_eating_speed_minutes,
            'min_calories_per_100g': config.validation.min_calories_per_100g,
            'max_calories_per_100g': config.validation.max_calories_per_100g,
        },
        'age_factors': {
            'puppy_under_6_months': config.age_factors.puppy_under_6_months,
            'puppy_6_to_12_months': config.age_factors.puppy_6_to_12_months,
            'adult_neutered': config.age_factors.adult_neutered,
            'adult_intact': config.age_factors.adult_intact,
            'senior': config.age_factors.senior,
        },
        'rer': {
            'base_multiplier': config.rer.base_multiplier,
            'weight_exponent': config.rer.weight_exponent,
        },
        'schedule': {
            'default_start_time_hour': config.schedule.default_start_time_hour,
            'default_start_time_minute': config.schedule.default_start_time_minute,
            'default_gap_minutes': config.schedule.default_gap_minutes,
            'default_meals_per_day': config.schedule.default_meals_per_day,
            'meals_2_interval_hours': config.schedule.meals_2_interval_hours,
            'meals_3_interval_hours': config.schedule.meals_3_interval_hours,
            'min_gap_minutes': config.schedule.min_gap_minutes,
            'max_gap_minutes': config.schedule.max_gap_minutes,
            'min_meals_per_day': config.schedule.min_meals_per_day,
            'max_meals_per_day': config.schedule.max_meals_per_day,
        },
        'life_stage': {
            'dog_puppy_max_years': config.life_stage.dog_puppy_max_years,
            'dog_senior_min_years': config.life_stage.dog_senior_min_years,
            'cat_kitten_max_years': config.life_stage.cat_kitten_max_years,
            'cat_senior_min_years': config.life_stage.cat_senior_min_years,
        },
        'dog_foods': [
            {
                'name': f.name,
                'calories_per_100g': f.calories_per_100g,
                'brand': f.brand,
                'food_type': f.food_type
            }
            for f in config.default_dog_foods
        ],
        'cat_foods': [
            {
                'name': f.name,
                'calories_per_100g': f.calories_per_100g,
                'brand': f.brand,
                'food_type': f.food_type
            }
            for f in config.default_cat_foods
        ],
    }
    
    try:
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config_dict, f, indent=2, ensure_ascii=False)
    except IOError as e:
        raise IOError(f"保存配置文件失败: {e}")
