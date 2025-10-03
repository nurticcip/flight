from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import init_db
from routers import auth_router, flights, bookings, users, admin

app = FastAPI(
    title="Flight Booking API",
    description="A comprehensive flight ticketing service API",
    version="1.0.0"
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database
@app.on_event("startup")
def startup_event():
    init_db()

# Include routers
app.include_router(auth_router.router)
app.include_router(flights.router)
app.include_router(bookings.router)
app.include_router(users.router)
app.include_router(admin.router)

@app.get("/")
def root():
    return {
        "message": "Flight Booking API",
        "version": "1.0.0",
        "docs": "/docs"
    }

@app.get("/api/banners")
def get_public_banners():
    """Public endpoint for banners"""
    from database import SessionLocal
    from models import Banner
    
    db = SessionLocal()
    try:
        banners = db.query(Banner).filter(Banner.is_active == True).order_by(Banner.display_order).all()
        return banners
    finally:
        db.close()

@app.get("/api/offers")
def get_public_offers():
    """Public endpoint for offers"""
    from database import SessionLocal
    from models import Offer
    from datetime import datetime
    
    db = SessionLocal()
    try:
        offers = db.query(Offer).filter(
            Offer.is_active == True,
            Offer.valid_until >= datetime.utcnow()
        ).all()
        return offers
    finally:
        db.close()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
