from pet_feeder_manager import (
    PetFeederManager, Pet, Food, PetType, ActivityLevel, 
    LifeStage, ScheduleGenerator
)
from datetime import datetime, time
import sys


def get_input(prompt: str, input_type=str, default=None, validation_func=None):
    while True:
        try:
            user_input = input(prompt)
            if user_input.strip() == "" and default is not None:
                return default
            
            value = input_type(user_input)
            
            if validation_func and not validation_func(value):
                print("输入无效，请重新输入")
                continue
            
            return value
        except ValueError:
            print(f"请输入有效的{input_type.__name__}类型")


def display_menu():
    print("\n" + "=" * 50)
    print("       智能宠物饮食管家")
    print("=" * 50)
    print("1. 添加新宠物")
    print("2. 查看所有宠物")
    print("3. 查看宠物详细信息")
    print("4. 为宠物选择食物")
    print("5. 生成喂食时间表（多宠排班）")
    print("6. 查看食物数据库")
    print("7. 删除宠物")
    print("0. 退出程序")
    print("=" * 50)


def add_pet_flow(manager: PetFeederManager):
    print("\n--- 添加新宠物 ---")
    
    name = get_input("请输入宠物名称: ")
    
    print("\n请选择宠物类型:")
    print("1. 狗")
    print("2. 猫")
    pet_type_choice = get_input("请输入选项 (1-2): ", int, validation_func=lambda x: x in [1, 2])
    pet_type = PetType.DOG if pet_type_choice == 1 else PetType.CAT
    
    weight_kg = get_input("请输入宠物体重(公斤): ", float, validation_func=lambda x: x > 0)
    age_years = get_input("请输入宠物年龄(岁): ", float, validation_func=lambda x: x >= 0)
    
    is_neutered_choice = get_input("是否已绝育? (y/n): ", str, default='n').lower().startswith('y')
    
    print("\n请选择活动水平:")
    print("1. 久坐/很少运动 (系数 1.2)")
    print("2. 轻度活动 (系数 1.4)")
    print("3. 中度活动 (系数 1.6)")
    print("4. 活跃 (系数 1.8)")
    print("5. 非常活跃 (系数 2.0)")
    activity_choice = get_input("请输入选项 (1-5): ", int, validation_func=lambda x: 1 <= x <= 5)
    activity_map = {
        1: ActivityLevel.SEDENTARY,
        2: ActivityLevel.LIGHT,
        3: ActivityLevel.MODERATE,
        4: ActivityLevel.ACTIVE,
        5: ActivityLevel.VERY_ACTIVE
    }
    activity_level = activity_map[activity_choice]
    
    eating_speed = get_input("请输入宠物进食速度(分钟，默认5): ", int, default=5, 
                              validation_func=lambda x: x > 0)
    
    print("\n--- 为宠物选择食物 ---")
    foods = manager.food_db.get_foods_by_type(pet_type)
    manager.food_db.display_foods(pet_type)
    
    food_choice = get_input(f"请选择食物编号 (1-{len(foods)}, 或输入0跳过): ", 
                            int, default=0, validation_func=lambda x: 0 <= x <= len(foods))
    
    preferred_food = None
    if food_choice > 0:
        preferred_food = foods[food_choice - 1]
    
    pet = Pet(
        name=name,
        pet_type=pet_type,
        weight_kg=weight_kg,
        age_years=age_years,
        is_neutered=is_neutered_choice,
        activity_level=activity_level,
        eating_speed_minutes=eating_speed,
        preferred_food=preferred_food
    )
    
    manager.add_pet(pet)
    print(f"\n✓ 宠物 {name} 添加成功!")
    manager.display_pet_details(pet)


def view_pet_details_flow(manager: PetFeederManager):
    if not manager.pets:
        print("还没有添加宠物")
        return
    
    manager.display_pets()
    choice = get_input(f"\n请输入要查看的宠物编号 (1-{len(manager.pets)}): ", 
                      int, validation_func=lambda x: 1 <= x <= len(manager.pets))
    
    pet = manager.pets[choice - 1]
    manager.display_pet_details(pet)


def select_food_flow(manager: PetFeederManager):
    if not manager.pets:
        print("还没有添加宠物")
        return
    
    print("\n--- 为宠物选择食物 ---")
    manager.display_pets()
    choice = get_input(f"请输入宠物编号 (1-{len(manager.pets)}): ", 
                      int, validation_func=lambda x: 1 <= x <= len(manager.pets))
    
    pet = manager.pets[choice - 1]
    foods = manager.food_db.get_foods_by_type(pet.pet_type)
    manager.food_db.display_foods(pet.pet_type)
    
    food_choice = get_input(f"请选择食物编号 (1-{len(foods)}): ", 
                            int, validation_func=lambda x: 1 <= x <= len(foods))
    
    pet.preferred_food = foods[food_choice - 1]
    print(f"\n✓ 已为 {pet.name} 选择食物: {pet.preferred_food.name}")
    
    grams = pet.calculate_feeding_amount()
    print(f"每日喂食量: {grams:.1f} 克")


def generate_schedule_flow(manager: PetFeederManager):
    if not manager.pets:
        print("还没有添加宠物")
        return
    
    pets_with_food = [p for p in manager.pets if p.preferred_food]
    if not pets_with_food:
        print("所有宠物都还没有选择食物，请先为宠物选择食物")
        return
    
    print("\n--- 生成喂食时间表 ---")
    print(f"当前已选择食物的宠物: {len(pets_with_food)} 只")
    for p in pets_with_food:
        print(f"  - {p.name}: 进食速度 {p.eating_speed_minutes} 分钟")
    
    print("\n请设置喂食参数:")
    start_hour = get_input("首次喂食时间(小时, 24小时制，默认7): ", int, default=7,
                          validation_func=lambda x: 0 <= x <= 23)
    start_minute = get_input("首次喂食时间(分钟，默认0): ", int, default=0,
                            validation_func=lambda x: 0 <= x <= 59)
    
    print("\n每日喂食次数:")
    print("1. 2次/天 (早晚各一次)")
    print("2. 3次/天 (早中晚各一次)")
    meals_choice = get_input("请选择 (1-2，默认1): ", int, default=1, 
                             validation_func=lambda x: x in [1, 2])
    meals_per_day = 2 if meals_choice == 1 else 3
    
    gap_minutes = get_input("宠物间喂食间隔时间(分钟，默认5): ", int, default=5,
                           validation_func=lambda x: x >= 0)
    
    generator = ScheduleGenerator(gap_minutes=gap_minutes)
    schedule = generator.generate_schedule(
        pets=pets_with_food,
        start_time=time(start_hour, start_minute),
        meals_per_day=meals_per_day
    )
    
    print("\n✓ 喂食时间表生成成功!")
    schedule.display()
    
    if len(pets_with_food) > 1:
        print("\n--- 排班说明 ---")
        print("为防止抢食，程序根据进食速度自动排序:")
        print("进食较慢的宠物优先喂食，进食较快的宠物后喂食")
        print(f"宠物间保持 {gap_minutes} 分钟的安全间隔")


def view_food_database_flow(manager: PetFeederManager):
    print("\n--- 食物数据库 ---")
    print("1. 查看狗粮")
    print("2. 查看猫粮")
    choice = get_input("请选择 (1-2): ", int, validation_func=lambda x: x in [1, 2])
    
    pet_type = PetType.DOG if choice == 1 else PetType.CAT
    manager.food_db.display_foods(pet_type)


def delete_pet_flow(manager: PetFeederManager):
    if not manager.pets:
        print("还没有添加宠物")
        return
    
    manager.display_pets()
    choice = get_input(f"\n请输入要删除的宠物编号 (1-{len(manager.pets)}): ", 
                      int, validation_func=lambda x: 1 <= x <= len(manager.pets))
    
    pet = manager.pets[choice - 1]
    confirm = get_input(f"确认要删除 {pet.name} 吗? (y/n): ", str, default='n').lower().startswith('y')
    
    if confirm:
        if manager.remove_pet(pet.name):
            print(f"\n✓ 宠物 {pet.name} 已删除")
    else:
        print("已取消删除")


def run_demo(manager: PetFeederManager):
    print("\n" + "=" * 50)
    print("       运行演示模式")
    print("=" * 50)
    
    dog_foods = manager.food_db.get_foods_by_type(PetType.DOG)
    cat_foods = manager.food_db.get_foods_by_type(PetType.CAT)
    
    pet1 = Pet(
        name="大黄",
        pet_type=PetType.DOG,
        weight_kg=25.0,
        age_years=3.0,
        is_neutered=True,
        activity_level=ActivityLevel.MODERATE,
        eating_speed_minutes=10,
        preferred_food=dog_foods[0]
    )
    
    pet2 = Pet(
        name="小橘",
        pet_type=PetType.CAT,
        weight_kg=4.5,
        age_years=2.0,
        is_neutered=False,
        activity_level=ActivityLevel.LIGHT,
        eating_speed_minutes=5,
        preferred_food=cat_foods[0]
    )
    
    pet3 = Pet(
        name="黑豆",
        pet_type=PetType.DOG,
        weight_kg=15.0,
        age_years=5.0,
        is_neutered=True,
        activity_level=ActivityLevel.LIGHT,
        eating_speed_minutes=8,
        preferred_food=dog_foods[2]
    )
    
    manager.add_pet(pet1)
    manager.add_pet(pet2)
    manager.add_pet(pet3)
    
    print("已添加示例宠物:")
    manager.display_pets()
    
    for pet in manager.pets:
        manager.display_pet_details(pet)
    
    print("\n--- 生成错峰喂食时间表 ---")
    schedule = manager.schedule_generator.generate_schedule(
        pets=manager.pets,
        start_time=time(7, 30),
        meals_per_day=2
    )
    schedule.display()


def main():
    manager = PetFeederManager()
    
    print("=" * 50)
    print("   欢迎使用智能宠物饮食管家")
    print("=" * 50)
    print("功能特点:")
    print("1. 自动计算每日所需卡路里（RER公式）")
    print("2. 精准计算喂食克数")
    print("3. 多宠错峰排班，防止抢食")
    print("=" * 50)
    
    use_demo = get_input("\n是否使用演示模式快速体验? (y/n): ", str, default='n').lower().startswith('y')
    if use_demo:
        run_demo(manager)
    
    while True:
        display_menu()
        choice = get_input("请输入选项 (0-7): ", int, validation_func=lambda x: 0 <= x <= 7)
        
        if choice == 0:
            print("\n感谢使用智能宠物饮食管家，再见!")
            sys.exit(0)
        elif choice == 1:
            add_pet_flow(manager)
        elif choice == 2:
            manager.display_pets()
        elif choice == 3:
            view_pet_details_flow(manager)
        elif choice == 4:
            select_food_flow(manager)
        elif choice == 5:
            generate_schedule_flow(manager)
        elif choice == 6:
            view_food_database_flow(manager)
        elif choice == 7:
            delete_pet_flow(manager)


if __name__ == "__main__":
    main()
