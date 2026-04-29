import unittest
from datetime import datetime, time, timedelta
from pet_feeder_manager import (
    Pet, Food, PetType, ActivityLevel, LifeStage,
    FoodDatabase, ScheduleGenerator, PetFeederManager,
    FeedingSlot, DailySchedule
)


class TestPet(unittest.TestCase):
    
    def setUp(self):
        self.dog_food = Food(
            name="成犬通用粮",
            pet_type=PetType.DOG,
            calories_per_100g=350,
            brand="皇家",
            food_type="干粮"
        )
        
        self.dog = Pet(
            name="测试狗",
            pet_type=PetType.DOG,
            weight_kg=25.0,
            age_years=3.0,
            is_neutered=True,
            activity_level=ActivityLevel.MODERATE,
            eating_speed_minutes=10,
            preferred_food=self.dog_food
        )
        
        self.cat = Pet(
            name="测试猫",
            pet_type=PetType.CAT,
            weight_kg=4.5,
            age_years=2.0,
            is_neutered=False,
            activity_level=ActivityLevel.LIGHT,
            eating_speed_minutes=5
        )
    
    def test_pet_creation(self):
        self.assertEqual(self.dog.name, "测试狗")
        self.assertEqual(self.dog.pet_type, PetType.DOG)
        self.assertEqual(self.dog.weight_kg, 25.0)
        self.assertEqual(self.dog.age_years, 3.0)
        self.assertTrue(self.dog.is_neutered)
        self.assertEqual(self.dog.activity_level, ActivityLevel.MODERATE)
    
    def test_life_stage_adult_dog(self):
        self.assertEqual(self.dog.get_life_stage(), LifeStage.ADULT)
    
    def test_life_stage_puppy(self):
        puppy = Pet(
            name="幼犬",
            pet_type=PetType.DOG,
            weight_kg=5.0,
            age_years=0.5,
            is_neutered=False,
            activity_level=ActivityLevel.ACTIVE
        )
        self.assertEqual(puppy.get_life_stage(), LifeStage.PUPPY_KITTEN)
    
    def test_life_stage_senior_dog(self):
        senior_dog = Pet(
            name="老狗",
            pet_type=PetType.DOG,
            weight_kg=20.0,
            age_years=8.0,
            is_neutered=True,
            activity_level=ActivityLevel.SEDENTARY
        )
        self.assertEqual(senior_dog.get_life_stage(), LifeStage.SENIOR)
    
    def test_rer_calculation(self):
        rer = self.dog.calculate_rer()
        expected = 70 * (25.0 ** 0.75)
        self.assertAlmostEqual(rer, expected, places=2)
    
    def test_age_factor_adult_neutered(self):
        self.dog.is_neutered = True
        factor = self.dog.get_age_factor()
        self.assertEqual(factor, 1.2)
    
    def test_age_factor_adult_intact(self):
        self.dog.is_neutered = False
        factor = self.dog.get_age_factor()
        self.assertEqual(factor, 1.4)
    
    def test_daily_calories(self):
        rer = self.dog.calculate_rer()
        age_factor = self.dog.get_age_factor()
        activity_factor = self.dog.activity_level.value
        expected = rer * age_factor * activity_factor
        
        actual = self.dog.calculate_daily_calories()
        self.assertAlmostEqual(actual, expected, places=2)
    
    def test_feeding_amount(self):
        daily_calories = self.dog.calculate_daily_calories()
        expected_grams = (daily_calories / self.dog_food.calories_per_100g) * 100
        
        actual_grams = self.dog.calculate_feeding_amount()
        self.assertAlmostEqual(actual_grams, expected_grams, places=2)
    
    def test_feeding_amount_no_food(self):
        with self.assertRaises(ValueError):
            self.cat.calculate_feeding_amount()
    
    def test_pet_str(self):
        str_repr = str(self.dog)
        self.assertIn("测试狗", str_repr)
        self.assertIn("狗", str_repr)
        self.assertIn("已绝育", str_repr)


class TestFood(unittest.TestCase):
    
    def test_food_creation(self):
        food = Food(
            name="猫粮",
            pet_type=PetType.CAT,
            calories_per_100g=370,
            brand="皇家",
            food_type="干粮"
        )
        self.assertEqual(food.name, "猫粮")
        self.assertEqual(food.pet_type, PetType.CAT)
        self.assertEqual(food.calories_per_100g, 370)
        self.assertEqual(food.brand, "皇家")
        self.assertEqual(food.food_type, "干粮")
    
    def test_food_str(self):
        food = Food(
            name="猫粮",
            pet_type=PetType.CAT,
            calories_per_100g=370,
            brand="皇家",
            food_type="干粮"
        )
        str_repr = str(food)
        self.assertIn("皇家", str_repr)
        self.assertIn("猫粮", str_repr)
        self.assertIn("370", str_repr)


class TestFoodDatabase(unittest.TestCase):
    
    def setUp(self):
        self.db = FoodDatabase()
    
    def test_initial_dog_foods(self):
        dog_foods = self.db.get_foods_by_type(PetType.DOG)
        self.assertEqual(len(dog_foods), 6)
        for food in dog_foods:
            self.assertEqual(food.pet_type, PetType.DOG)
    
    def test_initial_cat_foods(self):
        cat_foods = self.db.get_foods_by_type(PetType.CAT)
        self.assertEqual(len(cat_foods), 6)
        for food in cat_foods:
            self.assertEqual(food.pet_type, PetType.CAT)
    
    def test_add_food(self):
        new_food = Food(
            name="测试粮",
            pet_type=PetType.DOG,
            calories_per_100g=400,
            brand="测试品牌",
            food_type="干粮"
        )
        
        initial_count = len(self.db.get_foods_by_type(PetType.DOG))
        self.db.add_food(new_food)
        new_count = len(self.db.get_foods_by_type(PetType.DOG))
        
        self.assertEqual(new_count, initial_count + 1)


class TestScheduleGenerator(unittest.TestCase):
    
    def setUp(self):
        self.generator = ScheduleGenerator(gap_minutes=5)
        
        dog_food = Food("狗粮", PetType.DOG, 350)
        cat_food = Food("猫粮", PetType.CAT, 370)
        
        self.pet_slow = Pet(
            name="慢食狗",
            pet_type=PetType.DOG,
            weight_kg=25.0,
            age_years=3.0,
            is_neutered=True,
            activity_level=ActivityLevel.MODERATE,
            eating_speed_minutes=15,
            preferred_food=dog_food
        )
        
        self.pet_fast = Pet(
            name="快食猫",
            pet_type=PetType.CAT,
            weight_kg=4.5,
            age_years=2.0,
            is_neutered=False,
            activity_level=ActivityLevel.LIGHT,
            eating_speed_minutes=5,
            preferred_food=cat_food
        )
    
    def test_generate_single_pet_schedule(self):
        schedule = self.generator.generate_schedule(
            pets=[self.pet_slow],
            start_time=time(7, 0),
            meals_per_day=2
        )
        
        self.assertEqual(len(schedule.slots), 2)
        
        first_meal_start = schedule.slots[0].start_time
        self.assertEqual(first_meal_start.hour, 7)
        self.assertEqual(first_meal_start.minute, 0)
        
        second_meal_start = schedule.slots[1].start_time
        self.assertEqual(second_meal_start.hour, 19)
    
    def test_generate_multi_pet_schedule(self):
        schedule = self.generator.generate_schedule(
            pets=[self.pet_fast, self.pet_slow],
            start_time=time(7, 0),
            meals_per_day=2
        )
        
        self.assertEqual(len(schedule.slots), 4)
        
        first_slot = schedule.slots[0]
        self.assertEqual(first_slot.pet_name, "慢食狗")
        
        second_slot = schedule.slots[1]
        self.assertEqual(second_slot.pet_name, "快食猫")
        
        expected_gap = timedelta(minutes=5)
        first_end = datetime.combine(datetime.now().date(), first_slot.end_time)
        second_start = datetime.combine(datetime.now().date(), second_slot.start_time)
        actual_gap = second_start - first_end
        self.assertEqual(actual_gap, expected_gap)
    
    def test_feeding_slot_order(self):
        schedule = self.generator.generate_schedule(
            pets=[self.pet_fast, self.pet_slow],
            start_time=time(7, 0),
            meals_per_day=1
        )
        
        times = [slot.start_time for slot in schedule.slots]
        sorted_times = sorted(times)
        self.assertEqual(times, sorted_times)


class TestPetFeederManager(unittest.TestCase):
    
    def setUp(self):
        self.manager = PetFeederManager()
        
        self.pet = Pet(
            name="测试宠物",
            pet_type=PetType.DOG,
            weight_kg=25.0,
            age_years=3.0,
            is_neutered=True,
            activity_level=ActivityLevel.MODERATE
        )
    
    def test_add_pet(self):
        self.assertEqual(len(self.manager.pets), 0)
        self.manager.add_pet(self.pet)
        self.assertEqual(len(self.manager.pets), 1)
        self.assertEqual(self.manager.pets[0].name, "测试宠物")
    
    def test_find_pet(self):
        self.manager.add_pet(self.pet)
        found = self.manager.find_pet("测试宠物")
        self.assertIsNotNone(found)
        self.assertEqual(found.name, "测试宠物")
    
    def test_find_pet_not_found(self):
        found = self.manager.find_pet("不存在的宠物")
        self.assertIsNone(found)
    
    def test_remove_pet(self):
        self.manager.add_pet(self.pet)
        self.assertEqual(len(self.manager.pets), 1)
        
        result = self.manager.remove_pet("测试宠物")
        self.assertTrue(result)
        self.assertEqual(len(self.manager.pets), 0)
    
    def test_remove_pet_not_found(self):
        result = self.manager.remove_pet("不存在的宠物")
        self.assertFalse(result)


class TestDailySchedule(unittest.TestCase):
    
    def test_add_and_sort_slots(self):
        schedule = DailySchedule(date=datetime.now().date())
        
        slot1 = FeedingSlot(
            pet_name="宠物1",
            start_time=time(10, 0),
            end_time=time(10, 15),
            feeding_grams=100,
            food_name="狗粮"
        )
        
        slot2 = FeedingSlot(
            pet_name="宠物2",
            start_time=time(9, 0),
            end_time=time(9, 10),
            feeding_grams=50,
            food_name="猫粮"
        )
        
        schedule.add_slot(slot1)
        schedule.add_slot(slot2)
        
        self.assertEqual(schedule.slots[0].start_time, time(9, 0))
        self.assertEqual(schedule.slots[1].start_time, time(10, 0))


class TestIntegration(unittest.TestCase):
    
    def test_full_workflow(self):
        manager = PetFeederManager()
        
        dog_food = manager.food_db.get_foods_by_type(PetType.DOG)[0]
        cat_food = manager.food_db.get_foods_by_type(PetType.CAT)[0]
        
        dog = Pet(
            name="大黄",
            pet_type=PetType.DOG,
            weight_kg=25.0,
            age_years=3.0,
            is_neutered=True,
            activity_level=ActivityLevel.MODERATE,
            eating_speed_minutes=10,
            preferred_food=dog_food
        )
        
        cat = Pet(
            name="小橘",
            pet_type=PetType.CAT,
            weight_kg=4.5,
            age_years=2.0,
            is_neutered=False,
            activity_level=ActivityLevel.LIGHT,
            eating_speed_minutes=5,
            preferred_food=cat_food
        )
        
        manager.add_pet(dog)
        manager.add_pet(cat)
        
        self.assertEqual(len(manager.pets), 2)
        
        dog_calories = dog.calculate_daily_calories()
        cat_calories = cat.calculate_daily_calories()
        
        self.assertGreater(dog_calories, 0)
        self.assertGreater(cat_calories, 0)
        
        dog_grams = dog.calculate_feeding_amount()
        cat_grams = cat.calculate_feeding_amount()
        
        self.assertGreater(dog_grams, 0)
        self.assertGreater(cat_grams, 0)
        
        schedule = manager.schedule_generator.generate_schedule(
            pets=[dog, cat],
            start_time=time(7, 30),
            meals_per_day=2
        )
        
        self.assertEqual(len(schedule.slots), 4)
        
        first_pet = schedule.slots[0].pet_name
        self.assertEqual(first_pet, "大黄")
        
        manager.remove_pet("小橘")
        self.assertEqual(len(manager.pets), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
