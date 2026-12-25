from pydantic import BaseModel, ConfigDict


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class VehicleShort(ORMModel):
    id: int
    make: str
    model: str
    license_plate: str


class DriverShort(ORMModel):
    id: int
    full_name: str


class CountOut(BaseModel):
    count: int


class CreatedOut(BaseModel):
    created: int
