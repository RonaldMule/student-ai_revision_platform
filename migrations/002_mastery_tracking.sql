-- Migration 002: Mastery Tracking System
-- This implements the core mastery tracking functionality as outlined in the developer requirements

-- 1. Topics Table - Represents learning topics with prerequisites and difficulty
CREATE TABLE IF NOT EXISTS topics (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL UNIQUE,
    subject VARCHAR(100) NOT NULL,
    class_level VARCHAR(50) NOT NULL,
    description TEXT,
    prerequisites_jsonb JSONB DEFAULT '[]', -- Array of topic_ids that must be mastered first
    difficulty INTEGER CHECK (difficulty >= 1 AND difficulty <= 10) DEFAULT 5,
    estimated_time_to_mastery INTEGER DEFAULT 60, -- minutes
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- 2. Student Topic Progress - Tracks individual student progress on each topic
CREATE TABLE IF NOT EXISTS student_topic_progress (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL, -- References users table (to be created)
    topic_id INTEGER NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
    status VARCHAR(50) NOT NULL DEFAULT 'NOT_STARTED' 
        CHECK (status IN ('NOT_STARTED', 'IN_PROGRESS', 'STRUGGLING', 'MASTERED')),
    current_score_avg DECIMAL(5,2) DEFAULT 0.0 CHECK (current_score_avg >= 0 AND current_score_avg <= 100),
    attempts_count INTEGER DEFAULT 0,
    last_attempt_at TIMESTAMPTZ,
    mastery_achieved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(student_id, topic_id) -- One progress record per student per topic
);

-- 3. Content Topics - Links content (documents/chunks) to topics for relevance
CREATE TABLE IF NOT EXISTS content_topics (
    id SERIAL PRIMARY KEY,
    content_id INTEGER NOT NULL, -- Can reference documents or text_chunks
    content_type VARCHAR(50) NOT NULL CHECK (content_type IN ('document', 'text_chunk')),
    topic_id INTEGER NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
    relevance_score DECIMAL(3,2) DEFAULT 1.0 CHECK (relevance_score >= 0 AND relevance_score <= 1),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(content_id, content_type, topic_id)
);

-- 4. Quiz Attempts - Track student quiz performance for mastery calculation
CREATE TABLE IF NOT EXISTS quiz_attempts (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL,
    topic_id INTEGER NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
    quiz_type VARCHAR(50) DEFAULT 'practice', -- practice, assessment, review
    questions_total INTEGER NOT NULL,
    questions_correct INTEGER NOT NULL,
    score_percentage DECIMAL(5,2) NOT NULL,
    time_spent_minutes INTEGER,
    completed_at TIMESTAMPTZ DEFAULT NOW(),
    metadata JSONB DEFAULT '{}' -- Store quiz details, question IDs, etc.
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_topics_subject_class ON topics(subject, class_level);
CREATE INDEX IF NOT EXISTS idx_student_progress_student_id ON student_topic_progress(student_id);
CREATE INDEX IF NOT EXISTS idx_student_progress_topic_id ON student_topic_progress(topic_id);
CREATE INDEX IF NOT EXISTS idx_student_progress_status ON student_topic_progress(status);
CREATE INDEX IF NOT EXISTS idx_content_topics_topic_id ON content_topics(topic_id);
CREATE INDEX IF NOT EXISTS idx_content_topics_content ON content_topics(content_id, content_type);
CREATE INDEX IF NOT EXISTS idx_quiz_attempts_student_topic ON quiz_attempts(student_id, topic_id);
CREATE INDEX IF NOT EXISTS idx_quiz_attempts_completed_at ON quiz_attempts(completed_at);

-- Sample data for testing (Uganda O-Level subjects)
INSERT INTO topics (name, subject, class_level, description, difficulty, estimated_time_to_mastery) VALUES
-- Mathematics
('Algebra Basics', 'Mathematics', 'O-Level', 'Introduction to algebraic expressions and equations', 3, 45),
('Quadratic Equations', 'Mathematics', 'O-Level', 'Solving quadratic equations using various methods', 6, 90),
('Geometry - Triangles', 'Mathematics', 'O-Level', 'Properties and theorems of triangles', 4, 60),
('Trigonometry', 'Mathematics', 'O-Level', 'Basic trigonometric ratios and applications', 7, 120),

-- Biology
('Cell Structure', 'Biology', 'O-Level', 'Basic cell components and their functions', 4, 75),
('Photosynthesis', 'Biology', 'O-Level', 'Process of photosynthesis in plants', 5, 90),
('Human Digestive System', 'Biology', 'O-Level', 'Structure and function of digestive organs', 5, 85),
('Genetics Basics', 'Biology', 'O-Level', 'Introduction to heredity and genetic principles', 6, 100),

-- Physics
('Motion and Forces', 'Physics', 'O-Level', 'Newton''s laws and basic mechanics', 5, 80),
('Electricity Basics', 'Physics', 'O-Level', 'Current, voltage, and resistance', 6, 95),
('Light and Optics', 'Physics', 'O-Level', 'Reflection, refraction, and lenses', 5, 70),

-- Chemistry
('Atomic Structure', 'Chemistry', 'O-Level', 'Structure of atoms and electron configuration', 6, 85),
('Chemical Bonding', 'Chemistry', 'O-Level', 'Ionic and covalent bonds', 7, 100),
('Acids and Bases', 'Chemistry', 'O-Level', 'Properties and reactions of acids and bases', 5, 75)
ON CONFLICT (name) DO NOTHING;

-- Set up prerequisites (some topics depend on others)
UPDATE topics SET prerequisites_jsonb = '[1]' WHERE name = 'Quadratic Equations'; -- Requires Algebra Basics
UPDATE topics SET prerequisites_jsonb = '[5]' WHERE name = 'Photosynthesis'; -- Requires Cell Structure
UPDATE topics SET prerequisites_jsonb = '[12]' WHERE name = 'Chemical Bonding'; -- Requires Atomic Structure

-- Function to update student progress based on quiz performance
CREATE OR REPLACE FUNCTION update_student_mastery_status()
RETURNS TRIGGER AS $function$
BEGIN
    -- Update student_topic_progress based on the new quiz attempt
    INSERT INTO student_topic_progress (student_id, topic_id, status, current_score_avg, attempts_count, last_attempt_at)
    VALUES (
        NEW.student_id,
        NEW.topic_id,
        CASE 
            WHEN NEW.score_percentage >= 80 THEN 'MASTERED'
            WHEN NEW.score_percentage < 60 THEN 'STRUGGLING'
            ELSE 'IN_PROGRESS'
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
            ) >= 80 THEN 'MASTERED'
            WHEN (
                SELECT AVG(score_percentage) 
                FROM quiz_attempts 
                WHERE student_id = NEW.student_id AND topic_id = NEW.topic_id
            ) < 60 AND student_topic_progress.attempts_count >= 3 THEN 'STRUGGLING'
            ELSE 'IN_PROGRESS'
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
$function$ LANGUAGE plpgsql;

-- Trigger to automatically update mastery status after quiz attempts
CREATE TRIGGER trigger_update_mastery_status
    AFTER INSERT ON quiz_attempts
    FOR EACH ROW
    EXECUTE FUNCTION update_student_mastery_status();

-- Function to get learning recommendations for a student
CREATE OR REPLACE FUNCTION get_student_recommendations(p_student_id INTEGER)
RETURNS TABLE (
    topic_id INTEGER,
    topic_name VARCHAR(255),
    subject VARCHAR(100),
    difficulty INTEGER,
    reason VARCHAR(255),
    priority INTEGER
) AS $$
BEGIN
    RETURN QUERY
    WITH student_progress AS (
        SELECT t.id, t.name, t.subject, t.difficulty, t.prerequisites_jsonb,
               COALESCE(stp.status, 'NOT_STARTED') as status,
               COALESCE(stp.current_score_avg, 0) as score_avg,
               COALESCE(stp.attempts_count, 0) as attempts
        FROM topics t
        LEFT JOIN student_topic_progress stp ON t.id = stp.topic_id AND stp.student_id = p_student_id
    )
    SELECT 
        sp.id,
        sp.name,
        sp.subject,
        sp.difficulty,
        CASE 
            WHEN sp.status = 'STRUGGLING' THEN 'Review struggling topic'
            WHEN sp.status = 'NOT_STARTED' THEN 'Start new topic'
            ELSE 'Continue learning'
        END as reason,
        CASE 
            WHEN sp.status = 'STRUGGLING' THEN 1  -- Highest priority
            WHEN sp.status = 'NOT_STARTED' AND sp.prerequisites_jsonb = '[]' THEN 2
            WHEN sp.status = 'NOT_STARTED' THEN 3
            ELSE 4
        END as priority
    FROM student_progress sp
    WHERE sp.status IN ('STRUGGLING', 'NOT_STARTED', 'IN_PROGRESS')
    ORDER BY priority, sp.difficulty;
END;
$$ LANGUAGE plpgsql;
