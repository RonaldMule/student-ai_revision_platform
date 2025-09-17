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
