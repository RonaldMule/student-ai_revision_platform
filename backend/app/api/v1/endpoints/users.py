from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import crud, schemas
from app.db import models
from app.api import deps
from app.schemas.enums import UserRole
from app.core.security import get_password_hash

router = APIRouter()

@router.post("/", response_model=schemas.User)
def create_user(
    *, 
    db: Session = Depends(deps.get_db),
    user_in: schemas.UserCreate
) -> Any:
    """
    Create new user.
    """
    user = crud.user.get_by_email(db, email=user_in.email)
    if user:
        raise HTTPException(
            status_code=400,
            detail="The user with this username already exists in the system.",
        )
    user = crud.user.create(db, obj_in=user_in)
    return user

@router.get("/me", response_model=schemas.User)
def read_user_me(
    db: Session = Depends(deps.get_db),
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Get current user.
    """
    return current_user


@router.get("/", response_model=List[schemas.User])
def read_users(
    db: Session = Depends(deps.get_db),
    skip: int = 0,
    limit: int = 100,
    current_user: models.User = Depends(
        lambda: deps.get_current_user_with_roles(
            required_roles=[UserRole.TEACHER, UserRole.ADMIN]
        )
    ),
) -> Any:
    """
    Retrieve users. Only accessible to teachers and admins.
    """
    users = crud.user.get_multi(db, skip=skip, limit=limit)
    return users


@router.get("/students", response_model=List[schemas.User])
def read_students(
    db: Session = Depends(deps.get_db),
    skip: int = 0,
    limit: int = 100,
    current_user: models.User = Depends(
        lambda: deps.get_current_user_with_roles(
            required_roles=UserRole.TEACHER
        )
    ),
) -> Any:
    """
    Retrieve student users. Only accessible to teachers.
    """
    # Query users with student role
    users = db.query(models.User).filter(models.User.role == UserRole.STUDENT).offset(skip).limit(limit).all()
    return users


@router.patch("/{user_id}/role", response_model=schemas.User)
def update_user_role(
    *,
    db: Session = Depends(deps.get_db),
    user_id: int,
    role_update: schemas.UserRoleUpdate,
    current_user: models.User = Depends(
        lambda: deps.get_current_user_with_roles(
            required_roles=UserRole.ADMIN
        )
    ),
) -> Any:
    """
    Update a user's role. Only accessible to admins.
    """
    user = crud.user.get(db, id=user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    
    # Prevent changing own role (admin can't demote themselves)
    if user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot change your own role",
        )
    
    # Update the user's role
    user.role = role_update.role
    db.add(user)
    db.commit()
    db.refresh(user)
    
    return user


@router.get("/by-role/{role}", response_model=List[schemas.User])
def get_users_by_role(
    *,
    db: Session = Depends(deps.get_db),
    role: UserRole,
    skip: int = 0,
    limit: int = 100,
    current_user: models.User = Depends(
        lambda: deps.get_current_user_with_roles(
            required_roles=UserRole.ADMIN
        )
    ),
) -> Any:
    """
    Get users by role. Only accessible to admins.
    """
    users = db.query(models.User).filter(models.User.role == role).offset(skip).limit(limit).all()
    return users
