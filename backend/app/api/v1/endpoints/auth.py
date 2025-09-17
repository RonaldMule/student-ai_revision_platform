from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app import crud, schemas
from app.api import deps
from app.core import security
from app.core.config import settings

router = APIRouter()


@router.post("/login/access-token", response_model=schemas.UserLoginResponse)
def login_access_token(
    db: Session = Depends(deps.get_db),
    form_data: OAuth2PasswordRequestForm = Depends(),
) -> dict:
    """
    OAuth2 compatible token login, get an access token for future requests
    """
    user = crud.user.authenticate(
        db, email=form_data.username, password=form_data.password
    )
    if not user:
        raise HTTPException(status_code=400, detail="Incorrect email or password")
    elif not crud.user.is_active(user):
        raise HTTPException(status_code=400, detail="Inactive user")
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    token_data = {
        "sub": str(user.id),
        "role": str(user.role.value)  # Add role to the token
    }

    user_response = schemas.User.model_validate(user)

    return {
        "access_token": security.create_access_token(
            data=token_data, expires_delta=access_token_expires
        ),
        "token_type": "bearer",
        "user": user_response
    }


@router.post("/register", response_model=schemas.UserLoginResponse)
def register_user(
    *,
    db: Session = Depends(deps.get_db),
    user_in: schemas.UserCreate,
) -> dict:
    """
    Register a new user and return an access token.
    """
    # Check if user already exists
    user = crud.user.get_by_email(db, email=user_in.email)
    if user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The user with this email already exists in the system",
        )

    # Create new user
    user = crud.user.create(db, obj_in=user_in)

    # Generate access token
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    token_data = {
        "sub": str(user.id),
        "role": str(user.role.value)
    }

    user_response = schemas.User.model_validate(user)

    return {
        "access_token": security.create_access_token(
            data=token_data, expires_delta=access_token_expires
        ),
        "token_type": "bearer",
        "user": user_response
    }
