import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.database import Base, get_db

# Test database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db_session():
    """Create a fresh database for each test"""
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db_session):
    """Create a test client"""
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def test_user(client):
    """Create a test user"""
    user_data = {
        "username": "testuser",
        "email": "test@example.com",
        "password": "testpass123",
        "is_provider": False
    }
    response = client.post("/api/auth/signup", json=user_data)
    return response.json()


@pytest.fixture
def test_provider(client):
    """Create a test provider"""
    provider_data = {
        "username": "testprovider",
        "email": "provider@example.com",
        "password": "testpass123",
        "is_provider": True
    }
    response = client.post("/api/auth/signup", json=provider_data)
    return response.json()


@pytest.fixture
def auth_token_user(client, test_user):
    """Get authentication token for test user"""
    response = client.post(
        "/api/auth/login",
        data={"username": "testuser", "password": "testpass123"}
    )
    return response.json()["access_token"]


@pytest.fixture
def auth_token_provider(client, test_provider):
    """Get authentication token for test provider"""
    response = client.post(
        "/api/auth/login",
        data={"username": "testprovider", "password": "testpass123"}
    )
    return response.json()["access_token"]
