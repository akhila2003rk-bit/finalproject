from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.database import engine, Base
from app.routers import auth, appointments, timeslots, services
import os

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Slotify - Online Appointment Scheduling",
    description="API for managing appointments and time slots",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(services.router, prefix="/api/services", tags=["Services"])
app.include_router(timeslots.router, prefix="/api/timeslots", tags=["Time Slots"])
app.include_router(appointments.router, prefix="/api/appointments", tags=["Appointments"])

# Mount static assets (CSS, JS, images)
app.mount("/css", StaticFiles(directory="static/css"), name="css")
app.mount("/js", StaticFiles(directory="static/js"), name="js")


@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "Slotify API"}


# Serve HTML pages
@app.get("/")
async def read_root():
    return FileResponse("static/index.html")


@app.get("/index.html")
async def read_index():
    return FileResponse("static/index.html")


@app.get("/login.html")
async def read_login():
    return FileResponse("static/login.html")


@app.get("/register.html")
async def read_register():
    return FileResponse("static/register.html")


@app.get("/dashboard.html")
async def read_dashboard():
    return FileResponse("static/dashboard.html")


@app.get("/test_api.html")
async def read_test():
    return FileResponse("test_api.html")
