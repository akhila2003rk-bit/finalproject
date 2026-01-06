from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.database import get_db
from app.models import User, Service, Appointment
from app.schemas import ServiceCreate, ServiceUpdate, Service as ServiceSchema
from app.auth import get_current_user

router = APIRouter()


@router.post("/", response_model=ServiceSchema, status_code=status.HTTP_201_CREATED)
async def create_service(
    service: ServiceCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new service (only for service providers)"""
    if not current_user.is_provider:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only service providers can create services"
        )

    db_service = Service(
        provider_id=current_user.id,
        name=service.name,
        description=service.description,
        duration_minutes=service.duration_minutes,
        price=service.price,
        category=service.category,
        is_active=service.is_active
    )
    db.add(db_service)
    db.commit()
    db.refresh(db_service)
    return db_service


@router.get("/", response_model=List[ServiceSchema])
async def get_services(
    provider_id: Optional[int] = Query(None, description="Filter by provider ID"),
    category: Optional[str] = Query(None, description="Filter by category"),
    active_only: bool = Query(True, description="Show only active services"),
    db: Session = Depends(get_db)
):
    """Get all services with optional filters"""
    query = db.query(Service)

    if provider_id:
        query = query.filter(Service.provider_id == provider_id)

    if category:
        query = query.filter(Service.category == category)

    if active_only:
        query = query.filter(Service.is_active == True)

    services = query.order_by(Service.created_at.desc()).all()
    return services


@router.get("/my-services", response_model=List[ServiceSchema])
async def get_my_services(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get services for the current provider"""
    if not current_user.is_provider:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only service providers have services"
        )

    services = db.query(Service).filter(
        Service.provider_id == current_user.id
    ).order_by(Service.created_at.desc()).all()
    return services


@router.get("/categories", response_model=List[str])
async def get_categories(db: Session = Depends(get_db)):
    """Get all unique service categories"""
    categories = db.query(Service.category).filter(
        Service.category.isnot(None),
        Service.is_active == True
    ).distinct().all()
    return [cat[0] for cat in categories if cat[0]]


@router.get("/{service_id}", response_model=ServiceSchema)
async def get_service(service_id: int, db: Session = Depends(get_db)):
    """Get a specific service by ID"""
    service = db.query(Service).filter(Service.id == service_id).first()
    if not service:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service not found"
        )
    return service


@router.patch("/{service_id}", response_model=ServiceSchema)
async def update_service(
    service_id: int,
    service_update: ServiceUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update a service"""
    service = db.query(Service).filter(Service.id == service_id).first()

    if not service:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service not found"
        )

    if service.provider_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update your own services"
        )

    # Update fields
    if service_update.name is not None:
        service.name = service_update.name
    if service_update.description is not None:
        service.description = service_update.description
    if service_update.duration_minutes is not None:
        service.duration_minutes = service_update.duration_minutes
    if service_update.price is not None:
        service.price = service_update.price
    if service_update.category is not None:
        service.category = service_update.category
    if service_update.is_active is not None:
        service.is_active = service_update.is_active

    db.commit()
    db.refresh(service)
    return service


@router.delete("/{service_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_service(
    service_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a service"""
    service = db.query(Service).filter(Service.id == service_id).first()

    if not service:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service not found"
        )

    if service.provider_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own services"
        )

    # Prevent deletion if there are scheduled appointments for this service
    scheduled = db.query(Appointment).filter(
        Appointment.service_id == service_id,
        Appointment.status == "scheduled"
    ).first()

    if scheduled:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete service with scheduled appointments"
        )

    db.delete(service)
    db.commit()
    return None
