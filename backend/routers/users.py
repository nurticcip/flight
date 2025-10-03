from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
from datetime import datetime, timedelta
from database import get_db
from models import User, UserRole, Flight, Booking, BookingStatus
from schemas import UserResponse, Statistics
from auth import get_current_user, require_role

router = APIRouter(prefix="/api/users", tags=["Users"])

@router.get("/me", response_model=UserResponse)
def get_current_user_info(current_user: User = Depends(get_current_user)):
    """Get current user information"""
    return current_user

@router.get("/company/flights", response_model=List)
def get_company_flights(
    current_user: User = Depends(require_role([UserRole.COMPANY_MANAGER])),
    db: Session = Depends(get_db)
):
    """Get flights for company manager's company"""
    if not current_user.company_id:
        raise HTTPException(status_code=400, detail="User not assigned to any company")
    
    flights = db.query(Flight).filter(Flight.company_id == current_user.company_id).all()
    return flights

@router.get("/company/passengers/{flight_id}")
def get_flight_passengers(
    flight_id: int,
    current_user: User = Depends(require_role([UserRole.COMPANY_MANAGER])),
    db: Session = Depends(get_db)
):
    """Get passenger list for a specific flight"""
    flight = db.query(Flight).filter(Flight.id == flight_id).first()
    if not flight:
        raise HTTPException(status_code=404, detail="Flight not found")
    
    if flight.company_id != current_user.company_id:
        raise HTTPException(status_code=403, detail="Not authorized to view passengers for this flight")
    
    bookings = db.query(Booking).filter(
        Booking.flight_id == flight_id,
        Booking.status == BookingStatus.CONFIRMED
    ).all()
    
    passengers = []
    for booking in bookings:
        passengers.append({
            "booking_id": booking.id,
            "confirmation_id": booking.confirmation_id,
            "user_name": booking.user.full_name,
            "user_email": booking.user.email,
            "passengers": booking.passengers,
            "total_price": booking.total_price,
            "booking_date": booking.booking_date
        })
    
    return passengers

@router.get("/company/statistics", response_model=Statistics)
def get_company_statistics(
    current_user: User = Depends(require_role([UserRole.COMPANY_MANAGER])),
    db: Session = Depends(get_db)
):
    """Get statistics for company manager"""
    if not current_user.company_id:
        raise HTTPException(status_code=400, detail="User not assigned to any company")
    
    # Total flights
    total_flights = db.query(Flight).filter(Flight.company_id == current_user.company_id).count()
    
    # Active flights
    active_flights = db.query(Flight).filter(
        Flight.company_id == current_user.company_id,
        Flight.is_active == True,
        Flight.departure_time > datetime.utcnow()
    ).count()
    
    # Completed flights
    completed_flights = db.query(Flight).filter(
        Flight.company_id == current_user.company_id,
        Flight.departure_time < datetime.utcnow()
    ).count()
    
    # Total passengers and revenue
    bookings = db.query(Booking).join(Flight).filter(
        Flight.company_id == current_user.company_id,
        Booking.status == BookingStatus.CONFIRMED
    ).all()
    
    total_passengers = sum(b.passengers for b in bookings)
    total_revenue = sum(b.total_price for b in bookings)
    
    # Bookings today
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0)
    bookings_today = db.query(Booking).join(Flight).filter(
        Flight.company_id == current_user.company_id,
        Booking.booking_date >= today_start
    ).count()
    
    return Statistics(
        total_flights=total_flights,
        active_flights=active_flights,
        completed_flights=completed_flights,
        total_passengers=total_passengers,
        total_revenue=total_revenue,
        bookings_today=bookings_today
    )
