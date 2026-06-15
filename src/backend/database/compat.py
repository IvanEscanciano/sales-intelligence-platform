from backend.database.conexion import execute_query, fetch_one


def ensure_schema_compatibility():
    """Apply non-destructive fixes needed by the FastAPI/Angular app.

    The current project uses the existing plural PostgreSQL tables
    (users, leads, conversations, messages, ...). These statements only add
    missing columns/tables and never drop user data.
    """

    base = fetch_one(
        """
        SELECT
            to_regclass('public.users') AS users_table,
            to_regclass('public.leads') AS leads_table
        """
    )

    if not base or not base.get("users_table") or not base.get("leads_table"):
        return

    statements = [
        "CREATE EXTENSION IF NOT EXISTS pgcrypto",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS surname VARCHAR(255)",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS phone VARCHAR(20)",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS role VARCHAR(50) DEFAULT 'readonly'",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS avatar_url VARCHAR(500)",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS active BOOLEAN DEFAULT TRUE",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP",
        "ALTER TABLE leads ADD COLUMN IF NOT EXISTS assigned_to UUID",
        "ALTER TABLE leads ADD COLUMN IF NOT EXISTS priority VARCHAR(20) DEFAULT 'normal'",
        "ALTER TABLE leads ADD COLUMN IF NOT EXISTS source VARCHAR(50)",
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1
                FROM pg_type
                WHERE typname = 'lead_status'
            ) THEN
                ALTER TYPE lead_status ADD VALUE IF NOT EXISTS 'finalized';
            END IF;
        END
        $$;
        """,
        """
        CREATE TABLE IF NOT EXISTS lead_interactions (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            lead_id UUID REFERENCES leads(id) ON DELETE CASCADE,
            session_id UUID,
            conversation_id UUID,
            performed_by UUID,
            event_type VARCHAR(100),
            description TEXT,
            metadata JSONB,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS lead_interests (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            lead_id UUID REFERENCES leads(id) ON DELETE CASCADE,
            interest VARCHAR(100),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """,
        "ALTER TABLE lead_interests ADD COLUMN IF NOT EXISTS id UUID",
        "ALTER TABLE lead_interests ALTER COLUMN id SET DEFAULT gen_random_uuid()",
        "ALTER TABLE lead_interests ADD COLUMN IF NOT EXISTS created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP",
        "ALTER TABLE conversations ADD COLUMN IF NOT EXISTS channel VARCHAR(50)",
        "ALTER TABLE conversations ADD COLUMN IF NOT EXISTS assigned_to UUID",
        "ALTER TABLE conversations ADD COLUMN IF NOT EXISTS priority VARCHAR(20)",
        "ALTER TABLE lead_interactions ADD COLUMN IF NOT EXISTS performed_by UUID",
        """
        CREATE TABLE IF NOT EXISTS email (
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
        )
        """,
        "ALTER TABLE email ADD COLUMN IF NOT EXISTS from_address VARCHAR(255)",
        "ALTER TABLE email ADD COLUMN IF NOT EXISTS to_address VARCHAR(255)",
        "ALTER TABLE email ADD COLUMN IF NOT EXISTS cc_address VARCHAR(255)",
        "ALTER TABLE email ADD COLUMN IF NOT EXISTS status VARCHAR(50) DEFAULT 'sent'",
        "ALTER TABLE email ADD COLUMN IF NOT EXISTS is_starred BOOLEAN DEFAULT FALSE",
        "ALTER TABLE email ADD COLUMN IF NOT EXISTS is_shared BOOLEAN DEFAULT FALSE",
        "ALTER TABLE email ADD COLUMN IF NOT EXISTS is_archived BOOLEAN DEFAULT FALSE",
        "ALTER TABLE email ADD COLUMN IF NOT EXISTS read_at TIMESTAMP",
        """
        CREATE TABLE IF NOT EXISTS email_attachment (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            email_id UUID NOT NULL REFERENCES email(id) ON DELETE CASCADE,
            file_name VARCHAR(255) NOT NULL,
            file_type VARCHAR(50),
            file_size BIGINT,
            file_url TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS email_tag (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            email_id UUID NOT NULL REFERENCES email(id) ON DELETE CASCADE,
            tag_name VARCHAR(100) NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS document (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            lead_id UUID REFERENCES leads(id) ON DELETE CASCADE,
            parent_document_id UUID REFERENCES document(id) ON DELETE CASCADE,
            name VARCHAR(255) NOT NULL,
            file_url TEXT,
            mime_type VARCHAR(100),
            file_size BIGINT,
            uploaded_by UUID,
            is_folder BOOLEAN DEFAULT FALSE,
            is_shared BOOLEAN DEFAULT FALSE,
            is_archived BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """,
        "ALTER TABLE document ADD COLUMN IF NOT EXISTS uploaded_by UUID",
        "ALTER TABLE document ADD COLUMN IF NOT EXISTS is_archived BOOLEAN DEFAULT FALSE",
        """
        CREATE TABLE IF NOT EXISTS follow_up (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            lead_id UUID NOT NULL REFERENCES leads(id),
            assigned_to UUID,
            type VARCHAR(50),
            title VARCHAR(255),
            description TEXT,
            scheduled_at TIMESTAMP NOT NULL,
            completed_at TIMESTAMP,
            status VARCHAR(20) DEFAULT 'pending',
            priority VARCHAR(20) DEFAULT 'normal',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """,
    ]

    for statement in statements:
        execute_query(statement)
