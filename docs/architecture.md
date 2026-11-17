# Архітектура backend-частини

## 1. Архітектурний стиль

Застосовано **багатошарову (layered) архітектуру** з елементами Clean Architecture: залежності
спрямовані лише «всередину» — від веб-шару до домену. Бізнес-логіка не знає про FastAPI/HTTP,
а доступ до даних прихований за репозиторіями.

```
HTTP-клієнт (React SPA)
        │  REST/JSON, JWT
┌───────▼────────────────────────────────────────────────────────┐
│ app/api       — контролери (роутери), DI-залежності, перевірка ролей │
├────────────────────────────────────────────────────────────────┤
│ app/services  — сервіси (use cases), Facade, звіти, сповіщення,     │
│                 підписники подій, експорт, провайдер налаштувань    │
├────────────────────────────────────────────────────────────────┤
│ app/domain    — доменні правила: стани поїздки, ланцюжок валідації, │
│                 доменні події та EventBus                           │
├────────────────────────────────────────────────────────────────┤
│ app/repositories — BaseRepository[T], QueryBuilder, репозиторії     │
├────────────────────────────────────────────────────────────────┤
│ app/models    — ORM-сутності SQLAlchemy 2.x (Mapped[])              │
├────────────────────────────────────────────────────────────────┤
│ app/core      — конфігурація, БД, безпека (JWT/bcrypt), винятки     │
└────────────────────────────────────────────────────────────────┘
          SQLite (fleet.db)
```

`app/schemas` містить DTO (Pydantic v2) — контракт між API та клієнтом; сутності ORM назовні не віддаються
напряму, а серіалізуються через `response_model`.

### Потік запиту (на прикладі `POST /trips/{id}/complete`)

1. `app/api/v1/trips.py::complete_trip` — перевіряє роль (`require_staff`), валідує тіло (`TripComplete`).
2. `app/api/deps.py::get_trip_service` — DI збирає `TripService` з репозиторіями, ланцюжком валідаторів і `EventBus`.
3. `TripService.complete` — делегує перехід `TripStateMachine` (**State**), публікує `TripCompleted` (**Observer**).
4. Підписники: `VehicleMileageUpdater` оновлює пробіг, `MileageServiceMonitor` за допомогою
   `MileageServiceChecker` (**Strategy**) вирішує, чи потрібне ТО, і створює сповіщення.
5. Сервіс фіксує транзакцію (одна сесія = одна одиниця роботи); контролер повертає `TripOut`.

Бізнес-помилки — це винятки з `app/core/exceptions.py` (`ConflictError` → 409, `NotFoundError` → 404 …),
які в `app/main.py` перетворюються на відповідь `{"detail": "..."}`. Сервіси не залежать від `HTTPException`.

## 2. SOLID

| Принцип | Де і як застосовано |
|---|---|
| **S** — Single Responsibility | Кожен валідатор (`app/domain/trip_validation.py`) перевіряє одне правило; кожен checker (`app/services/notifications/checkers.py`) шукає один тип проблем; кожен підписник (`app/services/event_handlers.py`) виконує одну реакцію; роутери лише приймають HTTP, сервіси — бізнес-логіка, репозиторії — доступ до БД. |
| **O** — Open/Closed | Новий звіт = новий клас з `@ReportFactory.register` (`app/services/reports/`); новий формат експорту = новий `ReportExporter`; нове правило поїздки = новий `TripValidator` у ланцюжку; нова реакція на подію = новий підписник. Існуючий код не змінюється. |
| **L** — Liskov Substitution | Будь-який `NotificationChecker` (включно з `CompositeNotificationChecker`) підставляється туди, де очікується checker; будь-який `TripState` — у `TripStateMachine`; будь-який `BaseReport` — у `ReportService`. |
| **I** — Interface Segregation | Вузькі інтерфейси: `NotificationChecker.check()`, `ReportExporter.export()`, `TripValidator.check()`; репозиторії мають лише потрібні своїм сервісам методи фільтрації. |
| **D** — Dependency Inversion | Сервіси отримують залежності через конструктор (репозиторії, `EventBus`, `TripValidator`, `NotificationChecker`), а складання відбувається в `app/api/deps.py` через FastAPI `Depends`. Тести можуть підставити інші реалізації. |

## 3. GRASP

| Патерн | Приклад |
|---|---|
| **Controller** | Роутери `app/api/v1/*.py` — системні контролери, що приймають події від UI і делегують їх сервісам (`TripService`, `VehicleService` …), які є контролерами use case. |
| **Information Expert** | `Trip.distance_km`, `Trip.duration_hours`, `Trip.route` (`app/models/trip.py`); `Driver.license_valid_on()`, `Driver.medical_valid_on()` (`app/models/driver.py`); `Vehicle.display_name`, `Vehicle.is_operational` — відповідальність у того, хто має дані. |
| **Creator** | `TripService.create` створює `Trip`; `ExpenseRecorder` створює `Expense` з подій; `NotificationService.save_candidates` створює `Notification`; `ReportFactory`/`ExporterFactory` створюють звіти/експортери. |
| **Low Coupling** | Сервіси не знають один про одного — взаємодія через `EventBus`; API не знає конкретних класів звітів (лише `ReportFactory`); дашборд — через `DashboardFacade`. |
| **High Cohesion** | Модулі згруповано за відповідальністю: `domain/trip_states.py` — лише життєвий цикл, `services/notifications/` — лише сповіщення, `services/reports/` — лише звіти. |
| **Pure Fabrication** | `BaseRepository`, `QueryBuilder`, `EventBus`, `SettingsProvider`, `security.py`, експортери — штучні класи, яких немає у предметній області, але вони зменшують зв'язність. |
| **Indirection** | `EventBus` між сервісами-публікаторами та підписниками; репозиторії між сервісами та SQLAlchemy; `deps.py` між контролерами та конструкторами сервісів. |
| **Polymorphism** | Стани поїздки, checkers, звіти, експортери — поведінка обирається поліморфно, без `if/elif` за типом. |

## 4. Шаблони проєктування GoF

| # | Шаблон | Де | Навіщо |
|---|---|---|---|
| 1 | **State** | `app/domain/trip_states.py`: `TripState`, `PlannedState`, `InProgressState`, `CompletedState`, `CancelledState`, контекст `TripStateMachine` | Кожен статус поїздки сам визначає, які переходи (`start/complete/cancel`) дозволені і які побічні ефекти (пробіг, статус авто). Недопустимий перехід → `InvalidTransitionError` (409). |
| 2 | **Chain of Responsibility** | `app/domain/trip_validation.py`: `TripValidator` + `VehicleAvailableValidator` → `VehicleConditionValidator` → `DriverActiveValidator` → `DriverLicenseValidator` → `DriverMedicalValidator` → `NoActiveTripValidator`; `build_trip_validation_chain()` | Правила створення/старту поїздки — окремі ланки; перша, що не пройшла, зупиняє ланцюжок з україномовним повідомленням. |
| 3 | **Observer** | `app/domain/events.py`: `EventBus`, події `TripStarted`, `TripCompleted`, `TripCancelled`, `MaintenanceStarted`, `MaintenanceCompleted`, `InsurancePolicyCreated`; підписники в `app/services/event_handlers.py` | Побічні ефекти відокремлені від основної операції: витрата після ТО/страхування (`ExpenseRecorder`), оновлення пробігу (`VehicleMileageUpdater`), перевірка ТО за пробігом (`MileageServiceMonitor`), закриття неактуальних сповіщень (`ServiceNotificationResolver`). |
| 4 | **Strategy** | `app/services/notifications/checkers.py`: `NotificationChecker` + `MaintenanceDueChecker`, `InsuranceExpiringChecker`, `LicenseExpiringChecker`, `MedicalCheckChecker`, `MileageServiceChecker`; `app/services/exporters.py`: `ReportExporter` + `JsonExporter`, `CsvExporter` | Взаємозамінні алгоритми пошуку проблем та формату експорту за спільним інтерфейсом. |
| 5 | **Template Method** | `app/services/reports/base.py`: `BaseReport.generate()` → `resolve_period` → `collect` → `aggregate` → `summarize` → `build_result`; підкласи `UtilizationReport`, `CostsReport`, `UsageAnalyticsReport`; хук `csv_tables()` | Однаковий алгоритм побудови всіх звітів, підкласи змінюють лише кроки збору та агрегації. |
| 6 | **Factory Method** (реєстр-фабрика) | `app/services/reports/factory.py`: `ReportFactory.register/create`; `app/services/exporters.py`: `ExporterFactory.create` | API створює звіт за назвою з URL (`/reports/{name}`) і експортер за `?format=`, не знаючи конкретних класів. |
| 7 | **Singleton** | `app/services/settings_service.py`: `SettingsProvider` (`__new__` + lock, кеш налаштувань з БД); `app/core/config.py`: `get_settings()` з `lru_cache` | Єдине джерело налаштувань для всіх checkers та API без зайвих звернень до БД; кеш скидається після `PUT /settings`. |
| 8 | **Facade** | `app/services/dashboard_facade.py`: `DashboardFacade.overview()` | Один простий метод над п'ятьма репозиторіями та сервісом сповіщень для `GET /dashboard`. |
| 9 | **Composite** | `CompositeNotificationChecker` у `checkers.py` | «Усі перевірки» поводяться як одна перевірка — `NotificationService` працює з одним об'єктом. |
| 10 | **Builder** | `app/repositories/query_builder.py`: `QueryBuilder` (`where_eq`, `search`, `date_range`, `order_by`, `build`) | Покрокова побудова SQL-запиту для фільтрів списків; `None`-параметри ігноруються. |

### Як шаблони взаємодіють

```
POST /trips ──► TripService.create ──► Chain of Responsibility (6 валідаторів) ──► Trip(planned)
POST /trips/{id}/start|complete|cancel ──► TripStateMachine (State)
                                   └─► EventBus.publish(TripCompleted)   (Observer)
                                          ├─► VehicleMileageUpdater
                                          └─► MileageServiceMonitor ─► MileageServiceChecker (Strategy)
                                                                     └─► NotificationService.save_candidates
POST /maintenance/{id}/complete ──► EventBus.publish(MaintenanceCompleted)
                                          ├─► ExpenseRecorder  (Expense category=maintenance)
                                          ├─► VehicleMileageUpdater
                                          └─► ServiceNotificationResolver
POST /insurance ──► EventBus.publish(InsurancePolicyCreated) ─► ExpenseRecorder (category=insurance)

Фонова задача (lifespan, кожну годину) і POST /notifications/check
      └─► NotificationService.run_checks ─► CompositeNotificationChecker (Composite)
                                               └─► 5 стратегій (Strategy) ─► SettingsProvider (Singleton)

GET /reports/{name}?format= ──► ReportService ─► ReportFactory (Factory Method) ─► BaseReport.generate (Template Method)
                                              └► ExporterFactory ─► JsonExporter | CsvExporter (Strategy)
GET /dashboard ──► DashboardFacade (Facade) ─► репозиторії (QueryBuilder — Builder) + NotificationService
```

## 5. Dependency Injection

Усі залежності створюються у `app/api/deps.py` — це «composition root» рівня запиту:
`get_db` → репозиторії → `build_event_bus(db)` → сервіси. FastAPI кешує залежність у межах одного
запиту, тому всі об'єкти працюють з однією сесією БД (одна транзакція). У тестах та у фоновій
задачі ті самі фабрики (`build_notification_service`, `build_event_bus`) використовуються повторно.

## 6. Безпека

- Паролі зберігаються як bcrypt-хеші (`app/core/security.py`).
- JWT (HS256) з терміном дії 12 год; `get_current_user` перевіряє токен, `require_roles(...)` — роль.
- Адміністратор: керування автомобілями, водіями, страховками, користувачами, налаштуваннями.
- Диспетчер: перегляд усього, поїздки та їхні переходи, ТО, витрати, сповіщення.
