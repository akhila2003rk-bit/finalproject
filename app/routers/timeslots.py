from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
from app.database import get_db
from app.models import User, TimeSlot, Appointment
from app.schemas import TimeSlotCreate, TimeSlot as TimeSlotSchema
from app.auth import get_current_user

router = APIRouter()


@router.post("/", response_model=TimeSlotSchema, status_code=status.HTTP_201_CREATED)
async def create_time_slot(
    time_slot: TimeSlotCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new time slot (only for service providers)"""
    if not current_user.is_provider:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only service providers can create time slots"
        )

    # Validate time slot
    if time_slot.end_time <= time_slot.start_time:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="End time must be after start time"
        )

    # Check for conflicts with existing time slots
    conflicts = db.query(TimeSlot).filter(
        TimeSlot.provider_id == current_user.id,
        TimeSlot.start_time < time_slot.end_time,
        TimeSlot.end_time > time_slot.start_time
    ).first()

    if conflicts:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Time slot conflicts with an existing slot"
        )

    # Create time slot
    db_time_slot = TimeSlot(
        provider_id=current_user.id,
        start_time=time_slot.start_time,
        end_time=time_slot.end_time
    )
    db.add(db_time_slot)
    db.commit()
    db.refresh(db_time_slot)
    return db_time_slot


@router.get("/", response_model=List[TimeSlotSchema])
async def get_time_slots(
    provider_id: int = Query(None, description="Filter by provider ID"),
    available_only: bool = Query(True, description="Show only available slots"),
    start_date: datetime = Query(None, description="Filter slots after this date"),
    db: Session = Depends(get_db)
):
    """Get all time slots with optional filters"""
    query = db.query(TimeSlot)

    if provider_id:
        query = query.filter(TimeSlot.provider_id == provider_id)

    if available_only:
        query = query.filter(TimeSlot.is_available == True)

    if start_date:
        query = query.filter(TimeSlot.start_time >= start_date)

    time_slots = query.order_by(TimeSlot.start_time).all()
    return time_slots


@router.get("/provider/{provider_id}", response_model=List[TimeSlotSchema])
async def get_provider_time_slots(
    provider_id: int,
    available_only: bool = Query(True, description="Show only available slots"),
    start_date: datetime = Query(None, description="Filter slots after this date"),
    db: Session = Depends(get_db)
):
    """Get time slots for a specific provider (alias route)."""
    query = db.query(TimeSlot).filter(TimeSlot.provider_id == provider_id)

    if available_only:
        query = query.filter(TimeSlot.is_available == True)

    if start_date:
        query = query.filter(TimeSlot.start_time >= start_date)

    return query.order_by(TimeSlot.start_time).all()


@router.get("/my-slots", response_model=List[TimeSlotSchema])
async def get_my_time_slots(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get time slots for the current provider"""
    if not current_user.is_provider:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only service providers have time slots"
        )

    time_slots = db.query(TimeSlot).filter(
        TimeSlot.provider_id == current_user.id
    ).order_by(TimeSlot.start_time).all()
    return time_slots


@router.delete("/{slot_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_time_slot(
    slot_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a time slot (only if no appointments are booked)"""
    time_slot = db.query(TimeSlot).filter(TimeSlot.id == slot_id).first()

    if not time_slot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Time slot not found"
        )

    if time_slot.provider_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own time slots"
        )

    # Check if there are any appointments for this slot
    appointments = db.query(Appointment).filter(
        Appointment.time_slot_id == slot_id,
        Appointment.status == "scheduled"
    ).first()

    if appointments:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete time slot with scheduled appointments"
        )

    db.delete(time_slot)
    db.commit()
    return None
