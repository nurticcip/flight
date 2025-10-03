from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from typing import Optional, List
from models import UserRole, BookingStatus

# User Schemas
class UserBase(BaseModel):
    email: EmailStr
    username: str
    full_name: Optional[str] = None

class UserCreate(UserBase):
    password: str
    role: UserRole = UserRole.USER

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    is_active: Optional[bool] = None
    role: Optional[UserRole] = None

class UserResponse(UserBase):
    id: int
    role: UserRole
    is_active: bool
    created_at: datetime
    company_id: Optional[int] = None
    
    class Config:
        from_attributes = True

# Company Schemas
class CompanyBase(BaseModel):
    name: str
    code: str
    logo_url: Optional[str] = None
    description: Optional[str] = None

class CompanyCreate(CompanyBase):
    pass

class CompanyResponse(CompanyBase):
    id: int
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

# Flight Schemas
class FlightBase(BaseModel):
    flight_number: str
    origin: str
    destination: str
    departure_time: datetime
    arrival_time: datetime
    price: float
    total_seats: int
    duration: Optional[int] = None
    stops: int = 0

class FlightCreate(FlightBase):
    company_id: int

class FlightUpdate(BaseModel):
    price: Optional[float] = None
    available_seats: Optional[int] = None
    is_active: Optional[bool] = None

class FlightResponse(FlightBase):
    id: int
    company_id: int
    available_seats: int
    is_active: bool
    created_at: datetime
    company: Optional[CompanyResponse] = None
    
    class Config:
        from_attributes = True

# Booking Schemas
class BookingCreate(BaseModel):
    flight_id: int
    passengers: int = 1
    payment_method: str = "credit_card"

class BookingResponse(BaseModel):
    id: int
    confirmation_id: str
    user_id: int
    flight_id: int
    passengers: int
    total_price: float
    status: BookingStatus
    booking_date: datetime
    payment_method: str
    flight: Optional[FlightResponse] = None
    
    class Config:
        from_attributes = True

# Banner Schemas
class BannerCreate(BaseModel):
    title: str
    description: Optional[str] = None
    image_url: str
    link_url: Optional[str] = None
    display_order: int = 0

class BannerResponse(BannerCreate):
    id: int
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

# Offer Schemas
class OfferCreate(BaseModel):
    title: str
    description: Optional[str] = None
    discount_percentage: Optional[float] = None
    promo_code: Optional[str] = None
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None

class OfferResponse(OfferCreate):
    id: int
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

# Auth Schemas
class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

class LoginRequest(BaseModel):
    username: str
    password: str

# Statistics Schemas
class Statistics(BaseModel):
    total_flights: int
    active_flights: int
    completed_flights: int
    total_passengers: int
    total_revenue: float
    bookings_today: int
