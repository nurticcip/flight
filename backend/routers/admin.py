from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
from datetime import datetime
from database import get_db
from models import User, UserRole, Company, Flight, Booking, Banner, Offer, BookingStatus
from schemas import (
    UserResponse, UserUpdate, CompanyCreate, CompanyResponse,
    BannerCreate, BannerResponse, OfferCreate, OfferResponse, Statistics
)
from auth import require_role

router = APIRouter(prefix="/api/admin", tags=["Admin"])

# User Management
@router.get("/users", response_model=List[UserResponse])
def get_all_users(
    current_user: User = Depends(require_role([UserRole.ADMIN])),
    db: Session = Depends(get_db)
):
    """Get all users"""
    users = db.query(User).all()
    return users

@router.put("/users/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    user_data: UserUpdate,
    current_user: User = Depends(require_role([UserRole.ADMIN])),
    db: Session = Depends(get_db)
):
    """Update user (block/unblock, change role)"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    for key, value in user_data.model_dump(exclude_unset=True).items():
        setattr(user, key, value)
    
    db.commit()
    db.refresh(user)
    
    return user

# Company Management
@router.post("/companies", response_model=CompanyResponse)
def create_company(
    company_data: CompanyCreate,
    current_user: User = Depends(require_role([UserRole.ADMIN])),
    db: Session = Depends(get_db)
):
    """Create a new company"""
    existing = db.query(Company).filter(Company.code == company_data.code).first()
    if existing:
        raise HTTPException(status_code=400, detail="Company code already exists")
    
    new_company = Company(**company_data.model_dump())
    db.add(new_company)
    db.commit()
    db.refresh(new_company)
    
    return new_company

@router.get("/companies", response_model=List[CompanyResponse])
def get_all_companies(
    current_user: User = Depends(require_role([UserRole.ADMIN])),
    db: Session = Depends(get_db)
):
    """Get all companies"""
    companies = db.query(Company).all()
    return companies

@router.delete("/companies/{company_id}")
def delete_company(
    company_id: int,
    current_user: User = Depends(require_role([UserRole.ADMIN])),
    db: Session = Depends(get_db)
):
    """Delete a company"""
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    
    db.delete(company)
    db.commit()
    
    return {"message": "Company deleted successfully"}

@router.put("/companies/{company_id}/assign-manager/{user_id}")
def assign_manager(
    company_id: int,
    user_id: int,
    current_user: User = Depends(require_role([UserRole.ADMIN])),
    db: Session = Depends(get_db)
):
    """Assign a manager to a company"""
    company = db.query(Company).filter(Company.id == company_id).first()
    user = db.query(User).filter(User.id == user_id).first()
    
    if not company or not user:
        raise HTTPException(status_code=404, detail="Company or user not found")
    
    user.company_id = company_id
    user.role = UserRole.COMPANY_MANAGER
    
    db.commit()
    
    return {"message": f"User {user.username} assigned as manager to {company.name}"}

# Banner Management
@router.post("/banners", response_model=BannerResponse)
def create_banner(
    banner_data: BannerCreate,
    current_user: User = Depends(require_role([UserRole.ADMIN])),
    db: Session = Depends(get_db)
):
    """Create a new banner"""
    new_banner = Banner(**banner_data.model_dump())
    db.add(new_banner)
    db.commit()
    db.refresh(new_banner)
    
    return new_banner

@router.get("/banners", response_model=List[BannerResponse])
def get_all_banners(
    current_user: User = Depends(require_role([UserRole.ADMIN])),
    db: Session = Depends(get_db)
):
    """Get all banners"""
    banners = db.query(Banner).all()
    return banners

@router.delete("/banners/{banner_id}")
def delete_banner(
    banner_id: int,
    current_user: User = Depends(require_role([UserRole.ADMIN])),
    db: Session = Depends(get_db)
):
    """Delete a banner"""
    banner = db.query(Banner).filter(Banner.id == banner_id).first()
    if not banner:
        raise HTTPException(status_code=404, detail="Banner not found")
    
    db.delete(banner)
    db.commit()
    
    return {"message": "Banner deleted successfully"}

# Offer Management
@router.post("/offers", response_model=OfferResponse)
def create_offer(
    offer_data: OfferCreate,
    current_user: User = Depends(require_role([UserRole.ADMIN])),
    db: Session = Depends(get_db)
):
    """Create a new offer"""
    new_offer = Offer(**offer_data.model_dump())
    db.add(new_offer)
    db.commit()
    db.refresh(new_offer)
    
    return new_offer

@router.get("/offers", response_model=List[OfferResponse])
def get_all_offers(
    current_user: User = Depends(require_role([UserRole.ADMIN])),
    db: Session = Depends(get_db)
):
    """Get all offers"""
    offers = db.query(Offer).all()
    return offers

# Statistics
@router.get("/statistics", response_model=Statistics)
def get_system_statistics(
    current_user: User = Depends(require_role([UserRole.ADMIN])),
    db: Session = Depends(get_db)
):
    """Get system-wide statistics"""
    total_flights = db.query(Flight).count()
    active_flights = db.query(Flight).filter(
        Flight.is_active == True,
        Flight.departure_time > datetime.utcnow()
    ).count()
    completed_flights = db.query(Flight).filter(Flight.departure_time < datetime.utcnow()).count()
    
    bookings = db.query(Booking).filter(Booking.status == BookingStatus.CONFIRMED).all()
    total_passengers = sum(b.passengers for b in bookings)
    total_revenue = sum(b.total_price for b in bookings)
    
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0)
    bookings_today = db.query(Booking).filter(Booking.booking_date >= today_start).count()
    
    return Statistics(
        total_flights=total_flights,
        active_flights=active_flights,
        completed_flights=completed_flights,
        total_passengers=total_passengers,
        total_revenue=total_revenue,
        bookings_today=bookings_today
    )
