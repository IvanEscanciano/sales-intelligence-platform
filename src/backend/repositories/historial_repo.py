from backend.database.conexion import fetch_all


def get_interactions_by_lead(lead_id: str):
    query = """
        SELECT
            li.id,
            li.event_type,
            li.description,
            li.metadata,
            li.created_at,
            TRIM(CONCAT_WS(' ', u.name, u.surname)) AS autor
        FROM lead_interactions li
        LEFT JOIN users u ON u.id = li.performed_by
        WHERE li.lead_id = %s
        ORDER BY li.created_at DESC
    """
    return fetch_all(query, (lead_id,))
