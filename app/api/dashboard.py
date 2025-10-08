from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.schemas.user import Task, TaskCreate, TaskUpdate, AnalyticsResponse
from app.crud.user import (
    get_user_tasks, create_task, get_task, update_task, delete_task,
    get_user_task_count, get_user_completed_tasks_count, 
    get_user_pending_tasks_count, get_user_task_trend, seed_demo_tasks
)
from app.core.security import get_current_user, check_subscription_tier
from app.models.user import User
from typing import List, Optional
from uuid import UUID

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/tasks", response_model=List[Task])
async def get_tasks(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    completed: Optional[bool] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user's tasks with pagination."""
    # Check if user is on free tier and enforce task limits
    if current_user.subscription_tier == "free":
        task_count = get_user_task_count(db, current_user.id)
        if task_count >= 50:  # Free tier limit
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Free tier limit reached. Upgrade to add more tasks."
            )
    
    # Get tasks
    tasks = get_user_tasks(db, current_user.id, skip=skip, limit=limit, completed=completed)
    
    # If no tasks and it's the first fetch, seed with demo tasks
    if not tasks and skip == 0:
        seed_demo_tasks(db, current_user.id)
        tasks = get_user_tasks(db, current_user.id, skip=skip, limit=limit, completed=completed)
    
    return tasks


@router.post("/tasks", response_model=Task)
async def create_new_task(
    task: TaskCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new task for the user."""
    # Check if user is on free tier and enforce task limits
    if current_user.subscription_tier == "free":
        task_count = get_user_task_count(db, current_user.id)
        if task_count >= 50:  # Free tier limit
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Free tier limit reached. Upgrade to add more tasks."
            )
    
    return create_task(db, current_user.id, task)


@router.put("/tasks/{task_id}", response_model=Task)
async def update_existing_task(
    task_id: UUID,
    task_update: TaskUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update a task."""
    # Check if task belongs to user
    existing_task = get_task(db, task_id, current_user.id)
    if not existing_task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    updated_task = update_task(db, task_id, current_user.id, task_update)
    if not updated_task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    return updated_task


@router.delete("/tasks/{task_id}")
async def delete_task_endpoint(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a task."""
    success = delete_task(db, task_id, current_user.id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    return {"message": "Task deleted successfully"}


@router.get("/analytics", response_model=AnalyticsResponse)
async def get_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get analytics data for the dashboard."""
    from loguru import logger

    logger.info(f"DEBUG: Analytics requested for user {current_user.id}, tier: {current_user.subscription_tier}")

    # Check if user has any tasks, if not, seed demo tasks
    total_tasks = get_user_task_count(db, current_user.id)
    if total_tasks == 0:
        logger.info("DEBUG: No tasks found, seeding demo tasks for analytics")
        seed_demo_tasks(db, current_user.id)

    # Get basic analytics
    completed_count = get_user_completed_tasks_count(db, current_user.id)
    pending_count = get_user_pending_tasks_count(db, current_user.id)
    trend_data = get_user_task_trend(db, current_user.id)

    logger.info(f"DEBUG: Analytics data - completed: {completed_count}, pending: {pending_count}, trend_length: {len(trend_data)}")

    # Prepare basic analytics response
    analytics_response = AnalyticsResponse(
        completed=completed_count,
        pending=pending_count,
        trend=trend_data
    )

    # Add advanced analytics for pro/enterprise users
    if check_subscription_tier(current_user, "pro"):
        logger.info("DEBUG: Adding advanced analytics for pro user")
        # Add more detailed analytics for paid users
        analytics_response.advanced_data = {
            "productivity_score": 85,  # Mock data
            "tasks_completed_this_week": 12,
            "tasks_completed_this_month": 45,
            "average_completion_time": "2.5 days",
            "top_productive_day": "Tuesday"
        }
    else:
        logger.info("DEBUG: User is not pro, no advanced analytics")

    logger.info(f"DEBUG: Returning analytics response: {analytics_response.dict()}")

    return analytics_response