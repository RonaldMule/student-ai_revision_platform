-- Mastery Tracking System Migration (Fixed SQL Syntax)
-- This migration creates the complete mastery tracking system

-- Create topics table
CREATE TABLE IF NOT EXISTS topics (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL UNIQUE,
    subject VARCHAR(100) NOT NULL,
    level VARCHAR(50) NOT NULL DEFAULT 'O-Level',
    description TEXT,
    difficulty INTEGER NOT NULL DEFAULT 5 CHECK (difficulty BETWEEN 1 AND 10),
    estimated_time_minutes INTEGER DEFAULT 30,
    prerequisites_jsonb JSONB DEFAULT '[]',
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Create student_topic_progress table
CREATE TABLE IF NOT EXISTS student_topic_progress (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL,
    topic_id INTEGER NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
    status VARCHAR(20) NOT NULL DEFAULT 'NOT_STARTED' 
        CHECK (status IN ('NOT_STARTED', 'IN_PROGRESS', 'MASTERED', 'STRUGGLING')),
    current_score_avg DECIMAL(5,2) DEFAULT 0.0,
    attempts_count INTEGER DEFAULT 0,
    mastery_achieved_at TIMESTAMP NULL,
    last_attempt_at TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(student_id, topic_id)
);

-- Create content_topics linking table
CREATE TABLE IF NOT EXISTS content_topics (
    id SERIAL PRIMARY KEY,
    content_id INTEGER NOT NULL,
    topic_id INTEGER NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
    relevance_score DECIMAL(3,2) DEFAULT 1.0 CHECK (relevance_score BETWEEN 0 AND 1),
    created_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(content_id, topic_id)
);

-- Create quiz_attempts table
CREATE TABLE IF NOT EXISTS quiz_attempts (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL,
    topic_id INTEGER NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
    quiz_id INTEGER,
    score_percentage DECIMAL(5,2) NOT NULL CHECK (score_percentage BETWEEN 0 AND 100),
    total_questions INTEGER NOT NULL,
    correct_answers INTEGER NOT NULL,
    time_taken_seconds INTEGER,
    completed_at TIMESTAMP DEFAULT NOW(),
    created_at TIMESTAMP DEFAULT NOW()
);

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_student_topic_progress_student_id ON student_topic_progress(student_id);
CREATE INDEX IF NOT EXISTS idx_student_topic_progress_topic_id ON student_topic_progress(topic_id);
CREATE INDEX IF NOT EXISTS idx_content_topics_content_id ON content_topics(content_id);
CREATE INDEX IF NOT EXISTS idx_content_topics_topic_id ON content_topics(topic_id);
CREATE INDEX IF NOT EXISTS idx_quiz_attempts_student_topic ON quiz_attempts(student_id, topic_id);
CREATE INDEX IF NOT EXISTS idx_quiz_attempts_completed_at ON quiz_attempts(completed_at);

-- Insert sample topics
INSERT INTO topics (name, subject, level, description, difficulty, estimated_time_minutes) VALUES
-- Mathematics
('Algebra Basics', 'Mathematics', 'O-Level', 'Introduction to algebraic expressions and equations', 4, 45),
('Quadratic Equations', 'Mathematics', 'O-Level', 'Solving quadratic equations using various methods', 6, 60),
('Geometry Fundamentals', 'Mathematics', 'O-Level', 'Basic geometric shapes and properties', 3, 40),
('Trigonometry', 'Mathematics', 'O-Level', 'Basic trigonometric ratios and applications', 7, 50),

-- Biology
('Cell Structure', 'Biology', 'O-Level', 'Structure and function of plant and animal cells', 4, 35),
('Photosynthesis', 'Biology', 'O-Level', 'Process of photosynthesis in plants', 5, 40),
('Human Digestive System', 'Biology', 'O-Level', 'Structure and function of digestive organs', 5, 45),
('Genetics Basics', 'Biology', 'O-Level', 'Introduction to heredity and genetic principles', 6, 50),

-- Physics
('Motion and Forces', 'Physics', 'O-Level', 'Newton''s laws and basic mechanics', 5, 40),
('Electricity Basics', 'Physics', 'O-Level', 'Current, voltage, and resistance', 6, 45),
('Light and Optics', 'Physics', 'O-Level', 'Reflection, refraction, and lenses', 5, 35),

-- Chemistry
('Atomic Structure', 'Chemistry', 'O-Level', 'Structure of atoms and electron configuration', 6, 40),
('Chemical Bonding', 'Chemistry', 'O-Level', 'Ionic and covalent bonds', 7, 50),
('Acids and Bases', 'Chemistry', 'O-Level', 'Properties and reactions of acids and bases', 5, 35)
ON CONFLICT (name) DO NOTHING;

-- Set up prerequisites (some topics depend on others)
UPDATE topics SET prerequisites_jsonb = '[1]' WHERE name = 'Quadratic Equations'; -- Requires Algebra Basics
UPDATE topics SET prerequisites_jsonb = '[5]' WHERE name = 'Photosynthesis'; -- Requires Cell Structure
UPDATE topics SET prerequisites_jsonb = '[12]' WHERE name = 'Chemical Bonding'; -- Requires Atomic Structure

-- Insert sample student progress data
INSERT INTO student_topic_progress (student_id, topic_id, status, current_score_avg, attempts_count, last_attempt_at) VALUES
(1, 1, 'MASTERED', 85.5, 3, NOW() - INTERVAL '2 days'),
(1, 2, 'IN_PROGRESS', 72.0, 2, NOW() - INTERVAL '1 day'),
(1, 5, 'STRUGGLING', 45.0, 4, NOW() - INTERVAL '3 hours'),
(2, 1, 'IN_PROGRESS', 68.0, 2, NOW() - INTERVAL '1 day'),
(2, 3, 'MASTERED', 88.0, 2, NOW() - INTERVAL '5 days')
ON CONFLICT (student_id, topic_id) DO NOTHING;

-- Insert sample quiz attempts
INSERT INTO quiz_attempts (student_id, topic_id, quiz_id, score_percentage, total_questions, correct_answers, time_taken_seconds, completed_at) VALUES
(1, 1, 1, 80.0, 10, 8, 600, NOW() - INTERVAL '3 days'),
(1, 1, 1, 85.0, 10, 8, 550, NOW() - INTERVAL '2 days'),
(1, 1, 1, 90.0, 10, 9, 480, NOW() - INTERVAL '2 days'),
(1, 2, 2, 70.0, 10, 7, 720, NOW() - INTERVAL '2 days'),
(1, 2, 2, 74.0, 10, 7, 680, NOW() - INTERVAL '1 day'),
(1, 5, 3, 40.0, 10, 4, 800, NOW() - INTERVAL '1 week'),
(1, 5, 3, 45.0, 10, 4, 750, NOW() - INTERVAL '5 days'),
(1, 5, 3, 50.0, 10, 5, 720, NOW() - INTERVAL '3 days'),
(1, 5, 3, 45.0, 10, 4, 780, NOW() - INTERVAL '3 hours'),
(2, 1, 1, 65.0, 10, 6, 650, NOW() - INTERVAL '2 days'),
(2, 1, 1, 71.0, 10, 7, 620, NOW() - INTERVAL '1 day'),
(2, 3, 4, 85.0, 10, 8, 500, NOW() - INTERVAL '6 days'),
(2, 3, 4, 91.0, 10, 9, 450, NOW() - INTERVAL '5 days');

-- Create a simple trigger function using basic SQL
CREATE OR REPLACE FUNCTION update_student_mastery_status()
RETURNS TRIGGER AS 
'
BEGIN
    INSERT INTO student_topic_progress (student_id, topic_id, status, current_score_avg, attempts_count, last_attempt_at)
    VALUES (
        NEW.student_id,
        NEW.topic_id,
        CASE 
            WHEN NEW.score_percentage >= 80 THEN ''MASTERED''
            WHEN NEW.score_percentage < 60 THEN ''STRUGGLING''
            ELSE ''IN_PROGRESS''
        END,
        NEW.score_percentage,
        1,
        NEW.completed_at
    )
    ON CONFLICT (student_id, topic_id) DO UPDATE SET
        current_score_avg = (
            SELECT AVG(score_percentage) 
            FROM quiz_attempts 
            WHERE student_id = NEW.student_id AND topic_id = NEW.topic_id
        ),
        attempts_count = student_topic_progress.attempts_count + 1,
        last_attempt_at = NEW.completed_at,
        status = CASE 
            WHEN (
                SELECT AVG(score_percentage) 
                FROM quiz_attempts 
                WHERE student_id = NEW.student_id AND topic_id = NEW.topic_id
            ) >= 80 THEN ''MASTERED''
            WHEN (
                SELECT AVG(score_percentage) 
                FROM quiz_attempts 
                WHERE student_id = NEW.student_id AND topic_id = NEW.topic_id
            ) < 60 AND student_topic_progress.attempts_count >= 3 THEN ''STRUGGLING''
            ELSE ''IN_PROGRESS''
        END,
        mastery_achieved_at = CASE 
            WHEN (
                SELECT AVG(score_percentage) 
                FROM quiz_attempts 
                WHERE student_id = NEW.student_id AND topic_id = NEW.topic_id
            ) >= 80 AND student_topic_progress.mastery_achieved_at IS NULL 
            THEN NEW.completed_at
            ELSE student_topic_progress.mastery_achieved_at
        END,
        updated_at = NOW();
    
    RETURN NEW;
END;
' LANGUAGE plpgsql;

-- Create trigger to automatically update mastery status after quiz attempts
DROP TRIGGER IF EXISTS trigger_update_mastery_status ON quiz_attempts;
CREATE TRIGGER trigger_update_mastery_status
    AFTER INSERT ON quiz_attempts
    FOR EACH ROW
    EXECUTE FUNCTION update_student_mastery_status();
