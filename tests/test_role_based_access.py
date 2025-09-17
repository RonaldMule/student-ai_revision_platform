import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.db.session import SessionLocal
from app.core.security import create_access_token
from app.schemas.user import UserRole
from app.db import models
from app import crud

client = TestClient(app)

def get_test_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@pytest.fixture
def db():
    return next(get_test_db())

@pytest.fixture
def student_token(db: Session):
    # Create a test student user
    student_user = crud.user.create(
        db=db,
        obj_in={
            "email": "test_student@example.com",
            "password": "testpassword",
            "name": "Test Student",
            "role": UserRole.STUDENT
        }
    )
    return create_access_token(subject=student_user.id, role=student_user.role)

@pytest.fixture
def teacher_token(db: Session):
    # Create a test teacher user
    teacher_user = crud.user.create(
        db=db,
        obj_in={
            "email": "test_teacher@example.com",
            "password": "testpassword",
            "name": "Test Teacher",
            "role": UserRole.TEACHER
        }
    )
    return create_access_token(subject=teacher_user.id, role=teacher_user.role)

@pytest.fixture
def admin_token(db: Session):
    # Create a test admin user
    admin_user = crud.user.create(
        db=db,
        obj_in={
            "email": "test_admin@example.com",
            "password": "testpassword",
            "name": "Test Admin",
            "role": UserRole.ADMIN
        }
    )
    return create_access_token(subject=admin_user.id, role=admin_user.role)

def test_read_users_endpoint_with_student(student_token):
    """Test that students cannot access the users list endpoint."""
    response = client.get(
        "/api/v1/users/",
        headers={"Authorization": f"Bearer {student_token}"}
    )
    assert response.status_code == 403  # Forbidden

def test_read_users_endpoint_with_teacher(teacher_token):
    """Test that teachers can access the users list endpoint."""
    response = client.get(
        "/api/v1/users/",
        headers={"Authorization": f"Bearer {teacher_token}"}
    )
    assert response.status_code == 200  # OK

def test_read_users_endpoint_with_admin(admin_token):
    """Test that admins can access the users list endpoint."""
    response = client.get(
        "/api/v1/users/",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200  # OK

def test_read_students_endpoint_with_student(student_token):
    """Test that students cannot access the students list endpoint."""
    response = client.get(
        "/api/v1/users/students",
        headers={"Authorization": f"Bearer {student_token}"}
    )
    assert response.status_code == 403  # Forbidden

def test_read_students_endpoint_with_teacher(teacher_token):
    """Test that teachers can access the students list endpoint."""
    response = client.get(
        "/api/v1/users/students",
        headers={"Authorization": f"Bearer {teacher_token}"}
    )
    assert response.status_code == 200  # OK

def test_read_students_endpoint_with_admin(admin_token):
    """Test that admins cannot access the students list endpoint (teacher-only)."""
    response = client.get(
        "/api/v1/users/students",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 403  # Forbidden

def test_me_endpoint_with_any_role(student_token, teacher_token, admin_token):
    """Test that all users can access their own user info."""
    # Student
    response = client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {student_token}"}
    )
    assert response.status_code == 200  # OK
    
    # Teacher
    response = client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {teacher_token}"}
    )
    assert response.status_code == 200  # OK
    
    # Admin
    response = client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200  # OK
