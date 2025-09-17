from typing import Optional
from uuid import UUID
from pydantic import BaseModel, EmailStr

from .enums import UserRole

# Shared properties
class UserBase(BaseModel):
    email: Optional[EmailStr] = None
    is_active: bool = True
    full_name: Optional[str] = None
    role: UserRole = UserRole.STUDENT

# Properties to receive via API on creation
class UserCreate(UserBase):
    email: EmailStr
    password: str

# Properties to receive via API on update
class UserUpdate(UserBase):
    password: Optional[str] = None

class UserInDBBase(UserBase):
    id: Optional[UUID] = None

    model_config = {"from_attributes": True}

# Additional properties to return via API
class User(UserInDBBase):
    is_superuser: bool

    model_config = {"from_attributes": True}

# Additional properties stored in DB
class UserInDB(UserInDBBase):
    hashed_password: str

# Response model for login
class UserLoginResponse(BaseModel):
    access_token: str
    token_type: str
    user: User

# Schema for updating a user's role
class UserRoleUpdate(BaseModel):
    role: UserRole
