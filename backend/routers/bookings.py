from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List
import uuid
from database import get_db
from models import Booking, Flight, User, BookingStatus
from schemas import BookingCreate, BookingResponse
from auth import get_current_user

router = APIRouter(prefix="/api/bookings", tags=["Bookings"])

@router.post("", response_model=BookingResponse)
def create_booking(
    booking_data: BookingCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new booking"""
    flight = db.query(Flight).filter(Flight.id == booking_data.flight_id).first()
    if not flight:
        raise HTTPException(status_code=404, detail="Flight not found")
    
    if not flight.is_active:
        raise HTTPException(status_code=400, detail="Flight is not available")
    
    if flight.available_seats < booking_data.passengers:
        raise HTTPException(status_code=400, detail="Not enough available seats")
    
    # Generate confirmation ID
    confirmation_id = f"BK{uuid.uuid4().hex[:8].upper()}"
    
    # Calculate total price
    total_price = flight.price * booking_data.passengers
    
    # Create booking
    new_booking = Booking(
        confirmation_id=confirmation_id,
        user_id=current_user.id,
        flight_id=flight.id,
        passengers=booking_data.passengers,
        total_price=total_price,
        payment_method=booking_data.payment_method,
        status=BookingStatus.CONFIRMED
    )
    
    # Update available seats
    flight.available_seats -= booking_data.passengers
    
    db.add(new_booking)
    db.commit()
    db.refresh(new_booking)
    
    return new_booking

@router.get("", response_model=List[BookingResponse])
def get_my_bookings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get current user's bookings"""
    bookings = db.query(Booking).filter(Booking.user_id == current_user.id).all()
    return bookings

@router.get("/{booking_id}", response_model=BookingResponse)
def get_booking(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get booking details"""
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    if booking.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to view this booking")
    
    return booking

@router.post("/{booking_id}/cancel")
def cancel_booking(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Cancel a booking (refundable up to 24h before flight)"""
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    if booking.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to cancel this booking")
    
    if booking.status == BookingStatus.CANCELLED:
        raise HTTPException(status_code=400, detail="Booking already cancelled")
    
    flight = booking.flight
    time_until_flight = flight.departure_time - datetime.utcnow()
    
    if time_until_flight < timedelta(hours=24):
        raise HTTPException(
            status_code=400,
            detail="Cannot cancel booking less than 24 hours before departure"
        )
    
    # Update booking status
    booking.status = BookingStatus.CANCELLED
    
    # Restore available seats
    flight.available_seats += booking.passengers
    
    db.commit()
    
    return {"message": "Booking cancelled successfully", "refund_amount": booking.total_price}
