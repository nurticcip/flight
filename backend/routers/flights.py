from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_
from datetime import datetime
from typing import Optional, List
from database import get_db
from models import Flight, User, UserRole, Company
from schemas import FlightCreate, FlightUpdate, FlightResponse
from auth import get_current_user, require_role

router = APIRouter(prefix="/api/flights", tags=["Flights"])

@router.get("", response_model=List[FlightResponse])
def get_flights(
    origin: Optional[str] = None,
    destination: Optional[str] = None,
    date: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    stops: Optional[int] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Get all available flights with optional filters"""
    query = db.query(Flight).filter(Flight.is_active == True, Flight.available_seats > 0)
    
    if origin:
        query = query.filter(Flight.origin.ilike(f"%{origin}%"))
    if destination:
        query = query.filter(Flight.destination.ilike(f"%{destination}%"))
    if date:
        date_obj = datetime.strptime(date, "%Y-%m-%d")
        query = query.filter(
            and_(
                Flight.departure_time >= date_obj,
                Flight.departure_time < datetime(date_obj.year, date_obj.month, date_obj.day, 23, 59, 59)
            )
        )
    if min_price:
        query = query.filter(Flight.price >= min_price)
    if max_price:
        query = query.filter(Flight.price <= max_price)
    if stops is not None:
        query = query.filter(Flight.stops == stops)
    
    flights = query.offset(skip).limit(limit).all()
    return flights

@router.get("/{flight_id}", response_model=FlightResponse)
def get_flight(flight_id: int, db: Session = Depends(get_db)):
    """Get flight details by ID"""
    flight = db.query(Flight).filter(Flight.id == flight_id).first()
    if not flight:
        raise HTTPException(status_code=404, detail="Flight not found")
    return flight

@router.post("", response_model=FlightResponse)
def create_flight(
    flight_data: FlightCreate,
    current_user: User = Depends(require_role([UserRole.COMPANY_MANAGER, UserRole.ADMIN])),
    db: Session = Depends(get_db)
):
    """Create a new flight (Company Manager or Admin only)"""
    # Check if flight number exists
    existing_flight = db.query(Flight).filter(Flight.flight_number == flight_data.flight_number).first()
    if existing_flight:
        raise HTTPException(status_code=400, detail="Flight number already exists")
    
    # Verify company exists
    company = db.query(Company).filter(Company.id == flight_data.company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    
    # Calculate duration if not provided
    duration = flight_data.duration
    if not duration:
        duration = int((flight_data.arrival_time - flight_data.departure_time).total_seconds() / 60)
    
    new_flight = Flight(
        **flight_data.model_dump(),
        available_seats=flight_data.total_seats,
        duration=duration
    )
    
    db.add(new_flight)
    db.commit()
    db.refresh(new_flight)
    
    return new_flight

@router.put("/{flight_id}", response_model=FlightResponse)
def update_flight(
    flight_id: int,
    flight_data: FlightUpdate,
    current_user: User = Depends(require_role([UserRole.COMPANY_MANAGER, UserRole.ADMIN])),
    db: Session = Depends(get_db)
):
    """Update flight details"""
    flight = db.query(Flight).filter(Flight.id == flight_id).first()
    if not flight:
        raise HTTPException(status_code=404, detail="Flight not found")
    
    # Company managers can only update their own flights
    if current_user.role == UserRole.COMPANY_MANAGER:
        if flight.company_id != current_user.company_id:
            raise HTTPException(status_code=403, detail="Not authorized to update this flight")
    
    for key, value in flight_data.model_dump(exclude_unset=True).items():
        setattr(flight, key, value)
    
    db.commit()
    db.refresh(flight)
    
    return flight

@router.delete("/{flight_id}")
def delete_flight(
    flight_id: int,
    current_user: User = Depends(require_role([UserRole.COMPANY_MANAGER, UserRole.ADMIN])),
    db: Session = Depends(get_db)
):
    """Delete a flight"""
    flight = db.query(Flight).filter(Flight.id == flight_id).first()
    if not flight:
        raise HTTPException(status_code=404, detail="Flight not found")
    
    # Company managers can only delete their own flights
    if current_user.role == UserRole.COMPANY_MANAGER:
        if flight.company_id != current_user.company_id:
            raise HTTPException(status_code=403, detail="Not authorized to delete this flight")
    
    db.delete(flight)
    db.commit()
    
    return {"message": "Flight deleted successfully"}
