-- ============================================================
-- SALESINTELLIGENCEPLATFORM - PostgreSQL schema
-- FastAPI + Angular canonical schema
-- ============================================================

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ============================================================
-- CLEAN RESET
-- ============================================================

DROP TABLE IF EXISTS follow_up CASCADE;
DROP TABLE IF EXISTS email_tag CASCADE;
DROP TABLE IF EXISTS email_attachment CASCADE;
DROP TABLE IF EXISTS email CASCADE;
DROP TABLE IF EXISTS document CASCADE;
DROP TABLE IF EXISTS lead_interests CASCADE;
DROP TABLE IF EXISTS lead_interactions CASCADE;
DROP TABLE IF EXISTS conversation_summaries CASCADE;
DROP TABLE IF EXISTS messages CASCADE;
DROP TABLE IF EXISTS sessions CASCADE;
DROP TABLE IF EXISTS conversations CASCADE;
DROP TABLE IF EXISTS leads CASCADE;
DROP TABLE IF EXISTS users CASCADE;

DROP TYPE IF EXISTS sender_role_enum CASCADE;
DROP TYPE IF EXISTS interest_level CASCADE;
DROP TYPE IF EXISTS conversation_status CASCADE;
DROP TYPE IF EXISTS lead_status CASCADE;

DROP FUNCTION IF EXISTS update_updated_at_column CASCADE;

-- ============================================================
-- ENUMS
-- ============================================================

CREATE TYPE lead_status AS ENUM (
    'new',
    'in_progress',
    'hot',
    'converted',
    'finalized',
    'lost'
);

CREATE TYPE conversation_status AS ENUM (
    'active',
    'closed',
    'abandoned'
);

CREATE TYPE interest_level AS ENUM (
    'low',
    'medium',
    'high'
);

CREATE TYPE sender_role_enum AS ENUM (
    'user',
    'chatbot'
);

-- ============================================================
-- UPDATED_AT
-- ============================================================

CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- ============================================================
-- USERS
-- ============================================================

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255),
    surname VARCHAR(255),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    phone VARCHAR(20),
    role VARCHAR(50) DEFAULT 'readonly',
    avatar_url VARCHAR(500),
    active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_role ON users(role);

CREATE TRIGGER trg_users_updated_at
BEFORE UPDATE ON users
FOR EACH ROW
EXECUTE FUNCTION update_updated_at_column();

-- ============================================================
-- LEADS
-- ============================================================

CREATE TABLE leads (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255),
    surname VARCHAR(255),
    email VARCHAR(255),
    phone VARCHAR(20),
    city VARCHAR(255),
    status lead_status DEFAULT 'new',
    gdpr_consent BOOLEAN DEFAULT FALSE,
    assigned_to UUID REFERENCES users(id),
    source VARCHAR(50),
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_leads_email ON leads(email);
CREATE INDEX idx_leads_status ON leads(status);
CREATE INDEX idx_leads_assigned_to ON leads(assigned_to);

CREATE TRIGGER trg_leads_updated_at
BEFORE UPDATE ON leads
FOR EACH ROW
EXECUTE FUNCTION update_updated_at_column();

-- ============================================================
-- CONVERSATIONS
-- ============================================================

CREATE TABLE conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lead_id UUID REFERENCES leads(id) ON DELETE SET NULL,
    channel VARCHAR(50),
    assigned_to UUID REFERENCES users(id),
    priority VARCHAR(20),
    status conversation_status DEFAULT 'active',
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ended_at TIMESTAMP,
    metadata JSONB
);

CREATE INDEX idx_conversations_lead_id ON conversations(lead_id);
CREATE INDEX idx_conversations_assigned_to ON conversations(assigned_to);

-- ============================================================
-- SESSIONS
-- ============================================================

CREATE TABLE sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lead_id UUID REFERENCES leads(id) ON DELETE SET NULL,
    conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE,
    raw_data JSONB
);

CREATE INDEX idx_sessions_lead_id ON sessions(lead_id);
CREATE INDEX idx_sessions_conversation_id ON sessions(conversation_id);

-- ============================================================
-- MESSAGES
-- ============================================================

CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
    sender_role sender_role_enum,
    content TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_messages_conversation_id ON messages(conversation_id);

-- ============================================================
-- CONVERSATION SUMMARIES
-- ============================================================

CREATE TABLE conversation_summaries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
    summary TEXT,
    interest_level interest_level,
    score INT,
    intention VARCHAR(100),
    urgency VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- LEAD INTERACTIONS
-- ============================================================

CREATE TABLE lead_interactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lead_id UUID REFERENCES leads(id) ON DELETE CASCADE,
    session_id UUID REFERENCES sessions(id) ON DELETE SET NULL,
    conversation_id UUID REFERENCES conversations(id) ON DELETE SET NULL,
    performed_by UUID REFERENCES users(id),
    event_type VARCHAR(100),
    description TEXT,
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_lead_interactions_lead_id ON lead_interactions(lead_id);

-- ============================================================
-- LEAD INTERESTS
-- ============================================================

CREATE TABLE lead_interests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lead_id UUID REFERENCES leads(id) ON DELETE CASCADE,
    interest VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_lead_interests_lead_id ON lead_interests(lead_id);

-- ============================================================
-- EMAIL
-- ============================================================

CREATE TABLE email (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lead_id UUID REFERENCES leads(id),
    from_address VARCHAR(255),
    to_address VARCHAR(255),
    cc_address VARCHAR(255),
    subject VARCHAR(500),
    body TEXT,
    folder VARCHAR(255) DEFAULT 'inbox',
    status VARCHAR(50) DEFAULT 'sent',
    is_shared BOOLEAN DEFAULT FALSE,
    is_archived BOOLEAN DEFAULT FALSE,
    is_starred BOOLEAN DEFAULT FALSE,
    read_at TIMESTAMP,
    sent_by VARCHAR(255),
    created_by VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_email_lead_id ON email(lead_id);
CREATE INDEX idx_email_folder ON email(folder);

CREATE TABLE email_attachment (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email_id UUID NOT NULL REFERENCES email(id) ON DELETE CASCADE,
    file_name VARCHAR(255) NOT NULL,
    file_type VARCHAR(50),
    file_size BIGINT,
    file_url TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE email_tag (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email_id UUID NOT NULL REFERENCES email(id) ON DELETE CASCADE,
    tag_name VARCHAR(100) NOT NULL
);

CREATE INDEX idx_email_tag_email_id ON email_tag(email_id);

-- ============================================================
-- DOCUMENTS
-- ============================================================

CREATE TABLE document (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lead_id UUID REFERENCES leads(id) ON DELETE CASCADE,
    parent_document_id UUID REFERENCES document(id) ON DELETE CASCADE,
    uploaded_by UUID REFERENCES users(id),
    name VARCHAR(255) NOT NULL,
    file_url TEXT,
    mime_type VARCHAR(100),
    file_size BIGINT,
    is_folder BOOLEAN DEFAULT FALSE,
    is_shared BOOLEAN DEFAULT FALSE,
    is_archived BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_document_parent ON document(parent_document_id);

-- ============================================================
-- FOLLOW UP
-- ============================================================

CREATE TABLE follow_up (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lead_id UUID NOT NULL REFERENCES leads(id),
    assigned_to UUID REFERENCES users(id),
    type VARCHAR(50),
    title VARCHAR(255),
    description TEXT,
    scheduled_at TIMESTAMP NOT NULL,
    completed_at TIMESTAMP,
    status VARCHAR(20) DEFAULT 'pending',
    priority VARCHAR(20) DEFAULT 'normal',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_follow_up_lead_id ON follow_up(lead_id);
CREATE INDEX idx_follow_up_assigned_to ON follow_up(assigned_to);
CREATE INDEX idx_follow_up_scheduled_at ON follow_up(scheduled_at);

ALTER TABLE leads
ADD COLUMN IF NOT EXISTS birth_date DATE,
ADD COLUMN IF NOT EXISTS address VARCHAR(255),
ADD COLUMN IF NOT EXISTS postal_code VARCHAR(20),
ADD COLUMN IF NOT EXISTS identity_document VARCHAR(50),
ADD COLUMN IF NOT EXISTS country VARCHAR(100);
