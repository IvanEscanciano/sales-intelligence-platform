from backend.database.conexion import fetch_all


def get_conversations_by_lead(lead_id):
    query = """
        SELECT
            c.id,
            c.lead_id,
            c.status,
            c.started_at,
            c.ended_at,
            (
                SELECT COUNT(*)
                FROM messages m
                WHERE m.conversation_id = c.id
            ) AS total_messages,
            (
                SELECT MAX(m.created_at)
                FROM messages m
                WHERE m.conversation_id = c.id
            ) AS last_message_at
        FROM conversations c
        WHERE c.lead_id = %s
        ORDER BY c.started_at DESC
    """
    return fetch_all(query, (lead_id,))


def get_recent_conversations(limit=8):
    query = """
        SELECT
            c.id,
            c.lead_id,
            c.status,
            c.started_at,
            c.ended_at,
            TRIM(CONCAT_WS(' ', l.name, l.surname)) AS lead_display_name,
            (
                SELECT COUNT(*)
                FROM messages m
                WHERE m.conversation_id = c.id
            ) AS total_messages,
            (
                SELECT MAX(m.created_at)
                FROM messages m
                WHERE m.conversation_id = c.id
            ) AS last_message_at
        FROM conversations c
        LEFT JOIN leads l ON l.id = c.lead_id
        ORDER BY c.started_at DESC
        LIMIT %s
    """
    return fetch_all(query, (limit,))
