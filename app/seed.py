"""Initial data: seed users (always) and realistic Ukrainian demo data (first start).

Run manually:  python -m app.seed  [--reset]
"""
from __future__ import annotations

import random
import sys
from datetime import date, datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import (
    Driver,
    Expense,
    InsurancePolicy,
    MaintenanceRecord,
    Trip,
    User,
    Vehicle,
)
from app.models.enums import (
    DriverStatus,
    ExpenseCategory,
    FuelType,
    MaintenanceStatus,
    MaintenanceType,
    PolicyType,
    TechnicalCondition,
    TripStatus,
    UserRole,
    VehicleStatus,
)

SEED_USERS = [
    ("admin", "admin123", "Адміністратор автопарку", UserRole.ADMIN),
    ("dispatcher", "dispatcher123", "Оксана Литвиненко (диспетчер)", UserRole.DISPATCHER),
]

# (from, to, one-way km)
ROUTES = [
    ("Київ", "Житомир", 140),
    ("Київ", "Біла Церква", 85),
    ("Київ", "Чернігів", 150),
    ("Київ", "Черкаси", 190),
    ("Київ", "Вінниця", 270),
    ("Київ", "Полтава", 340),
    ("Київ", "Бориспіль", 40),
    ("Київ", "Бровари", 25),
    ("Київ", "Фастів", 70),
    ("Київ", "Умань", 210),
    ("Київ", "Львів", 540),
    ("Київ", "Одеса", 475),
    ("Київ", "Харків", 480),
    ("Київ", "Дніпро", 480),
    ("Житомир", "Рівне", 190),
    ("Вінниця", "Хмельницький", 120),
]
ROUTE_WEIGHTS = [10, 12, 8, 7, 6, 5, 12, 12, 9, 5, 2, 2, 2, 2, 2, 2]
PURPOSES = [
    "Доставка товару клієнту",
    "Перевезення обладнання",
    "Службове відрядження",
    "Постачання будівельних матеріалів",
    "Виїзд сервісної бригади",
    "Доставка документів",
    "Забір вантажу зі складу",
]
FUEL_PRICE = {
    FuelType.DIESEL: 54.9,
    FuelType.PETROL: 57.5,
    FuelType.GAS: 31.2,
    FuelType.HYBRID: 57.5,
    FuelType.ELECTRIC: 7.9,  # UAH per kWh
}
GAS_STATIONS = ["ОККО", "WOG", "SOCAR", "UPG", "Shell"]


def seed_users(session: Session) -> None:
    for username, password, full_name, role in SEED_USERS:
        if session.scalars(select(User).where(User.username == username)).first() is None:
            session.add(
                User(username=username, full_name=full_name, role=role, password_hash=hash_password(password))
            )
    session.commit()


def seed_database(session: Session, demo: bool = True) -> None:
    seed_users(session)
    if demo and session.scalars(select(Vehicle).limit(1)).first() is None:
        seed_demo_data(session)


def _vehicles() -> list[Vehicle]:
    data = [
        ("Renault", "Master", 2019, "VF1MA000962145871", "AA1234BB", FuelType.DIESEL, TechnicalCondition.GOOD, 9.8, 120_400),
        ("Volkswagen", "Crafter", 2021, "WV1ZZZSYZM9034512", "KA5678CE", FuelType.DIESEL, TechnicalCondition.EXCELLENT, 9.2, 64_100),
        ("Toyota", "Camry", 2020, "JTNB11HK503215478", "AI2345KM", FuelType.HYBRID, TechnicalCondition.GOOD, 5.6, 88_300),
        ("Skoda", "Octavia", 2018, "TMBJG7NE4J0123987", "BC7788AT", FuelType.GAS, TechnicalCondition.FAIR, 8.4, 171_900),
        ("Mercedes-Benz", "Sprinter", 2017, "WDB9066331S876543", "AX4512HI", FuelType.DIESEL, TechnicalCondition.FAIR, 10.5, 236_700),
        ("Ford", "Transit", 2022, "WF0XXXTTGXNA45612", "KA9090AB", FuelType.DIESEL, TechnicalCondition.EXCELLENT, 8.9, 38_200),
        ("Nissan", "Leaf", 2021, "SJNFAAZE1U0098765", "AA0077EI", FuelType.ELECTRIC, TechnicalCondition.GOOD, 17.0, 52_600),
        ("Daewoo", "Lanos", 2008, "Y6DTF69YD8W123456", "AA3344XO", FuelType.PETROL, TechnicalCondition.POOR, 8.0, 312_500),
    ]
    vehicles = []
    for make, model, year, vin, plate, fuel, cond, cons, mileage in data:
        vehicles.append(
            Vehicle(
                make=make,
                model=model,
                year=year,
                vin=vin,
                license_plate=plate,
                fuel_type=fuel,
                technical_condition=cond,
                status=VehicleStatus.AVAILABLE,
                mileage=mileage,
                fuel_consumption=cons,
                purchase_date=date(year, 3 + (year % 7), 10),
            )
        )
    vehicles[7].status = VehicleStatus.DECOMMISSIONED
    vehicles[7].notes = "Списано у зв'язку з критичним зносом кузова"
    vehicles[6].notes = "Електромобіль, споживання вказано в кВт·год/100 км"
    return vehicles


def _drivers(today: date) -> list[Driver]:
    d = timedelta
    return [
        Driver(full_name="Петренко Олександр Іванович", phone="+380671234567", license_number="ВХА123456",
               license_categories="B,C,CE", license_expiry=today + d(days=900), experience_years=18,
               medical_check_date=today - d(days=200), medical_check_expiry=today + d(days=530)),
        Driver(full_name="Коваленко Сергій Миколайович", phone="+380502345678", license_number="КАВ234567",
               license_categories="B,C", license_expiry=today + d(days=12), experience_years=11,
               medical_check_date=today - d(days=300), medical_check_expiry=today + d(days=430)),
        Driver(full_name="Шевченко Андрій Петрович", phone="+380933456789", license_number="ААЕ345678",
               license_categories="B,C,D", license_expiry=today + d(days=1500), experience_years=9,
               medical_check_date=today - d(days=725), medical_check_expiry=today + d(days=5)),
        Driver(full_name="Бондаренко Ірина Василівна", phone="+380674567890", license_number="ВІК456789",
               license_categories="B", license_expiry=today + d(days=2100), experience_years=6,
               medical_check_date=today - d(days=90), medical_check_expiry=today + d(days=640)),
        Driver(full_name="Мельник Віктор Олегович", phone="+380965678901", license_number="СВМ567890",
               license_categories="B,C,CE,D", license_expiry=today + d(days=700), experience_years=22,
               medical_check_date=today - d(days=150), medical_check_expiry=today + d(days=580)),
        Driver(full_name="Ткачук Дмитро Романович", phone="+380636789012", license_number="ВНТ678901",
               license_categories="B,C", license_expiry=today + d(days=1200), experience_years=4,
               medical_check_date=today - d(days=400), medical_check_expiry=today + d(days=330),
               status=DriverStatus.ON_LEAVE),
    ]


def seed_demo_data(session: Session, today: date | None = None) -> None:
    rng = random.Random(2024)
    today = today or date.today()
    now = datetime.now().replace(second=0, microsecond=0)

    vehicles = _vehicles()
    drivers = _drivers(today)
    session.add_all(vehicles + drivers)
    session.flush()

    sprinter = vehicles[4]
    sprinter_out_since = now - timedelta(days=4)
    operational = vehicles[:7]
    active_drivers = drivers[:5]
    on_leave_since = now - timedelta(days=20)

    busy_vehicle: dict[int, datetime] = {v.id: datetime.min for v in vehicles}
    busy_driver: dict[int, datetime] = {d.id: datetime.min for d in drivers}
    odometer: dict[int, int] = {v.id: v.mileage for v in vehicles}
    odo_history: dict[int, list[tuple[date, int]]] = {v.id: [(today - timedelta(days=61), v.mileage)] for v in vehicles}
    fuel_km: dict[int, int] = {v.id: 0 for v in vehicles}
    trips: list[Trip] = []
    expenses: list[Expense] = []

    def add_fuel(v: Vehicle, day: date, km: int) -> None:
        liters = round(km * v.fuel_consumption / 100 * rng.uniform(0.95, 1.08), 1)
        price = FUEL_PRICE[v.fuel_type]
        is_ev = v.fuel_type == FuelType.ELECTRIC
        expenses.append(
            Expense(
                vehicle_id=v.id,
                category=ExpenseCategory.FUEL,
                amount=round(liters * price, 2),
                date=day,
                description=(
                    f"Зарядка {liters} кВт·год" if is_ev else f"Заправка {rng.choice(GAS_STATIONS)}"
                ),
                liters=None if is_ev else liters,
                odometer=odometer[v.id],
            )
        )

    # --- completed trips over the last 60 days ------------------------------
    for days_ago in range(60, 0, -1):
        day = today - timedelta(days=days_ago)
        if day.weekday() == 6 and rng.random() < 0.7:
            continue  # mostly no trips on Sundays
        for _ in range(rng.randint(1, 4)):
            departure = datetime.combine(day, time(rng.randint(6, 11), rng.choice([0, 15, 30, 45])))
            frm, to, km_one_way = rng.choices(ROUTES, weights=ROUTE_WEIGHTS)[0]
            pool_v = [
                v for v in operational
                if busy_vehicle[v.id] < departure and not (v is sprinter and departure >= sprinter_out_since)
            ]
            pool_d = [
                d for d in drivers
                if busy_driver[d.id] < departure
                and (d.status == DriverStatus.ACTIVE or departure < on_leave_since)
            ]
            if not pool_v or not pool_d:
                continue
            v = rng.choice(pool_v)
            drv = rng.choice(pool_d)
            distance = int(km_one_way * 2 * rng.uniform(1.0, 1.12))
            hours = distance / rng.uniform(55, 70) + rng.uniform(1.0, 3.5)
            return_at = departure + timedelta(hours=round(hours, 2))
            return_at = return_at.replace(second=0, microsecond=0)
            if return_at >= now:
                continue
            start = odometer[v.id]
            odometer[v.id] += distance
            trips.append(
                Trip(
                    vehicle_id=v.id, driver_id=drv.id, departure_at=departure, return_at=return_at,
                    route_from=frm, route_to=to, purpose=rng.choice(PURPOSES),
                    start_mileage=start, end_mileage=odometer[v.id], status=TripStatus.COMPLETED,
                )
            )
            odo_history[v.id].append((return_at.date(), odometer[v.id]))
            busy_vehicle[v.id] = return_at + timedelta(hours=1)
            busy_driver[drv.id] = return_at + timedelta(hours=8)
            fuel_km[v.id] += distance
            if fuel_km[v.id] >= 450:
                add_fuel(v, return_at.date(), fuel_km[v.id])
                fuel_km[v.id] = 0

    # a couple of cancelled trips
    for days_ago, vi, di, (frm, to, _) in [(37, 0, 3, ROUTES[4]), (12, 2, 4, ROUTES[5])]:
        trips.append(
            Trip(
                vehicle_id=vehicles[vi].id, driver_id=drivers[di].id,
                departure_at=datetime.combine(today - timedelta(days=days_ago), time(9, 0)),
                route_from=frm, route_to=to, purpose="Скасовано замовником", status=TripStatus.CANCELLED,
            )
        )

    # --- current and planned trips ------------------------------------------
    crafter, ford, camry = vehicles[1], vehicles[5], vehicles[2]
    in_progress_start = max(now - timedelta(hours=3), busy_vehicle[crafter.id], busy_driver[drivers[0].id])
    if in_progress_start >= now:
        in_progress_start = now - timedelta(minutes=30)
    trips.append(
        Trip(
            vehicle_id=crafter.id, driver_id=drivers[0].id, departure_at=in_progress_start,
            route_from="Київ", route_to="Житомир", purpose="Доставка товару клієнту",
            start_mileage=odometer[crafter.id], status=TripStatus.IN_PROGRESS,
        )
    )
    crafter.status = VehicleStatus.IN_TRIP
    planned = [
        (ford, drivers[4], 1, ("Київ", "Полтава"), "Перевезення обладнання"),
        (camry, drivers[3], 2, ("Київ", "Вінниця"), "Службове відрядження"),
        (vehicles[0], drivers[1], 3, ("Київ", "Черкаси"), "Постачання будівельних матеріалів"),
    ]
    for v, drv, in_days, (frm, to), purpose in planned:
        trips.append(
            Trip(
                vehicle_id=v.id, driver_id=drv.id,
                departure_at=datetime.combine(today + timedelta(days=in_days), time(8, 30)),
                route_from=frm, route_to=to, purpose=purpose, status=TripStatus.PLANNED,
            )
        )
    session.add_all(trips)

    for v in vehicles:
        v.mileage = odometer[v.id]

    def mileage_on(v: Vehicle, day: date) -> int:
        value = odo_history[v.id][0][1]
        for d, m in odo_history[v.id]:
            if d <= day:
                value = m
        return value

    # --- maintenance --------------------------------------------------------
    providers = ["СТО «Автосервіс Позняки»", "Renault Центр Київ", "Тойота Центр Київ Автосаміт",
                 "Bosch Car Service", "Шиномонтаж «Колесо»", "СТО «Мотор-Сервіс»"]
    maintenance: list[MaintenanceRecord] = []

    def completed(v: Vehicle, mtype: MaintenanceType, days_ago: int, cost: float, desc: str,
                  provider: str, mileage: int | None = None) -> None:
        day = today - timedelta(days=days_ago)
        m = mileage if mileage is not None else mileage_on(v, day)
        maintenance.append(
            MaintenanceRecord(
                vehicle_id=v.id, type=mtype, description=desc, scheduled_date=day, completed_date=day,
                mileage_at_service=m, cost=cost, status=MaintenanceStatus.COMPLETED, service_provider=provider,
            )
        )
        expenses.append(
            Expense(vehicle_id=v.id, category=ExpenseCategory.MAINTENANCE, amount=cost, date=day,
                    description=f"ТО: {desc}", odometer=m)
        )

    completed(vehicles[0], MaintenanceType.OIL_CHANGE, 28, 3450.0, "Заміна оливи та фільтрів", providers[1])
    completed(vehicles[1], MaintenanceType.INSPECTION, 35, 1800.0, "Плановий технічний огляд", providers[0])
    completed(vehicles[2], MaintenanceType.OIL_CHANGE, 22, 4200.0, "Заміна оливи, фільтр салону", providers[2])
    completed(vehicles[2], MaintenanceType.TIRE_CHANGE, 50, 1200.0, "Сезонна заміна шин", providers[4])
    completed(vehicles[5], MaintenanceType.BRAKE_SERVICE, 18, 5600.0, "Заміна гальмівних колодок", providers[3])
    completed(vehicles[6], MaintenanceType.INSPECTION, 30, 1500.0, "Діагностика батареї та ходової", providers[3])
    completed(vehicles[4], MaintenanceType.OIL_CHANGE, 45, 3900.0, "Заміна оливи та паливного фільтра", providers[5])
    # Skoda: last service long ago -> mileage-based service alert
    completed(vehicles[3], MaintenanceType.OIL_CHANGE, 75, 2900.0, "Заміна оливи (ГБО — перевірка)",
              providers[5], mileage=vehicles[3].mileage - 10_450)

    maintenance += [
        MaintenanceRecord(vehicle_id=sprinter.id, type=MaintenanceType.REPAIR,
                          description="Ремонт паливної апаратури, заміна форсунок",
                          scheduled_date=today - timedelta(days=4), cost=0.0,
                          status=MaintenanceStatus.IN_PROGRESS, service_provider=providers[5]),
        MaintenanceRecord(vehicle_id=vehicles[0].id, type=MaintenanceType.OIL_CHANGE,
                          description="Планова заміна оливи", scheduled_date=today + timedelta(days=5),
                          status=MaintenanceStatus.SCHEDULED, service_provider=providers[1]),
        MaintenanceRecord(vehicle_id=vehicles[5].id, type=MaintenanceType.TIRE_CHANGE,
                          description="Сезонна заміна шин на зимові", scheduled_date=today - timedelta(days=2),
                          status=MaintenanceStatus.SCHEDULED, service_provider=providers[4]),
        MaintenanceRecord(vehicle_id=vehicles[2].id, type=MaintenanceType.INSPECTION,
                          description="Обов'язковий техогляд", scheduled_date=today + timedelta(days=24),
                          status=MaintenanceStatus.SCHEDULED, service_provider=providers[2]),
        MaintenanceRecord(vehicle_id=vehicles[6].id, type=MaintenanceType.OTHER,
                          description="Оновлення ПЗ та перевірка кондиціонера",
                          scheduled_date=today + timedelta(days=40), status=MaintenanceStatus.SCHEDULED,
                          service_provider=providers[3]),
        MaintenanceRecord(vehicle_id=vehicles[3].id, type=MaintenanceType.BRAKE_SERVICE,
                          description="Перевірка гальмівної системи", scheduled_date=today - timedelta(days=40),
                          status=MaintenanceStatus.CANCELLED, service_provider=providers[0]),
    ]
    sprinter.status = VehicleStatus.MAINTENANCE
    session.add_all(maintenance)

    # --- repairs and other expenses -----------------------------------------
    extra = [
        (vehicles[3], ExpenseCategory.REPAIR, 7800.0, 41, "Заміна зчеплення"),
        (vehicles[0], ExpenseCategory.REPAIR, 2350.0, 15, "Ремонт фари, заміна лампи"),
        (sprinter, ExpenseCategory.REPAIR, 12400.0, 6, "Діагностика та запчастини паливної системи"),
        (vehicles[1], ExpenseCategory.OTHER, 450.0, 9, "Мийка та хімчистка салону"),
        (vehicles[2], ExpenseCategory.OTHER, 300.0, 3, "Паркування в центрі міста"),
        (vehicles[5], ExpenseCategory.OTHER, 680.0, 26, "Штраф за паркування"),
        (vehicles[6], ExpenseCategory.OTHER, 250.0, 11, "Мийка"),
    ]
    for v, cat, amount, days_ago, desc in extra:
        expenses.append(Expense(vehicle_id=v.id, category=cat, amount=amount,
                                date=today - timedelta(days=days_ago), description=desc))

    # --- insurance ----------------------------------------------------------
    insurers = ["ARX", "ТАС", "Уніка", "PZU Україна", "ІНГО"]
    policies: list[InsurancePolicy] = []
    end_offsets = [160, 210, 10, 95, 240, 300, 25, -120]  # Camry expires in 10 days, Leaf in 25
    for i, (v, offset) in enumerate(zip(vehicles, end_offsets, strict=True)):
        end = today + timedelta(days=offset)
        start = end - timedelta(days=365)
        cost = round(rng.uniform(1800, 3600), 0)
        policies.append(InsurancePolicy(vehicle_id=v.id, provider=insurers[i % len(insurers)],
                                        policy_number=f"ЕР-{208_000_000 + i * 7919}", policy_type=PolicyType.OSAGO,
                                        start_date=start, end_date=end, cost=cost))
    policies.append(InsurancePolicy(vehicle_id=vehicles[5].id, provider="ARX", policy_number="KASKO-2025-01734",
                                    policy_type=PolicyType.KASKO, start_date=today - timedelta(days=50),
                                    end_date=today + timedelta(days=315), cost=38_500.0))
    policies.append(InsurancePolicy(vehicle_id=vehicles[1].id, provider="Уніка", policy_number="KASKO-2025-00981",
                                    policy_type=PolicyType.KASKO, start_date=today - timedelta(days=20),
                                    end_date=today + timedelta(days=345), cost=29_900.0))
    session.add_all(policies)
    for p in policies:
        expenses.append(Expense(vehicle_id=p.vehicle_id, category=ExpenseCategory.INSURANCE, amount=p.cost,
                                date=p.start_date,
                                description=f"Страховка {p.policy_type.value} №{p.policy_number} ({p.provider})"))

    session.add_all(expenses)
    session.commit()


def _main() -> None:  # pragma: no cover - CLI helper
    from app.core.database import Base, SessionLocal, engine, init_db

    if "--reset" in sys.argv:
        import app.models  # noqa: F401

        Base.metadata.drop_all(bind=engine)
    init_db()
    with SessionLocal() as session:
        seed_database(session, demo=True)
    print("Database seeded.")


if __name__ == "__main__":
    _main()
