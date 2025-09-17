# Role-Based Access Control Implementation

This document outlines the implementation of role-based access control (RBAC) in the AI Revision Platform.

## Overview

The platform now supports three user roles:
- **Student**: Default role for learners using the platform
- **Teacher**: Role for educators who can manage content and view student progress
- **Admin**: Role with full system access

## Database Schema

The `users` table has been updated with a `role` column that stores the user's role:

```sql
ALTER TABLE users ADD COLUMN IF NOT EXISTS role VARCHAR(20) NOT NULL DEFAULT 'student';
```

A check constraint ensures that only valid roles can be assigned:

```sql
ALTER TABLE users ADD CONSTRAINT check_user_role 
    CHECK (role IN ('student', 'teacher', 'admin'));
```

## Backend Implementation

### User Model

The SQLAlchemy User model includes a role column using an Enum type:

```python
class UserRole(str, Enum):
    STUDENT = "student"
    TEACHER = "teacher"
    ADMIN = "admin"

class User(Base):
    # ...existing fields
    role = Column(String, default=UserRole.STUDENT)
```

### JWT Token

The user's role is included in the JWT token payload during authentication:

```python
def create_access_token(subject: Union[str, Any], role: str, expires_delta: timedelta = None) -> str:
    # ...
    to_encode = {"exp": expire, "sub": str(subject), "role": role}
    # ...
```

### API Endpoint Protection

A dependency function `get_current_user_with_roles` checks if the current user has the required role(s) to access an endpoint:

```python
def get_current_user_with_roles(
    required_roles: Union[List[UserRole], UserRole],
    current_user: models.User = Depends(get_current_active_user),
) -> models.User:
    if isinstance(required_roles, UserRole):
        required_roles = [required_roles]
        
    if current_user.role not in required_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"User with role '{current_user.role}' doesn't have permission to access this resource"
        )
    return current_user
```

Example usage in an endpoint:

```python
@router.get("/", response_model=List[schemas.User])
def read_users(
    db: Session = Depends(deps.get_db),
    current_user: models.User = Depends(
        lambda: deps.get_current_user_with_roles(
            required_roles=[UserRole.TEACHER, UserRole.ADMIN]
        )
    ),
):
    # Only teachers and admins can access this endpoint
    # ...
```

## Frontend Implementation

### User Type

The User interface includes the role property:

```typescript
export type UserRole = 'student' | 'teacher' | 'admin';

export interface User {
  id: string;
  username: string;
  email: string;
  role: UserRole;
  // ...
}
```

### Registration Form

The registration form includes a role selection dropdown:

```tsx
<FormControl fullWidth margin="normal" required>
  <InputLabel id="role-select-label">Role</InputLabel>
  <Select
    labelId="role-select-label"
    id="role-select"
    value={role}
    label="Role"
    onChange={(e) => setRole(e.target.value)}
  >
    <MenuItem value="student">Student</MenuItem>
    <MenuItem value="teacher">Teacher</MenuItem>
  </Select>
  <FormHelperText>Select your role in the platform</FormHelperText>
</FormControl>
```

## Migration

A migration script has been created to add the role column to the users table:

```sql
-- Add role column to users table
ALTER TABLE users ADD COLUMN IF NOT EXISTS role VARCHAR(20) NOT NULL DEFAULT 'student';

-- Create enum type for role (if using PostgreSQL)
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'user_role') THEN
        CREATE TYPE user_role AS ENUM ('student', 'teacher', 'admin');
    END IF;
EXCEPTION
    WHEN duplicate_object THEN NULL;
END$$;

-- Update existing users to have the student role by default
UPDATE users SET role = 'student' WHERE role IS NULL;

-- Add check constraint to ensure role is one of the allowed values
ALTER TABLE users ADD CONSTRAINT check_user_role 
    CHECK (role IN ('student', 'teacher', 'admin'));
```

## Usage Guidelines

1. **Protecting API Endpoints**:
   ```python
   @router.get("/endpoint")
   def protected_endpoint(
       current_user: models.User = Depends(
           lambda: deps.get_current_user_with_roles(
               required_roles=[UserRole.TEACHER, UserRole.ADMIN]
           )
       ),
   ):
       # Only accessible to teachers and admins
   ```

2. **Role-Based UI Elements**:
   ```tsx
   {user.role === 'teacher' && (
     <Button>Teacher-only action</Button>
   )}
   ```

3. **Role-Based Redirects**:
   ```tsx
   useEffect(() => {
     if (user && user.role === 'student') {
       navigate('/student-dashboard');
     } else if (user && user.role === 'teacher') {
       navigate('/teacher-dashboard');
     }
   }, [user]);
   ```
