# ProdDash Backend - Project Structure & Functionality

## Overview
ProdDash is a production-ready FastAPI backend for a productivity dashboard application. It provides user authentication, subscription management via Stripe, and task management with analytics capabilities. The architecture follows a clean, layered approach with separation of concerns.

## Project Directory Structure

```
proddash-backend/
├── app/                          # Main application package
│   ├── __init__.py              # Package initialization
│   ├── main.py                  # Main application entry point
│   ├── core/                    # Core configuration and utilities
│   │   ├── __init__.py
│   │   ├── config.py            # Application settings and configuration
│   │   └── security.py          # Authentication, authorization, and security utilities
│   ├── models/                  # Database models (SQLAlchemy)
│   │   ├── __init__.py
│   │   └── user.py              # User and Task models
│   ├── schemas/                 # Pydantic schemas (request/response validation)
│   │   ├── __init__.py
│   │   └── user.py              # All Pydantic schemas for API validation
│   ├── crud/                    # Database operations (CRUD operations)
│   │   ├── __init__.py
│   │   └── user.py              # All database operation functions
│   ├── api/                     # API routers (FastAPI routes)
│   │   ├── __init__.py
│   │   ├── auth.py              # Authentication endpoints
│   │   ├── users.py             # User management endpoints
│   │   ├── billing.py           # Subscription and payment endpoints
│   │   └── dashboard.py         # Task management and analytics endpoints
│   └── db/                      # Database session management
│       ├── __init__.py
│       └── session.py           # Database session configuration
├── alembic/                     # Database migration files
│   ├── env.py                   # Alembic environment configuration
│   ├── script.py.mako           # Template for migration scripts
│   └── versions/                # Individual migration files
│       └── 001_initial.py       # Initial migration (users and tasks tables)
├── alembic.ini                  # Alembic configuration file
├── Dockerfile                   # Docker build instructions
├── docker-compose.yml           # Docker Compose configuration
├── requirements.txt             # Python dependencies
├── .env.example                 # Example environment variables
├── Procfile                     # Heroku deployment configuration
├── README.md                    # Main project documentation
├── STRUCTURE.md                 # This file
├── setup.sh                     # Quick setup script
├── test_main.py                 # Test suite
└── LICENSE                      # Project license (if exists)
```

## Module Breakdown & Functionality

### 1. `app/main.py` - Application Entry Point
- **Purpose**: Main FastAPI application instance
- **Functionality**:
  - Initializes the FastAPI app with CORS middleware
  - Includes all API routers
  - Defines health check and root endpoints
  - Configures event handlers (startup/shutdown)
  - Provides entry point for Uvicorn server

### 2. `app/core/` - Core Configuration & Services
- **config.py**: 
  - Manages application settings using Pydantic Settings
  - Handles environment variables and configuration loading
  - Centralized configuration for database, JWT, Stripe, etc.

- **security.py**:
  - Implements password hashing with bcrypt
  - Handles JWT token creation and validation
  - Provides authentication dependency
  - Implements subscription tier checking

### 3. `app/models/` - Database Models
- **user.py**:
  - **User model**: Stores user information (email, password, subscription tier, etc.)
  - **Task model**: Stores task information (title, description, completion status, etc.)
  - Implements SQLAlchemy ORM models with relationships

### 4. `app/schemas/` - Pydantic Schemas
- **user.py**:
  - **User schemas**: UserCreate, UserUpdate, User, Token
  - **Task schemas**: TaskCreate, TaskUpdate, Task
  - **Response schemas**: AnalyticsResponse
  - Provides request/response validation and serialization

### 5. `app/crud/` - Database Operations
- **user.py**:
  - User operations: get_user_by_email, create_user, update_user
  - Task operations: get_user_tasks, create_task, update_task, delete_task
  - Analytics operations: get_user_task_count, get_user_task_trend
  - Seeding operations: seed_demo_tasks
  - All functions work with SQLAlchemy sessions

### 6. `app/api/` - API Routers
- **auth.py**:
  - `/auth/register`: User registration with email validation
  - `/auth/login`: User authentication with JWT token generation
  - `/auth/me`: Get current authenticated user information

- **users.py**:
  - `/users/me`: Get user profile information
  - `/users/me`: Update user profile (full name)

- **billing.py**:
  - `/billing/plans`: Get available subscription plans
  - `/billing/webhook`: Handle Stripe webhook events
  - `/billing/customer-portal`: Create Stripe customer portal session

- **dashboard.py**:
  - `/dashboard/tasks`: Get user tasks with pagination and filtering
  - `/dashboard/tasks`: Create new task (with tier-based limits)
  - `/dashboard/tasks/{id}`: Update task completion status
  - `/dashboard/tasks/{id}`: Delete task
  - `/dashboard/analytics`: Get analytics data (based on subscription tier)

### 7. `app/db/` - Database Session Management
- **session.py**:
  - Configures SQLAlchemy engine and session
  - Provides database session dependency for FastAPI
  - Handles session lifecycle (create/close)

### 8. `alembic/` - Database Migrations
- **env.py**: Connects Alembic to SQLAlchemy models and database
- **versions/001_initial.py**: Initial database schema with users and tasks tables

## Key Architecture Patterns

### 1. Dependency Injection
- Database sessions injected via `Depends(get_db)`
- Current user retrieved via `Depends(get_current_user)`
- Security dependencies for authentication/authorization

### 2. Separation of Concerns
- **Models**: Data structure and persistence (SQLAlchemy)
- **Schemas**: API contracts and validation (Pydantic)
- **CRUD**: Data access logic (SQLAlchemy operations)
- **API**: HTTP routing and request handling (FastAPI)
- **Core**: Shared utilities and configuration

### 3. Security Implementation
- Passwords hashed using bcrypt
- JWT tokens for stateless authentication
- Subscription tier checking for feature access
- Rate limiting with slowapi
- Input validation through Pydantic schemas

### 4. Tier-Based Feature Access
- **Free Tier**: Up to 50 tasks, basic analytics
- **Pro Tier**: Unlimited tasks, advanced analytics
- **Enterprise Tier**: All Pro features plus team management

## Environment Variables & Configuration

The application uses environment variables for configuration:
- `DATABASE_URL`: Database connection string
- `SECRET_KEY`: JWT secret key
- `STRIPE_SECRET_KEY`: Stripe API key
- `STRIPE_WEBHOOK_SECRET`: Stripe webhook verification
- `FRONTEND_URL`: CORS origin for the React frontend

## API Endpoints Summary

### Authentication (`/api/v1/auth`)
- `POST /register` - Create new user account
- `POST /login` - Authenticate and get JWT token
- `GET /me` - Retrieve current user data

### User Management (`/api/v1/users`)
- `GET /me` - Get user profile
- `PUT /me` - Update user profile

### Billing (`/api/v1/billing`)
- `GET /plans` - Get available subscription plans
- `POST /webhook` - Handle Stripe events
- `GET /customer-portal` - Get billing portal session

### Dashboard (`/api/v1/dashboard`)
- `GET /tasks` - Get user tasks with pagination
- `POST /tasks` - Create new task
- `PUT /tasks/{id}` - Update task
- `DELETE /tasks/{id}` - Delete task
- `GET /analytics` - Get analytics data

## Deployment & Containerization

The application is designed for containerized deployment:
- **Dockerfile**: Multi-stage build with security best practices
- **docker-compose.yml**: Services for API and PostgreSQL database
- **Procfile**: Heroku deployment configuration
- Health check endpoint at `/health`

## Testing Approach

- Pytest-based testing framework
- Test client for API endpoint testing
- SQLite database for test isolation
- Example tests for key functionality

## Security Considerations

- JWT tokens with short expiration (30 minutes)
- Rate limiting to prevent abuse
- Input validation through Pydantic schemas
- Password hashing with bcrypt
- Secure connection to database
- Stripe webhook signature verification