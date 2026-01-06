import pytest
from fastapi import status
from datetime import datetime, timedelta


def test_create_time_slot_success(client, test_provider, auth_token_provider):
    """Test creating a time slot as a provider"""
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
    
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["is_available"] == True
    assert "id" in data


def test_create_time_slot_as_client(client, test_user, auth_token_user):
    """Test that clients cannot create time slots"""
    start_time = datetime.utcnow() + timedelta(days=1)
    end_time = start_time + timedelta(hours=1)
    
    slot_data = {
        "start_time": start_time.isoformat(),
        "end_time": end_time.isoformat()
    }
    
    response = client.post(
        "/api/timeslots/",
        json=slot_data,
        headers={"Authorization": f"Bearer {auth_token_user}"}
    )
    
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_create_time_slot_invalid_times(client, test_provider, auth_token_provider):
    """Test creating a time slot with end time before start time"""
    start_time = datetime.utcnow() + timedelta(days=1)
    end_time = start_time - timedelta(hours=1)
    
    slot_data = {
        "start_time": start_time.isoformat(),
        "end_time": end_time.isoformat()
    }
    
    response = client.post(
        "/api/timeslots/",
        json=slot_data,
        headers={"Authorization": f"Bearer {auth_token_provider}"}
    )
    
    assert response.status_code == status.HTTP_400_BAD_REQUEST


def test_create_conflicting_time_slot(client, test_provider, auth_token_provider):
    """Test conflict detection for overlapping time slots"""
    start_time = datetime.utcnow() + timedelta(days=1)
    end_time = start_time + timedelta(hours=2)
    
    # Create first slot
    slot_data = {
        "start_time": start_time.isoformat(),
        "end_time": end_time.isoformat()
    }
    client.post(
        "/api/timeslots/",
        json=slot_data,
        headers={"Authorization": f"Bearer {auth_token_provider}"}
    )
    
    # Try to create overlapping slot
    overlapping_start = start_time + timedelta(hours=1)
    overlapping_end = end_time + timedelta(hours=1)
    
    overlapping_slot = {
        "start_time": overlapping_start.isoformat(),
        "end_time": overlapping_end.isoformat()
    }
    
    response = client.post(
        "/api/timeslots/",
        json=overlapping_slot,
        headers={"Authorization": f"Bearer {auth_token_provider}"}
    )
    
    assert response.status_code == status.HTTP_409_CONFLICT


def test_get_available_time_slots(client, test_provider, auth_token_provider):
    """Test retrieving available time slots"""
    # Create a time slot
    start_time = datetime.utcnow() + timedelta(days=1)
    end_time = start_time + timedelta(hours=1)
    
    slot_data = {
        "start_time": start_time.isoformat(),
        "end_time": end_time.isoformat()
    }
    client.post(
        "/api/timeslots/",
        json=slot_data,
        headers={"Authorization": f"Bearer {auth_token_provider}"}
    )
    
    # Get available slots
    response = client.get("/api/timeslots/?available_only=true")
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) > 0
    assert all(slot["is_available"] for slot in data)


def test_delete_time_slot(client, test_provider, auth_token_provider):
    """Test deleting an available time slot"""
    # Create a time slot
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
    slot_id = response.json()["id"]
    
    # Delete the slot
    response = client.delete(
        f"/api/timeslots/{slot_id}",
        headers={"Authorization": f"Bearer {auth_token_provider}"}
    )
    
    assert response.status_code == status.HTTP_204_NO_CONTENT
