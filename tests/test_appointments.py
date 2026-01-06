import pytest
from fastapi import status
from datetime import datetime, timedelta


@pytest.fixture
def test_time_slot(client, test_provider, auth_token_provider):
    """Create a test time slot"""
    start_time = datetime.utcnow() + timedelta(days=1)
    end_time = start_time + timedelta(hours=1)
    
    slot_data = {
        "start_time": start_time.isoformat(),
        "end_time": end_time.isoformat()
    }
    
    response = client.post(
        "/api/timeslots/",
        json=slot_data,
        headers={"Authorization": f"Bearer {auth_token_provider}"}
    )
    return response.json()


def test_create_appointment(client, test_user, test_provider, auth_token_user, test_time_slot):
    """Test creating an appointment"""
    appointment_data = {
        "time_slot_id": test_time_slot["id"],
        "provider_id": test_provider["id"],
        "service_description": "Test appointment"
    }
    
    response = client.post(
        "/api/appointments/",
        json=appointment_data,
        headers={"Authorization": f"Bearer {auth_token_user}"}
    )
    
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["client_id"] == test_user["id"]
    assert data["provider_id"] == test_provider["id"]
    assert data["status"] == "scheduled"


def test_create_appointment_unavailable_slot(client, test_user, test_provider, auth_token_user, test_time_slot):
    """Test creating appointment for already booked slot"""
    appointment_data = {
        "time_slot_id": test_time_slot["id"],
        "provider_id": test_provider["id"],
        "service_description": "First appointment"
    }
    
    # Book the slot
    client.post(
        "/api/appointments/",
        json=appointment_data,
        headers={"Authorization": f"Bearer {auth_token_user}"}
    )
    
    # Try to book again
    response = client.post(
        "/api/appointments/",
        json=appointment_data,
        headers={"Authorization": f"Bearer {auth_token_user}"}
    )
    
    assert response.status_code == status.HTTP_409_CONFLICT


def test_get_appointments(client, test_user, test_provider, auth_token_user, test_time_slot):
    """Test retrieving appointments"""
    # Create an appointment
    appointment_data = {
        "time_slot_id": test_time_slot["id"],
        "provider_id": test_provider["id"],
        "service_description": "Test appointment"
    }
    
    client.post(
        "/api/appointments/",
        json=appointment_data,
        headers={"Authorization": f"Bearer {auth_token_user}"}
    )
    
    # Get appointments
    response = client.get(
        "/api/appointments/",
        headers={"Authorization": f"Bearer {auth_token_user}"}
    )
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) > 0


def test_cancel_appointment(client, test_user, test_provider, auth_token_user, test_time_slot):
    """Test cancelling an appointment"""
    # Create an appointment
    appointment_data = {
        "time_slot_id": test_time_slot["id"],
        "provider_id": test_provider["id"],
        "service_description": "Test appointment"
    }
    
    response = client.post(
        "/api/appointments/",
        json=appointment_data,
        headers={"Authorization": f"Bearer {auth_token_user}"}
    )
    appointment_id = response.json()["id"]
    
    # Cancel the appointment
    response = client.delete(
        f"/api/appointments/{appointment_id}",
        headers={"Authorization": f"Bearer {auth_token_user}"}
    )
    
    assert response.status_code == status.HTTP_204_NO_CONTENT


def test_update_appointment(client, test_user, test_provider, auth_token_user, test_time_slot):
    """Test updating an appointment"""
    # Create an appointment
    appointment_data = {
        "time_slot_id": test_time_slot["id"],
        "provider_id": test_provider["id"],
        "service_description": "Original description"
    }
    
    response = client.post(
        "/api/appointments/",
        json=appointment_data,
        headers={"Authorization": f"Bearer {auth_token_user}"}
    )
    appointment_id = response.json()["id"]
    
    # Update the appointment
    update_data = {
        "service_description": "Updated description"
    }
    
    response = client.patch(
        f"/api/appointments/{appointment_id}",
        json=update_data,
        headers={"Authorization": f"Bearer {auth_token_user}"}
    )
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["service_description"] == "Updated description"


def test_appointment_conflict_detection(client, test_user, test_provider, auth_token_user, test_time_slot):
    """Test that conflict detection prevents double booking"""
    appointment_data = {
        "time_slot_id": test_time_slot["id"],
        "provider_id": test_provider["id"],
        "service_description": "Test appointment"
    }
    
    # First booking should succeed
    response1 = client.post(
        "/api/appointments/",
        json=appointment_data,
        headers={"Authorization": f"Bearer {auth_token_user}"}
    )
    assert response1.status_code == status.HTTP_201_CREATED
    
    # Second booking for same slot should fail
    response2 = client.post(
        "/api/appointments/",
        json=appointment_data,
        headers={"Authorization": f"Bearer {auth_token_user}"}
    )
    assert response2.status_code == status.HTTP_409_CONFLICT
