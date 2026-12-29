"""Domain enumerations (values match the API contract)."""
from enum import StrEnum


class UserRole(StrEnum):
    ADMIN = "admin"
    DISPATCHER = "dispatcher"


class VehicleStatus(StrEnum):
    AVAILABLE = "available"
    IN_TRIP = "in_trip"
    MAINTENANCE = "maintenance"
    DECOMMISSIONED = "decommissioned"


class TechnicalCondition(StrEnum):
    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"


class FuelType(StrEnum):
    PETROL = "petrol"
    DIESEL = "diesel"
    GAS = "gas"
    ELECTRIC = "electric"
    HYBRID = "hybrid"


class DriverStatus(StrEnum):
    ACTIVE = "active"
    ON_LEAVE = "on_leave"
    DISMISSED = "dismissed"


class TripStatus(StrEnum):
    PLANNED = "planned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class MaintenanceStatus(StrEnum):
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class MaintenanceType(StrEnum):
    OIL_CHANGE = "oil_change"
    INSPECTION = "inspection"
    TIRE_CHANGE = "tire_change"
    REPAIR = "repair"
    BRAKE_SERVICE = "brake_service"
    OTHER = "other"


class ExpenseCategory(StrEnum):
    FUEL = "fuel"
    REPAIR = "repair"
    INSURANCE = "insurance"
    MAINTENANCE = "maintenance"
    OTHER = "other"


class NotificationType(StrEnum):
    MAINTENANCE_DUE = "maintenance_due"
    INSURANCE_EXPIRING = "insurance_expiring"
    LICENSE_EXPIRING = "license_expiring"
    MEDICAL_CHECK_DUE = "medical_check_due"
    MILEAGE_SERVICE = "mileage_service"


class Severity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class PolicyType(StrEnum):
    OSAGO = "OSAGO"
    KASKO = "KASKO"

    @property
    def label(self) -> str:
        """Ukrainian name used in generated texts (expense descriptions, notifications)."""
        return {"OSAGO": "ОСЦПВ", "KASKO": "КАСКО"}[self.value]
