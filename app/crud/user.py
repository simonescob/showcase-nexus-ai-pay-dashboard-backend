from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from app.models.user import User, Task
from app.schemas.user import UserCreate, UserUpdate, TaskCreate, TaskUpdate
from app.core.security import get_password_hash, verify_password
from typing import List, Optional
from uuid import UUID
import random
from datetime import datetime, timedelta
from loguru import logger


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    """Get a user by email."""
    return db.query(User).filter(User.email == email).first()


def get_user_by_id(db: Session, user_id: UUID) -> Optional[User]:
    """Get a user by ID."""
    return db.query(User).filter(User.id == user_id).first()


def create_user(db: Session, user: UserCreate) -> User:
    """Create a new user."""
    hashed_password = get_password_hash(user.password)
    db_user = User(
        email=user.email,
        hashed_password=hashed_password,
        first_name=user.first_name,
        last_name=user.last_name,
        subscription_tier="free"  # Default to free tier
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def update_user(db: Session, user_id: UUID, user_update: UserUpdate) -> Optional[User]:
    """Update user profile."""
    db_user = db.query(User).filter(User.id == user_id).first()
    if db_user:
        if user_update.first_name is not None:
            db_user.first_name = user_update.first_name
        if user_update.last_name is not None:
            db_user.last_name = user_update.last_name
        db.commit()
        db.refresh(db_user)
    return db_user


def update_user_subscription(db: Session, user_id: UUID, subscription_tier: str) -> Optional[User]:
    """Update user subscription tier."""
    db_user = db.query(User).filter(User.id == user_id).first()
    if db_user and subscription_tier in User.VALID_TIERS:
        db_user.subscription_tier = subscription_tier
        db.commit()
        db.refresh(db_user)
    return db_user


def update_user_stripe_customer_id(db: Session, user_id: UUID, stripe_customer_id: str) -> Optional[User]:
    """Update user's Stripe customer ID."""
    db_user = db.query(User).filter(User.id == user_id).first()
    if db_user:
        db_user.stripe_customer_id = stripe_customer_id
        db.commit()
        db.refresh(db_user)
    return db_user


def get_user_tasks(
    db: Session,
    user_id: UUID,
    skip: int = 0,
    limit: int = 10,
    completed: Optional[bool] = None
) -> List[Task]:
    """Get user's tasks with pagination and optional filtering."""
    logger.info(f"DEBUG: get_user_tasks called for user {user_id}, querying database")
    query = db.query(Task).filter(Task.user_id == user_id)
    if completed is not None:
        query = query.filter(Task.completed == completed)
    tasks = query.offset(skip).limit(limit).all()
    logger.info(f"DEBUG: Found {len(tasks)} tasks in database for user {user_id}")
    return tasks


def create_task(db: Session, user_id: UUID, task: TaskCreate) -> Task:
    """Create a new task for a user."""
    logger.info(f"DEBUG: create_task called for user {user_id}, title: {task.title}, saving to database")
    db_task = Task(
        user_id=user_id,
        title=task.title,
        description=task.description,
        completed=task.completed
    )
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    logger.info(f"DEBUG: Task created in database with id {db_task.id}")
    return db_task


def get_task(db: Session, task_id: UUID, user_id: UUID) -> Optional[Task]:
    """Get a specific task by ID for a user."""
    logger.info(f"DEBUG: get_task called for task {task_id}, user {user_id}")
    return db.query(Task).filter(Task.id == task_id, Task.user_id == user_id).first()


def update_task(db: Session, task_id: UUID, user_id: UUID, task_update: TaskUpdate) -> Optional[Task]:
    """Update a task."""
    logger.info(f"DEBUG: update_task called for task {task_id}, user {user_id}")
    db_task = db.query(Task).filter(Task.id == task_id, Task.user_id == user_id).first()
    if db_task:
        if task_update.title is not None:
            db_task.title = task_update.title
        if task_update.description is not None:
            db_task.description = task_update.description
        if task_update.completed is not None:
            db_task.completed = task_update.completed
        db.commit()
        db.refresh(db_task)
        logger.info(f"DEBUG: Task {task_id} updated in database")
    return db_task


def delete_task(db: Session, task_id: UUID, user_id: UUID) -> bool:
    """Delete a task."""
    logger.info(f"DEBUG: delete_task called for task {task_id}, user {user_id}")
    db_task = db.query(Task).filter(Task.id == task_id, Task.user_id == user_id).first()
    if db_task:
        db.delete(db_task)
        db.commit()
        logger.info(f"DEBUG: Task {task_id} deleted from database")
        return True
    return False


def get_user_task_count(db: Session, user_id: UUID) -> int:
    """Get the total count of tasks for a user."""
    return db.query(Task).filter(Task.user_id == user_id).count()


def get_user_completed_tasks_count(db: Session, user_id: UUID) -> int:
    """Get the count of completed tasks for a user."""
    count = db.query(Task).filter(Task.user_id == user_id, Task.completed == True).count()
    logger.info(f"DEBUG: Completed tasks count for user {user_id}: {count}")
    return count


def get_user_pending_tasks_count(db: Session, user_id: UUID) -> int:
    """Get the count of pending tasks for a user."""
    count = db.query(Task).filter(Task.user_id == user_id, Task.completed == False).count()
    logger.info(f"DEBUG: Pending tasks count for user {user_id}: {count}")
    return count


def get_user_task_trend(db: Session, user_id: UUID) -> List[dict]:
    """Get task trend data for analytics (last 7 days)."""
    logger.info(f"DEBUG: Generating trend data for user {user_id}")
    trend_data = []
    for i in range(7):
        date = datetime.now() - timedelta(days=i)
        date_str = date.strftime("%Y-%m-%d")
        # Count completed tasks created on this date
        completed_count = db.query(Task).filter(
            Task.user_id == user_id,
            Task.completed == True,
            func.date(Task.created_at) == date_str
        ).count()
        # Count pending tasks created on this date
        pending_count = db.query(Task).filter(
            Task.user_id == user_id,
            Task.completed == False,
            func.date(Task.created_at) == date_str
        ).count()
        trend_data.append({
            "date": date_str,
            "completed": completed_count,
            "pending": pending_count
        })
    logger.info(f"DEBUG: Trend data generated: {trend_data}")
    return trend_data


def seed_demo_tasks(db: Session, user_id: UUID) -> None:
    """Seed demo tasks for a user if they don't have any."""
    existing_count = get_user_task_count(db, user_id)
    if existing_count == 0:
        # Create 5-10 demo tasks with dates spread over the last 7 days
        num_tasks = random.randint(5, 10)
        demo_tasks = []
        for i in range(num_tasks):
            # Spread tasks over last 7 days
            days_ago = random.randint(0, 6)
            created_at = datetime.now() - timedelta(days=days_ago)
            task = Task(
                user_id=user_id,
                title=f"Demo Task {i+1}",
                description=f"Description for demo task {i+1}",
                completed=i % 3 == 0,
                created_at=created_at
            )
            demo_tasks.append(task)

        for task in demo_tasks:
            db.add(task)
        db.commit()