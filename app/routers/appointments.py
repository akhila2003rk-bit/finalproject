from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models import User, TimeSlot, Appointment, Service
from app.schemas import AppointmentCreate, Appointment as AppointmentSchema, AppointmentUpdate, AppointmentDetail
from app.auth import get_current_user

router = APIRouter()


@router.post("/", response_model=AppointmentSchema, status_code=status.HTTP_201_CREATED)
async def create_appointment(
    appointment: AppointmentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Book a new appointment"""
    # Check if service exists
    service = db.query(Service).filter(Service.id == appointment.service_id).first()
    if not service:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service not found"
        )

    if not service.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This service is not currently available"
        )

    # Check if time slot exists
    time_slot = db.query(TimeSlot).filter(TimeSlot.id == appointment.time_slot_id).first()
    if not time_slot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Time slot not found"
        )

    # Check if time slot is available
    if not time_slot.is_available:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Time slot is not available"
        )

    # Check if time slot belongs to the specified provider
    if time_slot.provider_id != appointment.provider_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Time slot does not belong to the specified provider"
        )

    # Check if service belongs to the provider
    if service.provider_id != appointment.provider_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Service does not belong to the specified provider"
        )

    # Check for conflicts - ensure no other scheduled appointment for this slot
    existing_appointment = db.query(Appointment).filter(
        Appointment.time_slot_id == appointment.time_slot_id,
        Appointment.status == "scheduled"
    ).first()

    if existing_appointment:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This time slot is already booked"
        )

    # Create appointment
    db_appointment = Appointment(
        client_id=current_user.id,
        provider_id=appointment.provider_id,
        service_id=appointment.service_id,
        time_slot_id=appointment.time_slot_id,
        notes=appointment.notes
    )
    db.add(db_appointment)

    # Mark time slot as unavailable
    time_slot.is_available = False

    db.commit()
    db.refresh(db_appointment)
    return db_appointment


@router.get("/", response_model=List[AppointmentDetail])
async def get_appointments(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all appointments for the current user (as client or provider)"""
    rows = db.query(Appointment).filter(
        (Appointment.client_id == current_user.id) |
        (Appointment.provider_id == current_user.id)
    ).all()
    return [
        AppointmentDetail(
            id=a.id,
            client_id=a.client_id,
            provider_id=a.provider_id,
            service_id=a.service_id,
            time_slot_id=a.time_slot_id,
            notes=a.notes,
            status=a.status,
            created_at=a.created_at,
            updated_at=a.updated_at,
            start_time=a.time_slot.start_time,
            end_time=a.time_slot.end_time,
            service=a.service,
            provider=a.provider,
            customer=a.client,
        ) for a in rows
    ]


@router.get("/my-appointments", response_model=List[AppointmentDetail])
async def get_my_appointments(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get appointments for the current customer"""
    rows = db.query(Appointment).filter(
        Appointment.client_id == current_user.id
    ).order_by(Appointment.created_at.desc()).all()
    return [
        AppointmentDetail(
            id=a.id,
            client_id=a.client_id,
            provider_id=a.provider_id,
            service_id=a.service_id,
            time_slot_id=a.time_slot_id,
            notes=a.notes,
            status=a.status,
            created_at=a.created_at,
            updated_at=a.updated_at,
            start_time=a.time_slot.start_time,
            end_time=a.time_slot.end_time,
            service=a.service,
            provider=a.provider,
            customer=a.client,
        ) for a in rows
    ]


@router.get("/provider-appointments", response_model=List[AppointmentDetail])
async def get_provider_appointments(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get appointments for the current provider"""
    if not current_user.is_provider:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only service providers can access this endpoint"
        )
    
    rows = db.query(Appointment).filter(
        Appointment.provider_id == current_user.id
    ).order_by(Appointment.created_at.desc()).all()
    return [
        AppointmentDetail(
            id=a.id,
            client_id=a.client_id,
            provider_id=a.provider_id,
            service_id=a.service_id,
            time_slot_id=a.time_slot_id,
            notes=a.notes,
            status=a.status,
            created_at=a.created_at,
            updated_at=a.updated_at,
            start_time=a.time_slot.start_time,
            end_time=a.time_slot.end_time,
            service=a.service,
            provider=a.provider,
            customer=a.client,
        ) for a in rows
    ]


@router.get("/{appointment_id}", response_model=AppointmentSchema)
async def get_appointment(
    appointment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a specific appointment"""
    appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()

    if not appointment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appointment not found"
        )

    # Check if user is authorized to view this appointment
    if appointment.client_id != current_user.id and appointment.provider_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to view this appointment"
        )

    return appointment


@router.patch("/{appointment_id}", response_model=AppointmentSchema)
async def update_appointment(
    appointment_id: int,
    appointment_update: AppointmentUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update an appointment"""
    appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()

    if not appointment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appointment not found"
        )

    # Only client can modify their appointment
    if appointment.client_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only modify your own appointments"
        )

    # If changing time slot
    if appointment_update.time_slot_id and appointment_update.time_slot_id != appointment.time_slot_id:
        new_time_slot = db.query(TimeSlot).filter(
            TimeSlot.id == appointment_update.time_slot_id
        ).first()

        if not new_time_slot:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="New time slot not found"
            )

        if not new_time_slot.is_available:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="New time slot is not available"
            )

        # Free up old time slot
        old_time_slot = db.query(TimeSlot).filter(
            TimeSlot.id == appointment.time_slot_id
        ).first()
        old_time_slot.is_available = True

        # Mark new time slot as unavailable
        new_time_slot.is_available = False
        appointment.time_slot_id = appointment_update.time_slot_id

    # If changing service
    if appointment_update.service_id and appointment_update.service_id != appointment.service_id:
        new_service = db.query(Service).filter(
            Service.id == appointment_update.service_id
        ).first()

        if not new_service:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="New service not found"
            )

        if not new_service.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This service is not currently available"
            )

        appointment.service_id = appointment_update.service_id

    if appointment_update.notes:
        appointment.notes = appointment_update.notes

    if appointment_update.status:
        appointment.status = appointment_update.status

    db.commit()
    db.refresh(appointment)
    return appointment


@router.delete("/{appointment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_appointment(
    appointment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Cancel an appointment"""
    appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()

    if not appointment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appointment not found"
        )

    # Both client and provider can cancel
    if appointment.client_id != current_user.id and appointment.provider_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to cancel this appointment"
        )

    # Mark appointment as cancelled
    appointment.status = "cancelled"

    # Free up the time slot
    time_slot = db.query(TimeSlot).filter(TimeSlot.id == appointment.time_slot_id).first()
    if time_slot:
        time_slot.is_available = True

    db.commit()
    return None
