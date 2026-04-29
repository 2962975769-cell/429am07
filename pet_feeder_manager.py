from dataclasses import dataclass, field
from typing import List, Dict, Optional
from enum import Enum
from datetime import datetime, time, timedelta
import json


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
    
    def get_life_stage(self) -> LifeStage:
        if self.pet_type == PetType.DOG:
            if self.age_years < 1:
                return LifeStage.PUPPY_KITTEN
            elif self.age_years > 7:
                return LifeStage.SENIOR
            else:
                return LifeStage.ADULT
        else:
            if self.age_years < 1:
                return LifeStage.PUPPY_KITTEN
            elif self.age_years > 10:
                return LifeStage.SENIOR
            else:
                return LifeStage.ADULT
    
    def get_age_factor(self) -> float:
        life_stage = self.get_life_stage()
        if life_stage == LifeStage.PUPPY_KITTEN:
            return 2.0 if self.age_years < 0.5 else 1.6
        elif life_stage == LifeStage.SENIOR:
            return 0.8
        else:
            return 1.2 if self.is_neutered else 1.4
    
    def calculate_rer(self) -> float:
        return 70 * (self.weight_kg ** 0.75)
    
    def calculate_daily_calories(self) -> float:
        rer = self.calculate_rer()
        age_factor = self.get_age_factor()
        activity_factor = self.activity_level.value
        return rer * age_factor * activity_factor
    
    def calculate_feeding_amount(self, food: Food = None) -> float:
        if food is None:
            food = self.preferred_food
        
        if food is None:
            raise ValueError("没有指定食物")
        
        daily_calories = self.calculate_daily_calories()
        grams = (daily_calories / food.calories_per_100g) * 100
        return grams
    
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
        return (f"{self.start_time.strftime('%H:%M')} - {self.end_time.strftime('%H:%M')}: "
                f"{self.pet_name} | {self.food_name} | {self.feeding_grams:.1f}克")


@dataclass
class DailySchedule:
    date: datetime.date
    slots: List[FeedingSlot] = field(default_factory=list)
    
    def add_slot(self, slot: FeedingSlot):
        self.slots.append(slot)
        self.slots.sort(key=lambda x: x.start_time)
    
    def display(self):
        print(f"\n=== {self.date} 喂食时间表 ===")
        for i, slot in enumerate(self.slots, 1):
            print(f"{i}. {slot}")
        print("=" * 50)


class FoodDatabase:
    def __init__(self):
        self.foods: Dict[str, List[Food]] = {}
        self._initialize_default_foods()
    
    def _initialize_default_foods(self):
        dog_foods = [
            Food("成犬通用粮", PetType.DOG, 350, "皇家", "干粮"),
            Food("幼犬粮", PetType.DOG, 380, "皇家", "干粮"),
            Food("老年犬粮", PetType.DOG, 320, "皇家", "干粮"),
            Food("牛肉成犬粮", PetType.DOG, 360, "渴望", "干粮"),
            Food("无谷低敏粮", PetType.DOG, 340, "百利", "干粮"),
            Food("鸡肉罐头", PetType.DOG, 95, "希尔斯", "湿粮"),
        ]
        
        cat_foods = [
            Food("成猫通用粮", PetType.CAT, 370, "皇家", "干粮"),
            Food("幼猫粮", PetType.CAT, 390, "皇家", "干粮"),
            Food("老年猫粮", PetType.CAT, 330, "皇家", "干粮"),
            Food("鸡肉猫粮", PetType.CAT, 365, "渴望", "干粮"),
            Food("无谷猫粮", PetType.CAT, 355, "百利", "干粮"),
            Food("金枪鱼罐头", PetType.CAT, 100, "希尔斯", "湿粮"),
        ]
        
        self.foods["狗"] = dog_foods
        self.foods["猫"] = cat_foods
    
    def get_foods_by_type(self, pet_type: PetType) -> List[Food]:
        return self.foods.get(pet_type.value, [])
    
    def add_food(self, food: Food):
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
    def __init__(self, gap_minutes: int = 5):
        self.gap_minutes = gap_minutes
    
    def generate_schedule(
        self,
        pets: List[Pet],
        start_time: time = time(7, 0),
        meals_per_day: int = 2,
        date: Optional[datetime.date] = None
    ) -> DailySchedule:
        
        if date is None:
            date = datetime.now().date()
        
        schedule = DailySchedule(date=date)
        
        meals_interval_hours = 12 if meals_per_day == 2 else 8
        pets_sorted = sorted(pets, key=lambda p: p.eating_speed_minutes, reverse=True)
        
        for meal_num in range(meals_per_day):
            current_start = datetime.combine(date, start_time) + timedelta(hours=meal_num * meals_interval_hours)
            
            for pet in pets_sorted:
                if pet.preferred_food is None:
                    continue
                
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
        
        return schedule


class PetFeederManager:
    def __init__(self):
        self.pets: List[Pet] = []
        self.food_db = FoodDatabase()
        self.schedule_generator = ScheduleGenerator()
    
    def add_pet(self, pet: Pet):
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
    
    def display_pets(self):
        if not self.pets:
            print("还没有添加宠物")
            return
        
        print("\n=== 宠物列表 ===")
        for i, pet in enumerate(self.pets, 1):
            print(f"{i}. {pet}")
            print(f"   每日所需卡路里: {pet.calculate_daily_calories():.1f} kcal")
            if pet.preferred_food:
                grams = pet.calculate_feeding_amount()
                print(f"   每日喂食量({pet.preferred_food.name}): {grams:.1f} 克")
        print("=" * 50)
    
    def display_pet_details(self, pet: Pet):
        print(f"\n=== {pet.name} 详细信息 ===")
        print(f"品种类型: {pet.pet_type.value}")
        print(f"年龄: {pet.age_years} 岁")
        print(f"体重: {pet.weight_kg} kg")
        print(f"绝育状态: {'已绝育' if pet.is_neutered else '未绝育'}")
        print(f"生命阶段: {pet.get_life_stage().value}")
        print(f"活动水平系数: {pet.activity_level.value}")
        print(f"静息能量消耗(RER): {pet.calculate_rer():.1f} kcal/天")
        print(f"每日所需总卡路里: {pet.calculate_daily_calories():.1f} kcal")
        print(f"进食速度: {pet.eating_speed_minutes} 分钟")
        
        if pet.preferred_food:
            grams = pet.calculate_feeding_amount()
            print(f"\n--- 喂食建议 ({pet.preferred_food.name}) ---")
            print(f"食物热量: {pet.preferred_food.calories_per_100g} kcal/100g")
            print(f"每日总喂食量: {grams:.1f} 克")
            print(f"分2次喂食: 每次 {grams/2:.1f} 克")
            print(f"分3次喂食: 每次 {grams/3:.1f} 克")
        print("=" * 50)
