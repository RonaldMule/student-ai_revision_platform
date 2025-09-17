-- Student Progress Tracking Schema

-- Users/Students table
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(100) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255),
    role VARCHAR(50) DEFAULT 'student', -- student, teacher, admin
    created_at TIMESTAMPTZ DEFAULT NOW(),
    last_login TIMESTAMPTZ,
    settings JSONB DEFAULT '{}'::jsonb
);

-- Topics/Concepts table (extracted from documents)
CREATE TABLE IF NOT EXISTS topics (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    parent_id INTEGER REFERENCES topics(id) ON DELETE SET NULL,
    document_ids INTEGER[] DEFAULT '{}', -- Array of document IDs where this topic appears
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (name)
);

-- Student-Topic Mastery table
CREATE TABLE IF NOT EXISTS student_topic_mastery (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    topic_id INTEGER REFERENCES topics(id) ON DELETE CASCADE,
    mastery_level FLOAT DEFAULT 0.0, -- 0.0 to 1.0 representing mastery percentage
    confidence_score FLOAT DEFAULT 0.0, -- System's confidence in this mastery assessment
    last_assessed TIMESTAMPTZ DEFAULT NOW(),
    assessment_count INTEGER DEFAULT 0, -- Number of times this topic has been assessed
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (user_id, topic_id)
);

-- Study Sessions table
CREATE TABLE IF NOT EXISTS study_sessions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    start_time TIMESTAMPTZ DEFAULT NOW(),
    end_time TIMESTAMPTZ,
    duration_minutes INTEGER,
    topics_covered INTEGER[], -- Array of topic IDs covered in this session
    documents_accessed INTEGER[], -- Array of document IDs accessed
    session_summary TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Questions table (for assessments and practice)
CREATE TABLE IF NOT EXISTS questions (
    id SERIAL PRIMARY KEY,
    topic_id INTEGER REFERENCES topics(id) ON DELETE SET NULL,
    question_text TEXT NOT NULL,
    question_type VARCHAR(50) NOT NULL, -- multiple_choice, short_answer, essay, etc.
    difficulty_level INTEGER DEFAULT 3, -- 1-5 scale
    options JSONB, -- For multiple choice questions
    correct_answer TEXT, -- For objective questions
    answer_explanation TEXT,
    source_document_id INTEGER REFERENCES documents(id) ON DELETE SET NULL,
    source_chunk_ids INTEGER[], -- Array of chunk IDs this question was generated from
    created_at TIMESTAMPTZ DEFAULT NOW(),
    created_by INTEGER REFERENCES users(id) ON DELETE SET NULL -- NULL if AI-generated
);

-- Student Responses table
CREATE TABLE IF NOT EXISTS student_responses (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    question_id INTEGER REFERENCES questions(id) ON DELETE CASCADE,
    study_session_id INTEGER REFERENCES study_sessions(id) ON DELETE SET NULL,
    response_text TEXT,
    is_correct BOOLEAN,
    confidence_level INTEGER, -- 1-5 scale, student's self-reported confidence
    response_time_seconds INTEGER, -- How long it took to answer
    ai_feedback TEXT, -- Feedback provided by the AI
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (user_id, question_id, study_session_id)
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_student_topic_mastery_user_id ON student_topic_mastery(user_id);
CREATE INDEX IF NOT EXISTS idx_student_topic_mastery_topic_id ON student_topic_mastery(topic_id);
CREATE INDEX IF NOT EXISTS idx_study_sessions_user_id ON study_sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_questions_topic_id ON questions(topic_id);
CREATE INDEX IF NOT EXISTS idx_student_responses_user_id ON student_responses(user_id);
CREATE INDEX IF NOT EXISTS idx_student_responses_question_id ON student_responses(question_id);
