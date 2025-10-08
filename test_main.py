import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.db.session import Base
from app.core.config import settings


# Create test database engine
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="module")
def test_client():
    # Create the database tables
    Base.metadata.create_all(bind=engine)
    
    with TestClient(app) as client:
        yield client
    
    # Clean up after tests
    Base.metadata.drop_all(bind=engine)


def test_root_endpoint(test_client):
    """Test the root endpoint."""
    response = test_client.get("/")
    assert response.status_code == 200
    assert "message" in response.json()


def test_health_endpoint(test_client):
    """Test the health endpoint."""
    response = test_client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_register_user(test_client):
    """Test user registration."""
    user_data = {
        "email": "test@example.com",
        "password": "testpassword123",
        "first_name": "Test",
        "last_name": "User"
    }
    response = test_client.post("/api/v1/auth/register", json=user_data)
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == user_data["email"]
    assert "id" in data


def test_login_user(test_client):
    """Test user login."""
    # First register a user
    user_data = {
        "email": "login@example.com",
        "password": "testpassword123",
        "first_name": "Login",
        "last_name": "User"
    }
    test_client.post("/api/v1/auth/register", json=user_data)

    # Then login
    login_data = {
        "email": "login@example.com",
        "password": "testpassword123"
    }
    response = test_client.post("/api/v1/auth/login", data=login_data)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_analytics_endpoint(test_client):
    """Test the analytics endpoint."""
    # First register and login a user
    user_data = {
        "email": "analytics@example.com",
        "password": "testpassword123",
        "first_name": "Analytics",
        "last_name": "User"
    }
    test_client.post("/api/v1/auth/register", json=user_data)

    login_data = {
        "email": "analytics@example.com",
        "password": "testpassword123",
    }
    login_response = test_client.post("/api/v1/auth/login", data=login_data)
    token = login_response.json()["access_token"]

    # Test analytics endpoint
    headers = {"Authorization": f"Bearer {token}"}
    response = test_client.get("/api/v1/dashboard/analytics", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert "completed" in data
    assert "pending" in data
    assert "trend" in data
    assert isinstance(data["trend"], list)
    print("Analytics response:", data)