from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from typing import Optional


# User Schemas
class UserBase(BaseModel):
    username: str
    email: EmailStr
    is_provider: bool = False
    full_name: Optional[str] = None
    phone: Optional[str] = None


class UserCreate(UserBase):
    password: str


class UserLogin(BaseModel):
    username: str
    password: str


class User(UserBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str
    user_id: int
    username: str
    email: str
    full_name: Optional[str] = None
    is_provider: bool = False


class TokenData(BaseModel):
    username: Optional[str] = None


# TimeSlot Schemas
class TimeSlotBase(BaseModel):
    start_time: datetime
    end_time: datetime


class TimeSlotCreate(TimeSlotBase):
    pass


class TimeSlot(TimeSlotBase):
    id: int
    provider_id: int
    is_available: bool
    created_at: datetime

    class Config:
        from_attributes = True


# Service Schemas
class ServiceBase(BaseModel):
    name: str
    description: Optional[str] = None
    duration_minutes: int = 60
    price: Optional[float] = None
    category: Optional[str] = None
    is_active: bool = True


class ServiceCreate(ServiceBase):
    pass


class ServiceUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    duration_minutes: Optional[int] = None
    price: Optional[float] = None
    category: Optional[str] = None
    is_active: Optional[bool] = None


class Service(ServiceBase):
    id: int
    provider_id: int
    created_at: datetime

    class Config:
        from_attributes = True


# Appointment Schemas
class AppointmentBase(BaseModel):
    time_slot_id: int
    provider_id: int
    service_id: int
    notes: Optional[str] = None


class AppointmentCreate(AppointmentBase):
    pass


class AppointmentUpdate(BaseModel):
    time_slot_id: Optional[int] = None
    service_id: Optional[int] = None
    notes: Optional[str] = None
    status: Optional[str] = None


class Appointment(AppointmentBase):
    id: int
    client_id: int
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# Enriched Appointment schema for UI needs
class AppointmentDetail(BaseModel):
    id: int
    client_id: int
    provider_id: int
    service_id: int
    time_slot_id: int
    notes: Optional[str] = None
    status: str
    created_at: datetime
    updated_at: datetime

    # Flattened times from the related time slot
    start_time: datetime
    end_time: datetime

    # Embedded models
    service: Optional[Service] = None
    provider: Optional[User] = None
    customer: Optional[User] = None

    class Config:
        from_attributes = True
