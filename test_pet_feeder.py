import unittest
from datetime import datetime, date, time, timedelta
from typing import Dict, Any

from pet_feeder_manager import (
    Pet, Food, PetType, ActivityLevel, LifeStage,
    FoodDatabase, ScheduleGenerator, PetFeederManager,
    FeedingSlot, DailySchedule
)
from config import get_config, AppConfig, PetValidationConfig
from exceptions import (
    ValidationError, PetValidationError, FoodValidationError,
    WeightValidationError, AgeValidationError, EatingSpeedValidationError,
    CaloriesValidationError,
    NoFoodSelectedError, ZeroCaloriesError,
    InvalidFeedingCalculationError,
    EmptyPetsListError, EmptyFoodListError,
    PetNotFoundError, FoodNotFoundError, InvalidOperationError,
    ScheduleValidationError, MealsPerDayValidationError,
    GapValidationError
)
from data_factory import (
    PetFactory, FoodFactory, DemoDataFactory,
    get_pet_factory, get_food_factory, get_demo_factory
)
from validators import (
    PetValidator, FoodValidator, ScheduleValidator,
    get_pet_validator, get_food_validator, get_schedule_validator,
    validate_weight, validate_age, validate_eating_speed,
    validate_calories, validate_meals_per_day, validate_gap_minutes
)
from time_provider import (
    TimeProvider, FixedTimeProvider, SystemTimeProvider,
    get_time_provider, set_time_provider, reset_time_provider,
    with_fixed_time, get_fixed_time_provider_for_test
)
from test_config import (
    TestConstants, get_test_constants, reset_test_constants
)


TEST_DATE = date(2024, 1, 15)
TEST_START_TIME = time(7, 0)


class BasePetFeederTestCase(unittest.TestCase):
    fixed_time: datetime = datetime(2024, 1, 15, 8, 0, 0)
    time_provider: FixedTimeProvider
    test_constants: TestConstants
    _original_provider: Any = None

    @classmethod
    def setUpClass(cls):
        cls._original_provider = get_time_provider()
        cls.time_provider = FixedTimeProvider(cls.fixed_time)
        cls.test_constants = get_test_constants()

    def setUp(self):
        set_time_provider(self.time_provider)

    def tearDown(self):
        reset_time_provider()
        if self._original_provider is not None:
            set_time_provider(self._original_provider)

    @classmethod
    def tearDownClass(cls):
        reset_test_constants()
        reset_time_provider()

    def create_manager_with_fixed_time(self) -> PetFeederManager:
        return PetFeederManager(time_provider=self.time_provider)

    def create_generator_with_fixed_time(self, gap_minutes: int = 5) -> ScheduleGenerator:
        return ScheduleGenerator(gap_minutes=gap_minutes, time_provider=self.time_provider)

    def get_test_date(self) -> date:
        return self.time_provider.today()


class TestConfigModule(unittest.TestCase):
    
    def setUp(self):
        self.config = get_config()
    
    def test_default_config_loaded(self):
        self.assertIsInstance(self.config, AppConfig)
        self.assertIsInstance(self.config.validation, PetValidationConfig)
    
    def test_default_validation_ranges(self):
        v = self.config.validation
        self.assertEqual(v.min_weight_kg, 0.01)
        self.assertEqual(v.max_weight_kg, 200.0)
        self.assertEqual(v.min_age_years, 0.0)
        self.assertEqual(v.max_age_years, 50.0)
        self.assertEqual(v.min_eating_speed_minutes, 1)
        self.assertEqual(v.max_eating_speed_minutes, 120)
        self.assertEqual(v.min_calories_per_100g, 10.0)
        self.assertEqual(v.max_calories_per_100g, 1000.0)
    
    def test_default_dog_foods(self):
        foods = self.config.default_dog_foods
        self.assertEqual(len(foods), 6)
        for f in foods:
            self.assertGreater(f.calories_per_100g, 0)
    
    def test_default_cat_foods(self):
        foods = self.config.default_cat_foods
        self.assertEqual(len(foods), 6)
    
    def test_schedule_config(self):
        s = self.config.schedule
        self.assertEqual(s.default_start_time_hour, 7)
        self.assertEqual(s.default_gap_minutes, 5)
        self.assertEqual(s.default_meals_per_day, 2)
    
    def test_get_meals_interval(self):
        self.assertEqual(self.config.get_meals_interval(2), 12)
        self.assertEqual(self.config.get_meals_interval(3), 8)


class TestValidators(unittest.TestCase):
    
    def setUp(self):
        self.config = get_config()
        self.pet_validator = get_pet_validator()
        self.food_validator = get_food_validator()
        self.schedule_validator = get_schedule_validator()
    
    def test_validate_weight_normal(self):
        result = validate_weight(25.0)
        self.assertEqual(result, 25.0)
    
    def test_validate_weight_boundary_min(self):
        result = validate_weight(self.config.validation.min_weight_kg)
        self.assertEqual(result, self.config.validation.min_weight_kg)
    
    def test_validate_weight_boundary_max(self):
        result = validate_weight(self.config.validation.max_weight_kg)
        self.assertEqual(result, self.config.validation.max_weight_kg)
    
    def test_validate_weight_zero_raises_error(self):
        with self.assertRaises(WeightValidationError):
            validate_weight(0.0)
    
    def test_validate_weight_negative_raises_error(self):
        with self.assertRaises(WeightValidationError):
            validate_weight(-5.0)
    
    def test_validate_weight_excessive_raises_error(self):
        with self.assertRaises(WeightValidationError):
            validate_weight(self.config.validation.max_weight_kg + 100)
    
    def test_validate_weight_invalid_type(self):
        with self.assertRaises(PetValidationError):
            validate_weight("abc")
    
    def test_validate_age_normal(self):
        result = validate_age(3.0)
        self.assertEqual(result, 3.0)
    
    def test_validate_age_boundary_min(self):
        result = validate_age(self.config.validation.min_age_years)
        self.assertEqual(result, self.config.validation.min_age_years)
    
    def test_validate_age_boundary_max(self):
        result = validate_age(self.config.validation.max_age_years)
        self.assertEqual(result, self.config.validation.max_age_years)
    
    def test_validate_age_negative_raises_error(self):
        with self.assertRaises(AgeValidationError):
            validate_age(-1.0)
    
    def test_validate_age_excessive_raises_error(self):
        with self.assertRaises(AgeValidationError):
            validate_age(self.config.validation.max_age_years + 10)
    
    def test_validate_eating_speed_normal(self):
        result = validate_eating_speed(10)
        self.assertEqual(result, 10)
    
    def test_validate_eating_speed_boundary_min(self):
        result = validate_eating_speed(self.config.validation.min_eating_speed_minutes)
        self.assertEqual(result, self.config.validation.min_eating_speed_minutes)
    
    def test_validate_eating_speed_boundary_max(self):
        result = validate_eating_speed(self.config.validation.max_eating_speed_minutes)
        self.assertEqual(result, self.config.validation.max_eating_speed_minutes)
    
    def test_validate_eating_speed_zero_raises_error(self):
        with self.assertRaises(EatingSpeedValidationError):
            validate_eating_speed(0)
    
    def test_validate_eating_speed_negative_raises_error(self):
        with self.assertRaises(EatingSpeedValidationError):
            validate_eating_speed(-5)
    
    def test_validate_calories_normal(self):
        result = validate_calories(350.0)
        self.assertEqual(result, 350.0)
    
    def test_validate_calories_zero_raises_error(self):
        with self.assertRaises(CaloriesValidationError):
            validate_calories(0.0)
    
    def test_validate_calories_negative_raises_error(self):
        with self.assertRaises(CaloriesValidationError):
            validate_calories(-100.0)
    
    def test_validate_calories_excessive_raises_error(self):
        with self.assertRaises(CaloriesValidationError):
            validate_calories(self.config.validation.max_calories_per_100g + 1000)
    
    def test_validate_meals_per_day_normal(self):
        self.assertEqual(validate_meals_per_day(2), 2)
        self.assertEqual(validate_meals_per_day(3), 3)
    
    def test_validate_meals_per_day_boundary(self):
        s = self.config.schedule
        self.assertEqual(validate_meals_per_day(s.min_meals_per_day), s.min_meals_per_day)
        self.assertEqual(validate_meals_per_day(s.max_meals_per_day), s.max_meals_per_day)
    
    def test_validate_meals_per_day_zero_raises_error(self):
        with self.assertRaises(MealsPerDayValidationError):
            validate_meals_per_day(0)
    
    def test_validate_meals_per_day_excessive_raises_error(self):
        with self.assertRaises(MealsPerDayValidationError):
            validate_meals_per_day(self.config.schedule.max_meals_per_day + 1)
    
    def test_validate_gap_minutes_normal(self):
        result = validate_gap_minutes(5)
        self.assertEqual(result, 5)
    
    def test_validate_gap_minutes_zero(self):
        result = validate_gap_minutes(0)
        self.assertEqual(result, 0)
    
    def test_validate_gap_minutes_negative_raises_error(self):
        with self.assertRaises(GapValidationError):
            validate_gap_minutes(-1)
    
    def test_validate_pet_name_empty_raises_error(self):
        with self.assertRaises(PetValidationError):
            self.pet_validator.validate_pet_name("")
    
    def test_validate_pet_name_whitespace_raises_error(self):
        with self.assertRaises(PetValidationError):
            self.pet_validator.validate_pet_name("   ")
    
    def test_validate_pet_name_none_raises_error(self):
        with self.assertRaises(PetValidationError):
            self.pet_validator.validate_pet_name(None)


class TestPetCreation(unittest.TestCase):
    
    def setUp(self):
        self.config = get_config()
        self.pet_factory = get_pet_factory()
        self.food_factory = get_food_factory()
    
    def test_create_valid_dog(self):
        dog = self.pet_factory.create_adult_neutered_dog("大黄", 25.0)
        self.assertEqual(dog.name, "大黄")
        self.assertEqual(dog.pet_type, PetType.DOG)
        self.assertEqual(dog.weight_kg, 25.0)
    
    def test_create_valid_cat(self):
        cat = self.pet_factory.create_adult_neutered_cat("小橘", 4.5)
        self.assertEqual(cat.name, "小橘")
        self.assertEqual(cat.pet_type, PetType.CAT)
    
    def test_create_puppy(self):
        puppy = self.pet_factory.create_puppy("小奶狗", 5.0)
        self.assertEqual(puppy.get_life_stage(), LifeStage.PUPPY_KITTEN)
    
    def test_create_senior_dog(self):
        senior = self.pet_factory.create_senior_dog("老黄", 20.0)
        self.assertEqual(senior.get_life_stage(), LifeStage.SENIOR)
    
    def test_invalid_weight_raises_error_at_creation(self):
        with self.assertRaises(WeightValidationError):
            Pet(
                name="无效狗",
                pet_type=PetType.DOG,
                weight_kg=-5.0,
                age_years=3.0,
                is_neutered=True,
                activity_level=ActivityLevel.MODERATE
            )
    
    def test_invalid_age_raises_error_at_creation(self):
        with self.assertRaises(AgeValidationError):
            Pet(
                name="无效狗",
                pet_type=PetType.DOG,
                weight_kg=25.0,
                age_years=-1.0,
                is_neutered=True,
                activity_level=ActivityLevel.MODERATE
            )
    
    def test_invalid_name_raises_error_at_creation(self):
        with self.assertRaises(PetValidationError):
            Pet(
                name="",
                pet_type=PetType.DOG,
                weight_kg=25.0,
                age_years=3.0,
                is_neutered=True,
                activity_level=ActivityLevel.MODERATE
            )
    
    def test_invalid_eating_speed_raises_error(self):
        with self.assertRaises(EatingSpeedValidationError):
            Pet(
                name="测试狗",
                pet_type=PetType.DOG,
                weight_kg=25.0,
                age_years=3.0,
                is_neutered=True,
                activity_level=ActivityLevel.MODERATE,
                eating_speed_minutes=0
            )


class TestFoodCreation(unittest.TestCase):
    
    def setUp(self):
        self.food_factory = get_food_factory()
    
    def test_create_valid_dog_food(self):
        food = self.food_factory.create_dog_food("测试粮", 350.0, "测试品牌", "干粮")
        self.assertEqual(food.name, "测试粮")
        self.assertEqual(food.calories_per_100g, 350.0)
    
    def test_zero_calories_raises_error(self):
        with self.assertRaises(CaloriesValidationError):
            Food(
                name="零卡粮",
                pet_type=PetType.DOG,
                calories_per_100g=0.0
            )
    
    def test_negative_calories_raises_error(self):
        with self.assertRaises(CaloriesValidationError):
            Food(
                name="负卡粮",
                pet_type=PetType.CAT,
                calories_per_100g=-100.0
            )
    
    def test_empty_name_raises_error(self):
        with self.assertRaises(FoodValidationError):
            Food(
                name="",
                pet_type=PetType.DOG,
                calories_per_100g=350.0
            )


class TestCalorieCalculations(unittest.TestCase):
    
    def setUp(self):
        self.pet_factory = get_pet_factory()
        self.food_factory = get_food_factory()
        self.dog_food = self.food_factory.create_standard_dog_dry_food()
    
    def test_rer_calculation_positive(self):
        dog = self.pet_factory.create_adult_neutered_dog("测试狗", 25.0)
        rer = dog.calculate_rer()
        self.assertGreater(rer, 0)
    
    def test_daily_calories_positive(self):
        dog = self.pet_factory.create_adult_neutered_dog("测试狗", 25.0)
        calories = dog.calculate_daily_calories()
        self.assertGreater(calories, 0)
    
    def test_feeding_amount_with_food(self):
        dog = self.pet_factory.create_adult_neutered_dog("测试狗", 25.0)
        dog.preferred_food = self.dog_food
        grams = dog.calculate_feeding_amount()
        self.assertGreater(grams, 0)
    
    def test_feeding_amount_no_food_raises_error(self):
        dog = self.pet_factory.create_adult_neutered_dog("测试狗", 25.0)
        dog.preferred_food = None
        with self.assertRaises(NoFoodSelectedError):
            dog.calculate_feeding_amount()
    
    def test_feeding_amount_with_zero_calorie_food(self):
        zero_cal_food = Food(
            name="低卡粮",
            pet_type=PetType.DOG,
            calories_per_100g=50.0
        )
        
        dog = self.pet_factory.create_adult_neutered_dog("测试狗", 25.0)
        dog.preferred_food = zero_cal_food
        
        grams = dog.calculate_feeding_amount()
        self.assertGreater(grams, 0)
    
    def test_puppy_age_factor_higher(self):
        puppy = self.pet_factory.create_puppy("幼犬", 5.0)
        adult = self.pet_factory.create_adult_neutered_dog("成犬", 5.0)
        
        puppy_factor = puppy.get_age_factor()
        adult_factor = adult.get_age_factor()
        
        self.assertGreater(puppy_factor, adult_factor)
    
    def test_senior_age_factor_lower(self):
        senior = self.pet_factory.create_senior_dog("老狗", 20.0)
        adult = self.pet_factory.create_adult_neutered_dog("成犬", 20.0)
        
        senior_factor = senior.get_age_factor()
        adult_factor = adult.get_age_factor()
        
        self.assertLess(senior_factor, adult_factor)
    
    def test_neutered_age_factor_lower(self):
        neutered = Pet(
            name="绝育狗",
            pet_type=PetType.DOG,
            weight_kg=25.0,
            age_years=3.0,
            is_neutered=True,
            activity_level=ActivityLevel.MODERATE
        )
        intact = Pet(
            name="未绝育狗",
            pet_type=PetType.DOG,
            weight_kg=25.0,
            age_years=3.0,
            is_neutered=False,
            activity_level=ActivityLevel.MODERATE
        )
        
        self.assertLess(neutered.get_age_factor(), intact.get_age_factor())


class TestScheduleGenerator(BasePetFeederTestCase):
    
    def setUp(self):
        super().setUp()
        self.demo_factory = get_demo_factory()
        self.pet_factory = get_pet_factory()
        self.food_factory = get_food_factory()
    
    def test_generate_schedule_with_valid_pets(self):
        manager = PetFeederManager(time_provider=self.time_provider)
        demo_manager = self.demo_factory.create_demo_scenario()
        for pet in demo_manager.pets:
            manager.add_pet(pet)
        
        schedule = manager.schedule_generator.generate_schedule(
            pets=manager.pets,
            start_time=TEST_START_TIME,
            meals_per_day=2
        )
        self.assertGreater(len(schedule.slots), 0)
    
    def test_empty_pets_raises_error(self):
        generator = self.create_generator_with_fixed_time(gap_minutes=5)
        with self.assertRaises(EmptyPetsListError):
            generator.generate_schedule(pets=[], meals_per_day=2)
    
    def test_pets_without_food_raises_error(self):
        generator = self.create_generator_with_fixed_time(gap_minutes=5)
        pet_without_food = self.pet_factory.create_adult_neutered_dog("无粮狗", 25.0)
        
        with self.assertRaises(NoFoodSelectedError):
            generator.generate_schedule(pets=[pet_without_food], meals_per_day=2)
    
    def test_invalid_meals_per_day_raises_error(self):
        manager = self.demo_factory.create_demo_scenario()
        test_generator = self.create_generator_with_fixed_time()
        
        with self.assertRaises(MealsPerDayValidationError):
            test_generator.generate_schedule(
                pets=manager.pets,
                meals_per_day=0
            )
    
    def test_slow_eater_first(self):
        dog_food = self.food_factory.create_standard_dog_dry_food()
        
        fast_eater = Pet(
            name="快食狗",
            pet_type=PetType.DOG,
            weight_kg=20.0,
            age_years=3.0,
            is_neutered=True,
            activity_level=ActivityLevel.MODERATE,
            eating_speed_minutes=5,
            preferred_food=dog_food
        )
        
        slow_eater = Pet(
            name="慢食狗",
            pet_type=PetType.DOG,
            weight_kg=25.0,
            age_years=4.0,
            is_neutered=True,
            activity_level=ActivityLevel.MODERATE,
            eating_speed_minutes=15,
            preferred_food=dog_food
        )
        
        generator = self.create_generator_with_fixed_time(gap_minutes=5)
        schedule = generator.generate_schedule(
            pets=[fast_eater, slow_eater],
            meals_per_day=1
        )
        
        self.assertEqual(schedule.slots[0].pet_name, "慢食狗")
        self.assertEqual(schedule.slots[1].pet_name, "快食狗")
    
    def test_gap_between_meals(self):
        dog_food = self.food_factory.create_standard_dog_dry_food()
        test_date = self.get_test_date()
        
        pet1 = Pet(
            name="宠物1",
            pet_type=PetType.DOG,
            weight_kg=20.0,
            age_years=3.0,
            is_neutered=True,
            activity_level=ActivityLevel.MODERATE,
            eating_speed_minutes=10,
            preferred_food=dog_food
        )
        
        pet2 = Pet(
            name="宠物2",
            pet_type=PetType.CAT,
            weight_kg=4.0,
            age_years=2.0,
            is_neutered=True,
            activity_level=ActivityLevel.LIGHT,
            eating_speed_minutes=5,
            preferred_food=self.food_factory.create_standard_cat_dry_food()
        )
        
        generator = self.create_generator_with_fixed_time(gap_minutes=5)
        schedule = generator.generate_schedule(
            pets=[pet1, pet2],
            meals_per_day=1
        )
        
        first_end = datetime.combine(test_date, schedule.slots[0].end_time)
        second_start = datetime.combine(test_date, schedule.slots[1].start_time)
        actual_gap = second_start - first_end
        
        self.assertEqual(actual_gap, timedelta(minutes=5))


class TestPetFeederManager(unittest.TestCase):
    
    def setUp(self):
        self.manager = PetFeederManager()
        self.pet_factory = get_pet_factory()
    
    def test_add_duplicate_pet_raises_error(self):
        pet = self.pet_factory.create_adult_neutered_dog("大黄", 25.0)
        self.manager.add_pet(pet)
        
        duplicate = self.pet_factory.create_adult_neutered_dog("大黄", 20.0)
        with self.assertRaises(InvalidOperationError):
            self.manager.add_pet(duplicate)
    
    def test_get_pet_by_index_valid(self):
        pet = self.pet_factory.create_adult_neutered_dog("大黄", 25.0)
        self.manager.add_pet(pet)
        
        result = self.manager.get_pet_by_index(0)
        self.assertEqual(result.name, "大黄")
    
    def test_get_pet_by_index_invalid_raises_error(self):
        with self.assertRaises(EmptyPetsListError):
            self.manager.get_pet_by_index(0)
        
        pet = self.pet_factory.create_adult_neutered_dog("大黄", 25.0)
        self.manager.add_pet(pet)
        
        with self.assertRaises(PetNotFoundError):
            self.manager.get_pet_by_index(1)
    
    def test_find_pet_not_found_returns_none(self):
        result = self.manager.find_pet("不存在的宠物")
        self.assertIsNone(result)
    
    def test_remove_pet_returns_false_for_not_found(self):
        result = self.manager.remove_pet("不存在的宠物")
        self.assertFalse(result)


class TestFoodDatabase(unittest.TestCase):
    
    def setUp(self):
        self.manager = PetFeederManager()
        self.food_factory = get_food_factory()
    
    def test_initial_foods_loaded(self):
        dog_foods = self.manager.food_db.get_foods_by_type(PetType.DOG)
        cat_foods = self.manager.food_db.get_foods_by_type(PetType.CAT)
        
        self.assertEqual(len(dog_foods), 6)
        self.assertEqual(len(cat_foods), 6)
    
    def test_get_food_by_index_valid(self):
        food = self.manager.food_db.get_food_by_index(PetType.DOG, 0)
        self.assertIsNotNone(food)
        self.assertEqual(food.pet_type, PetType.DOG)
    
    def test_get_food_by_index_invalid_raises_error(self):
        with self.assertRaises(FoodNotFoundError):
            self.manager.food_db.get_food_by_index(PetType.DOG, -1)
        
        with self.assertRaises(FoodNotFoundError):
            self.manager.food_db.get_food_by_index(PetType.DOG, 100)


class TestDataFactory(unittest.TestCase):
    
    def setUp(self):
        self.demo_factory = get_demo_factory()
    
    def test_create_demo_scenario(self):
        manager = self.demo_factory.create_demo_scenario()
        self.assertEqual(len(manager.pets), 3)
        
        for pet in manager.pets:
            self.assertIsInstance(pet, Pet)
    
    def test_create_test_pets(self):
        pets = self.demo_factory.create_test_pets()
        self.assertEqual(len(pets), 3)
    
    def test_edge_case_pet_data(self):
        edge_cases = self.demo_factory.create_edge_case_pet_data()
        self.assertIn('min_weight', edge_cases)
        self.assertIn('max_weight', edge_cases)
        self.assertIn('min_age', edge_cases)
        self.assertIn('max_age', edge_cases)
    
    def test_invalid_pet_data(self):
        invalid_data = self.demo_factory.create_invalid_pet_data()
        self.assertGreater(len(invalid_data), 0)
        
        for key, data in invalid_data.items():
            with self.assertRaises(ValidationError):
                Pet(
                    name=data['name'],
                    pet_type=PetType.DOG if data['pet_type'] in ['dog', '狗'] else PetType.CAT,
                    weight_kg=data['weight_kg'],
                    age_years=data['age_years'],
                    is_neutered=data['is_neutered'],
                    activity_level=ActivityLevel.MODERATE,
                    eating_speed_minutes=data['eating_speed_minutes']
                )


class TestExceptionHierarchy(unittest.TestCase):
    
    def test_validation_error_is_pet_feeder_base_error(self):
        from exceptions import PetFeederBaseError
        error = ValidationError("测试错误")
        self.assertIsInstance(error, PetFeederBaseError)
    
    def test_weight_validation_error_is_pet_validation_error(self):
        error = WeightValidationError(5.0, 0.01, 200.0)
        self.assertIsInstance(error, PetValidationError)
        self.assertIsInstance(error, ValidationError)
    
    def test_error_code_set(self):
        error = WeightValidationError(5.0, 0.01, 200.0)
        self.assertEqual(error.error_code, "VALIDATION_ERROR")
    
    def test_error_details_include_field(self):
        error = WeightValidationError(
            weight=5.0,
            min_weight=0.01,
            max_weight=200.0,
            pet_name="测试狗"
        )
        self.assertIn('pet_name', error.details)
        self.assertEqual(error.details['pet_name'], "测试狗")
    
    def test_error_message_format(self):
        error = WeightValidationError(5.0, 0.01, 200.0)
        self.assertIn("5.0", str(error))
        self.assertIn("0.01", str(error))
        self.assertIn("200.0", str(error))


class TestBoundaryValues(unittest.TestCase):
    
    def setUp(self):
        self.config = get_config()
        self.validator = get_pet_validator()
    
    def test_weight_at_min_boundary(self):
        result = self.validator.validate_weight(self.config.validation.min_weight_kg)
        self.assertEqual(result, self.config.validation.min_weight_kg)
    
    def test_weight_at_max_boundary(self):
        result = self.validator.validate_weight(self.config.validation.max_weight_kg)
        self.assertEqual(result, self.config.validation.max_weight_kg)
    
    def test_age_at_min_boundary(self):
        result = self.validator.validate_age(self.config.validation.min_age_years)
        self.assertEqual(result, self.config.validation.min_age_years)
    
    def test_age_at_max_boundary(self):
        result = self.validator.validate_age(self.config.validation.max_age_years)
        self.assertEqual(result, self.config.validation.max_age_years)
    
    def test_eating_speed_at_min_boundary(self):
        result = self.validator.validate_eating_speed(self.config.validation.min_eating_speed_minutes)
        self.assertEqual(result, self.config.validation.min_eating_speed_minutes)
    
    def test_eating_speed_at_max_boundary(self):
        result = self.validator.validate_eating_speed(self.config.validation.max_eating_speed_minutes)
        self.assertEqual(result, self.config.validation.max_eating_speed_minutes)
    
    def test_calories_at_min_boundary(self):
        result = validate_calories(self.config.validation.min_calories_per_100g)
        self.assertEqual(result, self.config.validation.min_calories_per_100g)
    
    def test_calories_at_max_boundary(self):
        result = validate_calories(self.config.validation.max_calories_per_100g)
        self.assertEqual(result, self.config.validation.max_calories_per_100g)
    
    def test_pet_creation_at_boundaries(self):
        dog = Pet(
            name="边界狗",
            pet_type=PetType.DOG,
            weight_kg=self.config.validation.min_weight_kg,
            age_years=self.config.validation.max_age_years,
            is_neutered=True,
            activity_level=ActivityLevel.MODERATE,
            eating_speed_minutes=self.config.validation.min_eating_speed_minutes
        )
        
        self.assertEqual(dog.weight_kg, self.config.validation.min_weight_kg)
        self.assertEqual(dog.age_years, self.config.validation.max_age_years)
        self.assertEqual(dog.eating_speed_minutes, self.config.validation.min_eating_speed_minutes)


class TestErrorRecovery(BasePetFeederTestCase):
    
    def setUp(self):
        super().setUp()
        self.demo_factory = get_demo_factory()
        self.food_factory = get_food_factory()
    
    def test_partial_pet_list_in_schedule(self):
        dog_food = self.food_factory.create_standard_dog_dry_food()
        
        pet_with_food = Pet(
            name="有粮狗",
            pet_type=PetType.DOG,
            weight_kg=25.0,
            age_years=3.0,
            is_neutered=True,
            activity_level=ActivityLevel.MODERATE,
            eating_speed_minutes=10,
            preferred_food=dog_food
        )
        
        pet_without_food = Pet(
            name="无粮猫",
            pet_type=PetType.CAT,
            weight_kg=4.0,
            age_years=2.0,
            is_neutered=True,
            activity_level=ActivityLevel.LIGHT,
            eating_speed_minutes=5
        )
        
        generator = self.create_generator_with_fixed_time(gap_minutes=5)
        
        schedule = generator.generate_schedule(
            pets=[pet_with_food, pet_without_food],
            meals_per_day=1
        )
        
        self.assertEqual(len(schedule.slots), 1)
        self.assertEqual(schedule.slots[0].pet_name, "有粮狗")
    
    def test_all_pets_without_food_raises_error(self):
        pet1 = Pet(
            name="无粮狗",
            pet_type=PetType.DOG,
            weight_kg=25.0,
            age_years=3.0,
            is_neutered=True,
            activity_level=ActivityLevel.MODERATE,
            eating_speed_minutes=10
        )
        
        pet2 = Pet(
            name="无粮猫",
            pet_type=PetType.CAT,
            weight_kg=4.0,
            age_years=2.0,
            is_neutered=True,
            activity_level=ActivityLevel.LIGHT,
            eating_speed_minutes=5
        )
        
        generator = self.create_generator_with_fixed_time(gap_minutes=5)
        
        with self.assertRaises(NoFoodSelectedError):
            generator.generate_schedule(
                pets=[pet1, pet2],
                meals_per_day=1
            )
    
    def test_schedule_generator_with_invalid_gap(self):
        with self.assertRaises(GapValidationError):
            ScheduleGenerator(gap_minutes=-1)


class TestOriginalTests(unittest.TestCase):
    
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
        with self.assertRaises(NoFoodSelectedError):
            self.cat.calculate_feeding_amount()
    
    def test_pet_str(self):
        str_repr = str(self.dog)
        self.assertIn("测试狗", str_repr)
        self.assertIn("狗", str_repr)
        self.assertIn("已绝育", str_repr)
    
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
    
    def test_add_and_sort_slots(self):
        schedule = DailySchedule(date=TEST_DATE)
        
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
