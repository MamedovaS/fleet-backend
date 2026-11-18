# UML-діаграми

Вихідні файли PlantUML: [use-case.puml](use-case.puml), [class-diagram.puml](class-diagram.puml).
Нижче — еквівалентні діаграми у форматі Mermaid (відображаються безпосередньо на GitHub).

## 1. Діаграма варіантів використання (Use Case)

Mermaid не має окремого типу діаграми варіантів використання, тому актори показано як вузли,
а варіанти використання — як заокруглені блоки всередині межі системи.

```mermaid
flowchart LR
    Dispatcher(["👤 Диспетчер"])
    Admin(["👤 Адміністратор"])
    Scheduler(["⏱ Система / планувальник"])
    Admin -. "успадковує права" .-> Dispatcher

    subgraph SYS["Система управління автопарком"]
        UC_Login(["Увійти в систему"])
        UC_Dashboard(["Переглянути дашборд"])
        UC_ViewVehicles(["Переглянути автомобілі та історію"])
        UC_ViewDrivers(["Переглянути водіїв"])
        UC_CreateTrip(["Запланувати поїздку"])
        UC_ValidateTrip(["Перевірити правила поїздки"])
        UC_TripStatus(["Розпочати / завершити / скасувати поїздку"])
        UC_Mileage(["Оновити пробіг авто"])
        UC_PlanMaint(["Планувати ТО"])
        UC_DoMaint(["Розпочати / завершити ТО"])
        UC_Expenses(["Облік витрат"])
        UC_AutoExpense(["Створити витрату автоматично"])
        UC_ViewNotif(["Переглянути сповіщення"])
        UC_Check(["Перевірити необхідність ТО, страховки, посвідчень, медоглядів"])
        UC_Reports(["Сформувати звіти JSON/CSV"])
        UC_ManageVehicles(["Керувати автомобілями"])
        UC_ManageDrivers(["Керувати водіями"])
        UC_Insurance(["Керувати страховими полісами"])
        UC_Users(["Керувати користувачами"])
        UC_Settings(["Змінити налаштування нагадувань"])
    end

    Dispatcher --> UC_Login & UC_Dashboard & UC_ViewVehicles & UC_ViewDrivers
    Dispatcher --> UC_CreateTrip & UC_TripStatus & UC_PlanMaint & UC_DoMaint
    Dispatcher --> UC_Expenses & UC_ViewNotif & UC_Check & UC_Reports
    Admin --> UC_ManageVehicles & UC_ManageDrivers & UC_Insurance & UC_Users & UC_Settings
    Scheduler --> UC_Check

    UC_CreateTrip -. "«include»" .-> UC_ValidateTrip
    UC_TripStatus -. "«include»" .-> UC_Mileage
    UC_Mileage -. "«extend»" .-> UC_Check
    UC_DoMaint -. "«include»" .-> UC_AutoExpense
    UC_Insurance -. "«include»" .-> UC_AutoExpense
```

## 2. Діаграма класів — доменна модель

```mermaid
classDiagram
    class User {
        +int id
        +str username
        +str full_name
        +str password_hash
        +UserRole role
        +bool is_active
    }
    class Vehicle {
        +int id
        +str make
        +str model
        +int year
        +str vin
        +str license_plate
        +FuelType fuel_type
        +TechnicalCondition technical_condition
        +VehicleStatus status
        +int mileage
        +float fuel_consumption
        +date purchase_date
        +display_name() str
        +is_operational() bool
    }
    class Driver {
        +int id
        +str full_name
        +str phone
        +str license_number
        +str license_categories
        +date license_expiry
        +int experience_years
        +date medical_check_date
        +date medical_check_expiry
        +DriverStatus status
        +license_valid_on(day) bool
        +medical_valid_on(day) bool
    }
    class Trip {
        +int id
        +datetime departure_at
        +datetime return_at
        +str route_from
        +str route_to
        +str purpose
        +int start_mileage
        +int end_mileage
        +TripStatus status
        +distance_km() int
        +duration_hours() float
    }
    class MaintenanceRecord {
        +int id
        +MaintenanceType type
        +date scheduled_date
        +date completed_date
        +int mileage_at_service
        +float cost
        +MaintenanceStatus status
        +str service_provider
    }
    class Expense {
        +int id
        +ExpenseCategory category
        +float amount
        +date date
        +float liters
        +int odometer
    }
    class InsurancePolicy {
        +int id
        +str provider
        +str policy_number
        +PolicyType policy_type
        +date start_date
        +date end_date
        +float cost
    }
    class Notification {
        +int id
        +NotificationType type
        +Severity severity
        +str title
        +str message
        +str entity_type
        +int entity_id
        +date due_date
        +bool is_read
        +datetime created_at
    }
    class AppSetting {
        +str key
        +str value
    }
    Vehicle "1" *-- "0..*" Trip
    Driver "1" *-- "0..*" Trip
    Vehicle "1" *-- "0..*" MaintenanceRecord
    Vehicle "1" *-- "0..*" Expense
    Vehicle "1" *-- "0..*" InsurancePolicy
```

## 3. Діаграма класів — шаблони проєктування

```mermaid
classDiagram
    %% State
    class TripStateMachine {
        +Trip trip
        +start(now)
        +complete(end_mileage, return_at)
        +cancel()
        +transition_to(state)
    }
    class TripState {
        <<abstract>>
        +TripStatus status
        +start(machine, now)
        +complete(machine, end_mileage, return_at)
        +cancel(machine)
    }
    TripStateMachine o-- TripState
    TripState <|-- PlannedState
    TripState <|-- InProgressState
    TripState <|-- CompletedState
    TripState <|-- CancelledState

    %% Chain of Responsibility
    class TripValidator {
        <<abstract>>
        -TripValidator next
        +set_next(handler) TripValidator
        +validate(ctx)
        +check(ctx)*
    }
    TripValidator o-- TripValidator : next
    TripValidator <|-- VehicleAvailableValidator
    TripValidator <|-- VehicleConditionValidator
    TripValidator <|-- DriverActiveValidator
    TripValidator <|-- DriverLicenseValidator
    TripValidator <|-- DriverMedicalValidator
    TripValidator <|-- NoActiveTripValidator

    %% Observer
    class EventBus {
        +subscribe(event_type, handler)
        +publish(event)
    }
    class DomainEvent {
        <<abstract>>
    }
    DomainEvent <|-- TripCompleted
    DomainEvent <|-- MaintenanceCompleted
    DomainEvent <|-- InsurancePolicyCreated
    EventBus o-- ExpenseRecorder
    EventBus o-- VehicleMileageUpdater
    EventBus o-- MileageServiceMonitor
    EventBus o-- ServiceNotificationResolver

    %% Strategy + Composite
    class NotificationChecker {
        <<interface>>
        +check(settings, today) list
    }
    NotificationChecker <|.. MaintenanceDueChecker
    NotificationChecker <|.. InsuranceExpiringChecker
    NotificationChecker <|.. LicenseExpiringChecker
    NotificationChecker <|.. MedicalCheckChecker
    NotificationChecker <|.. MileageServiceChecker
    NotificationChecker <|.. CompositeNotificationChecker
    CompositeNotificationChecker o-- NotificationChecker : children
    NotificationService --> NotificationChecker
    MileageServiceMonitor --> MileageServiceChecker

    %% Singleton
    class SettingsProvider {
        <<singleton>>
        -_instance
        -_cache
        +get(session) SettingsOut
        +update(session, data)
        +invalidate()
    }
    NotificationService --> SettingsProvider

    %% Template Method + Factory Method
    class BaseReport {
        <<abstract>>
        +generate(date_from, date_to) dict
        +resolve_period()
        +collect(period)*
        +aggregate(data, period)*
        +summarize(data, sections, period)*
        +csv_tables(result)
    }
    BaseReport <|-- UtilizationReport
    BaseReport <|-- CostsReport
    BaseReport <|-- UsageAnalyticsReport
    class ReportFactory {
        +register(cls)
        +create(name, session) BaseReport
    }
    ReportFactory ..> BaseReport : creates

    %% Export Strategy
    class ReportExporter {
        <<interface>>
        +export(report, result) ExportResult
    }
    ReportExporter <|.. JsonExporter
    ReportExporter <|.. CsvExporter
    ExporterFactory ..> ReportExporter : creates
    ReportService ..> ReportFactory
    ReportService ..> ExporterFactory

    %% Facade, services, Builder
    class DashboardFacade {
        <<facade>>
        +overview() dict
    }
    DashboardFacade --> NotificationService
    TripService --> TripValidator
    TripService ..> TripStateMachine
    TripService --> EventBus
    MaintenanceService --> EventBus
    InsuranceService --> EventBus
    class BaseRepository~T~ {
        +get(id)
        +list(stmt)
        +add(entity)
        +update(entity, data)
        +delete(entity)
        +query() QueryBuilder
    }
    class QueryBuilder {
        <<builder>>
        +where_eq(col, value)
        +search(cols, term)
        +date_range(col, from, to)
        +order_by(clauses)
        +build() Select
    }
    BaseRepository ..> QueryBuilder
    BaseRepository <|-- TripRepository
    BaseRepository <|-- VehicleRepository
    TripService --> TripRepository
```

## 4. Діаграма станів поїздки

```mermaid
stateDiagram-v2
    [*] --> planned : POST /trips (ланцюжок валідації)
    planned --> in_progress : start
    planned --> cancelled : cancel
    in_progress --> completed : complete(end_mileage)
    in_progress --> cancelled : cancel
    completed --> [*]
    cancelled --> [*]
```
