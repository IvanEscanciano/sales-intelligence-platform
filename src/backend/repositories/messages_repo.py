from backend.database.conexion import fetch_all


def get_messages_by_conversation(conversation_id):
    query = """
        SELECT
            id,
            conversation_id,
            sender_role,
            content,
            created_at
        FROM messages
        WHERE conversation_id = %s
        ORDER BY created_at ASC
    """
    return fetch_all(query, (conversation_id,))


def get_recent_messages(limit=12):
    query = """
        SELECT
            m.id,
            m.conversation_id,
            m.sender_role,
            m.content,
            m.created_at,
            c.lead_id,
            TRIM(CONCAT_WS(' ', l.name, l.surname)) AS lead_display_name
        FROM messages m
        INNER JOIN conversations c ON c.id = m.conversation_id
        LEFT JOIN leads l ON l.id = c.lead_id
        ORDER BY m.created_at DESC
        LIMIT %s
    """
    return fetch_all(query, (limit,))
