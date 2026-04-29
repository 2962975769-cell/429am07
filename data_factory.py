from typing import List, Optional, Dict, Any
from datetime import time

from config import get_config, AppConfig, DefaultFoodItem
from pet_feeder_manager import (
    Pet, Food, PetType, ActivityLevel, LifeStage,
    PetFeederManager, FoodDatabase, ScheduleGenerator
)
from exceptions import ValidationError


class PetFactory:
    def __init__(self, config: Optional[AppConfig] = None):
        self._config = config or get_config()
    
    @property
    def config(self) -> AppConfig:
        return self._config
    
    def create_dog(
        self,
        name: str,
        weight_kg: float,
        age_years: float,
        is_neutered: bool = True,
        activity_level: ActivityLevel = ActivityLevel.MODERATE,
        eating_speed_minutes: int = 10,
        preferred_food: Optional[Food] = None
    ) -> Pet:
        return Pet(
            name=name,
            pet_type=PetType.DOG,
            weight_kg=weight_kg,
            age_years=age_years,
            is_neutered=is_neutered,
            activity_level=activity_level,
            eating_speed_minutes=eating_speed_minutes,
            preferred_food=preferred_food
        )
    
    def create_cat(
        self,
        name: str,
        weight_kg: float,
        age_years: float,
        is_neutered: bool = True,
        activity_level: ActivityLevel = ActivityLevel.LIGHT,
        eating_speed_minutes: int = 5,
        preferred_food: Optional[Food] = None
    ) -> Pet:
        return Pet(
            name=name,
            pet_type=PetType.CAT,
            weight_kg=weight_kg,
            age_years=age_years,
            is_neutered=is_neutered,
            activity_level=activity_level,
            eating_speed_minutes=eating_speed_minutes,
            preferred_food=preferred_food
        )
    
    def create_adult_neutered_dog(
        self,
        name: str = "成年狗",
        weight_kg: float = 25.0
    ) -> Pet:
        return self.create_dog(
            name=name,
            weight_kg=weight_kg,
            age_years=3.0,
            is_neutered=True,
            activity_level=ActivityLevel.MODERATE,
            eating_speed_minutes=10
        )
    
    def create_puppy(
        self,
        name: str = "幼犬",
        weight_kg: float = 5.0
    ) -> Pet:
        return self.create_dog(
            name=name,
            weight_kg=weight_kg,
            age_years=0.5,
            is_neutered=False,
            activity_level=ActivityLevel.ACTIVE,
            eating_speed_minutes=8
        )
    
    def create_senior_dog(
        self,
        name: str = "老狗",
        weight_kg: float = 20.0
    ) -> Pet:
        return self.create_dog(
            name=name,
            weight_kg=weight_kg,
            age_years=8.0,
            is_neutered=True,
            activity_level=ActivityLevel.LIGHT,
            eating_speed_minutes=12
        )
    
    def create_adult_neutered_cat(
        self,
        name: str = "成年猫",
        weight_kg: float = 4.5
    ) -> Pet:
        return self.create_cat(
            name=name,
            weight_kg=weight_kg,
            age_years=3.0,
            is_neutered=True,
            activity_level=ActivityLevel.LIGHT,
            eating_speed_minutes=5
        )
    
    def create_kitten(
        self,
        name: str = "幼猫",
        weight_kg: float = 1.5
    ) -> Pet:
        return self.create_cat(
            name=name,
            weight_kg=weight_kg,
            age_years=0.4,
            is_neutered=False,
            activity_level=ActivityLevel.MODERATE,
            eating_speed_minutes=6
        )
    
    def create_from_dict(self, data: Dict[str, Any]) -> Pet:
        pet_type_str = data.get('pet_type', 'dog').lower()
        pet_type = PetType.DOG if pet_type_str in ['dog', '狗'] else PetType.CAT
        
        activity_str = data.get('activity_level', 'moderate').upper()
        activity_map = {
            'SEDENTARY': ActivityLevel.SEDENTARY,
            'LIGHT': ActivityLevel.LIGHT,
            'MODERATE': ActivityLevel.MODERATE,
            'ACTIVE': ActivityLevel.ACTIVE,
            'VERY_ACTIVE': ActivityLevel.VERY_ACTIVE
        }
        activity_level = activity_map.get(activity_str, ActivityLevel.MODERATE)
        
        return Pet(
            name=data['name'],
            pet_type=pet_type,
            weight_kg=float(data['weight_kg']),
            age_years=float(data['age_years']),
            is_neutered=bool(data.get('is_neutered', True)),
            activity_level=activity_level,
            eating_speed_minutes=int(data.get('eating_speed_minutes', 5)),
            preferred_food=data.get('preferred_food')
        )


class FoodFactory:
    def __init__(self, config: Optional[AppConfig] = None):
        self._config = config or get_config()
    
    @property
    def config(self) -> AppConfig:
        return self._config
    
    def create_dog_food(
        self,
        name: str,
        calories_per_100g: float,
        brand: str = "未知品牌",
        food_type: str = "干粮"
    ) -> Food:
        return Food(
            name=name,
            pet_type=PetType.DOG,
            calories_per_100g=calories_per_100g,
            brand=brand,
            food_type=food_type
        )
    
    def create_cat_food(
        self,
        name: str,
        calories_per_100g: float,
        brand: str = "未知品牌",
        food_type: str = "干粮"
    ) -> Food:
        return Food(
            name=name,
            pet_type=PetType.CAT,
            calories_per_100g=calories_per_100g,
            brand=brand,
            food_type=food_type
        )
    
    def create_standard_dog_dry_food(self) -> Food:
        return self.create_dog_food(
            name="标准成犬粮",
            calories_per_100g=350,
            brand="标准品牌",
            food_type="干粮"
        )
    
    def create_standard_cat_dry_food(self) -> Food:
        return self.create_cat_food(
            name="标准成猫粮",
            calories_per_100g=370,
            brand="标准品牌",
            food_type="干粮"
        )
    
    def create_dog_wet_food(self) -> Food:
        return self.create_dog_food(
            name="湿粮罐头",
            calories_per_100g=95,
            brand="标准品牌",
            food_type="湿粮"
        )
    
    def create_from_config_item(self, item: DefaultFoodItem, pet_type: PetType) -> Food:
        return Food(
            name=item.name,
            pet_type=pet_type,
            calories_per_100g=item.calories_per_100g,
            brand=item.brand,
            food_type=item.food_type
        )


class DemoDataFactory:
    def __init__(self, config: Optional[AppConfig] = None):
        self._config = config or get_config()
        self.pet_factory = PetFactory(self._config)
        self.food_factory = FoodFactory(self._config)
    
    @property
    def config(self) -> AppConfig:
        return self._config
    
    def create_demo_scenario(self) -> PetFeederManager:
        manager = PetFeederManager(self._config)
        
        dog_foods = manager.food_db.get_foods_by_type(PetType.DOG)
        cat_foods = manager.food_db.get_foods_by_type(PetType.CAT)
        
        dog1 = self.pet_factory.create_dog(
            name="大黄",
            weight_kg=25.0,
            age_years=3.0,
            is_neutered=True,
            activity_level=ActivityLevel.MODERATE,
            eating_speed_minutes=10,
            preferred_food=dog_foods[0] if dog_foods else None
        )
        
        dog2 = self.pet_factory.create_dog(
            name="黑豆",
            weight_kg=15.0,
            age_years=5.0,
            is_neutered=True,
            activity_level=ActivityLevel.LIGHT,
            eating_speed_minutes=8,
            preferred_food=dog_foods[2] if len(dog_foods) > 2 else (dog_foods[0] if dog_foods else None)
        )
        
        cat1 = self.pet_factory.create_cat(
            name="小橘",
            weight_kg=4.5,
            age_years=2.0,
            is_neutered=False,
            activity_level=ActivityLevel.LIGHT,
            eating_speed_minutes=5,
            preferred_food=cat_foods[0] if cat_foods else None
        )
        
        manager.add_pet(dog1)
        manager.add_pet(dog2)
        manager.add_pet(cat1)
        
        return manager
    
    def create_test_pets(self) -> List[Pet]:
        food1 = self.food_factory.create_standard_dog_dry_food()
        food2 = self.food_factory.create_standard_cat_dry_food()
        
        return [
            self.pet_factory.create_adult_neutered_dog("测试狗1", 20.0),
            self.pet_factory.create_puppy("测试幼犬", 6.0),
            self.pet_factory.create_adult_neutered_cat("测试猫1", 4.0),
        ]
    
    def create_edge_case_pet_data(self) -> Dict[str, Dict[str, Any]]:
        cfg = self.config.validation
        
        return {
            'min_weight': {
                'name': '轻量宠物',
                'pet_type': 'dog',
                'weight_kg': cfg.min_weight_kg,
                'age_years': 3.0,
                'is_neutered': True,
                'activity_level': 'MODERATE',
                'eating_speed_minutes': 5
            },
            'max_weight': {
                'name': '重量级宠物',
                'pet_type': 'dog',
                'weight_kg': cfg.max_weight_kg,
                'age_years': 5.0,
                'is_neutered': True,
                'activity_level': 'LIGHT',
                'eating_speed_minutes': 15
            },
            'min_age': {
                'name': '新生宠物',
                'pet_type': 'cat',
                'weight_kg': 0.5,
                'age_years': cfg.min_age_years,
                'is_neutered': False,
                'activity_level': 'MODERATE',
                'eating_speed_minutes': 10
            },
            'max_age': {
                'name': '长寿宠物',
                'pet_type': 'dog',
                'weight_kg': 15.0,
                'age_years': cfg.max_age_years,
                'is_neutered': True,
                'activity_level': 'SEDENTARY',
                'eating_speed_minutes': 20
            },
            'min_eating_speed': {
                'name': '快食宠物',
                'pet_type': 'dog',
                'weight_kg': 25.0,
                'age_years': 3.0,
                'is_neutered': True,
                'activity_level': 'MODERATE',
                'eating_speed_minutes': cfg.min_eating_speed_minutes
            },
            'max_eating_speed': {
                'name': '慢食宠物',
                'pet_type': 'cat',
                'weight_kg': 5.0,
                'age_years': 4.0,
                'is_neutered': True,
                'activity_level': 'LIGHT',
                'eating_speed_minutes': cfg.max_eating_speed_minutes
            }
        }
    
    def create_invalid_pet_data(self) -> Dict[str, Dict[str, Any]]:
        cfg = self.config.validation
        
        return {
            'zero_weight': {
                'name': '零体重',
                'pet_type': 'dog',
                'weight_kg': 0.0,
                'age_years': 3.0,
                'is_neutered': True,
                'activity_level': 'MODERATE',
                'eating_speed_minutes': 5
            },
            'negative_weight': {
                'name': '负体重',
                'pet_type': 'dog',
                'weight_kg': -5.0,
                'age_years': 3.0,
                'is_neutered': True,
                'activity_level': 'MODERATE',
                'eating_speed_minutes': 5
            },
            'excessive_weight': {
                'name': '超重',
                'pet_type': 'dog',
                'weight_kg': cfg.max_weight_kg + 100,
                'age_years': 3.0,
                'is_neutered': True,
                'activity_level': 'MODERATE',
                'eating_speed_minutes': 5
            },
            'negative_age': {
                'name': '负年龄',
                'pet_type': 'cat',
                'weight_kg': 4.0,
                'age_years': -1.0,
                'is_neutered': True,
                'activity_level': 'LIGHT',
                'eating_speed_minutes': 5
            },
            'excessive_age': {
                'name': '超龄',
                'pet_type': 'dog',
                'weight_kg': 20.0,
                'age_years': cfg.max_age_years + 10,
                'is_neutered': True,
                'activity_level': 'LIGHT',
                'eating_speed_minutes': 10
            },
            'zero_eating_speed': {
                'name': '零速度',
                'pet_type': 'dog',
                'weight_kg': 25.0,
                'age_years': 3.0,
                'is_neutered': True,
                'activity_level': 'MODERATE',
                'eating_speed_minutes': 0
            },
            'negative_eating_speed': {
                'name': '负速度',
                'pet_type': 'cat',
                'weight_kg': 4.0,
                'age_years': 3.0,
                'is_neutered': True,
                'activity_level': 'LIGHT',
                'eating_speed_minutes': -5
            },
            'empty_name': {
                'name': '',
                'pet_type': 'dog',
                'weight_kg': 25.0,
                'age_years': 3.0,
                'is_neutered': True,
                'activity_level': 'MODERATE',
                'eating_speed_minutes': 5
            },
            'whitespace_name': {
                'name': '   ',
                'pet_type': 'dog',
                'weight_kg': 25.0,
                'age_years': 3.0,
                'is_neutered': True,
                'activity_level': 'MODERATE',
                'eating_speed_minutes': 5
            }
        }
    
    def create_invalid_food_data(self) -> Dict[str, Dict[str, Any]]:
        cfg = self.config.validation
        
        return {
            'zero_calories': {
                'name': '零卡粮',
                'pet_type': PetType.DOG,
                'calories_per_100g': 0.0,
                'brand': '测试',
                'food_type': '干粮'
            },
            'negative_calories': {
                'name': '负卡粮',
                'pet_type': PetType.CAT,
                'calories_per_100g': -100.0,
                'brand': '测试',
                'food_type': '干粮'
            },
            'excessive_calories': {
                'name': '超高卡粮',
                'pet_type': PetType.DOG,
                'calories_per_100g': cfg.max_calories_per_100g + 1000,
                'brand': '测试',
                'food_type': '干粮'
            },
            'empty_name': {
                'name': '',
                'pet_type': PetType.DOG,
                'calories_per_100g': 350.0,
                'brand': '测试',
                'food_type': '干粮'
            }
        }


_pet_factory: Optional[PetFactory] = None
_food_factory: Optional[FoodFactory] = None
_demo_factory: Optional[DemoDataFactory] = None


def get_pet_factory() -> PetFactory:
    global _pet_factory
    if _pet_factory is None:
        _pet_factory = PetFactory()
    return _pet_factory


def get_food_factory() -> FoodFactory:
    global _food_factory
    if _food_factory is None:
        _food_factory = FoodFactory()
    return _food_factory


def get_demo_factory() -> DemoDataFactory:
    global _demo_factory
    if _demo_factory is None:
        _demo_factory = DemoDataFactory()
    return _demo_factory
