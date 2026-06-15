import json

from backend.database.conexion import fetch_all, fetch_one, execute_query


def _touch_lead(lead_id: str):
    execute_query(
        """
        UPDATE leads
        SET updated_at = NOW()
        WHERE id = %s
        """,
        (lead_id,)
    )


def _insert_interaction(lead_id: str, event_type: str, description: str, metadata=None, performed_by=None):
    execute_query(
        """
        INSERT INTO lead_interactions (
            id,
            lead_id,
            performed_by,
            event_type,
            description,
            metadata,
            created_at
        )
        VALUES (gen_random_uuid(), %s, %s, %s, %s, %s::jsonb, NOW())
        """,
        (
            lead_id,
            performed_by or None,
            event_type,
            description,
            json.dumps(metadata or {}),
        )
    )


def _get_follow_up(follow_up_id: str):
    return fetch_one(
        """
        SELECT *
        FROM follow_up
        WHERE id = %s
        """,
        (follow_up_id,)
    )


def get_follow_ups_by_lead(lead_id: str):
    query = """
        SELECT
            f.id,
            f.type,
            f.title,
            f.description,
            f.scheduled_at,
            f.completed_at,
            f.status,
            f.priority,
            f.created_at,
            TRIM(CONCAT_WS(' ', u.name, u.surname)) AS assigned_to_name
        FROM follow_up f
        LEFT JOIN users u ON u.id = f.assigned_to
        WHERE f.lead_id = %s
        ORDER BY f.scheduled_at DESC
    """
    return fetch_all(query, (lead_id,))


def create_follow_up(lead_id: str, data: dict):
    assigned_to = data.get('assigned_to') or data.get('performed_by')
    query = """
        INSERT INTO follow_up (
            id, lead_id, assigned_to, type, title,
            description, scheduled_at, status, priority
        ) VALUES (
            gen_random_uuid(), %s, %s, %s, %s,
            %s, %s, %s, %s
        )
        RETURNING id
    """
    values = (
        lead_id,
        assigned_to,
        data.get('type'),
        data.get('title'),
        data.get('description'),
        data.get('scheduled_at'),
        data.get('status', 'pending'),
        data.get('priority', 'normal'),
    )
    created = fetch_one(query, values)

    if created:
        _touch_lead(lead_id)
        _insert_interaction(
            lead_id,
            data.get('type') or 'seguimiento',
            f"Seguimiento creado: {data.get('title')}",
            {
                "title": data.get('title'),
                "description": data.get('description'),
                "scheduled_at": data.get('scheduled_at'),
                "priority": data.get('priority', 'normal'),
                "status": data.get('status', 'pending'),
            },
            data.get('performed_by') or assigned_to,
        )

    return created


def complete_follow_up(follow_up_id: str, performed_by: str | None = None):
    current = _get_follow_up(follow_up_id)
    query = """
        UPDATE follow_up
        SET status = 'completed', completed_at = NOW()
        WHERE id = %s
        RETURNING id, status, completed_at
    """
    completed = fetch_one(query, (follow_up_id,))

    if completed and current:
        _touch_lead(current["lead_id"])
        _insert_interaction(
            current["lead_id"],
            current.get('type') or 'seguimiento',
            f"Seguimiento completado: {current.get('title')}",
            {
                "title": current.get('title'),
                "scheduled_at": str(current.get('scheduled_at') or ''),
                "completed_at": str(completed.get('completed_at') or ''),
                "status": "completed",
            },
            performed_by or current.get('assigned_to'),
        )

    return completed


def update_follow_up(follow_up_id: str, data: dict):
    current = _get_follow_up(follow_up_id)
    allowed = [
        'type',
        'title',
        'description',
        'scheduled_at',
        'status',
        'priority',
        'assigned_to',
    ]
    fields = {key: value for key, value in data.items() if key in allowed}

    if not fields:
        return fetch_one("SELECT id FROM follow_up WHERE id = %s", (follow_up_id,))

    set_clause = ", ".join([f"{key} = %s" for key in fields.keys()])
    values = list(fields.values()) + [follow_up_id]

    query = f"""
        UPDATE follow_up
        SET {set_clause}
        WHERE id = %s
        RETURNING id
    """
    updated = fetch_one(query, values)

    if updated and current:
        _touch_lead(current["lead_id"])
        changes = []
        for key, value in fields.items():
            old = current.get(key)
            if str(old or '') != str(value or ''):
                changes.append({
                    "field": key,
                    "old": str(old or ''),
                    "new": str(value or ''),
                })
        _insert_interaction(
            current["lead_id"],
            data.get('type') or current.get('type') or 'seguimiento',
            f"Seguimiento actualizado: {fields.get('title') or current.get('title')}",
            {
                "changes": changes,
                "title": fields.get('title') or current.get('title'),
            },
            data.get('performed_by') or fields.get('assigned_to') or current.get('assigned_to'),
        )

    return updated


def delete_follow_up(follow_up_id: str, performed_by: str | None = None):
    current = _get_follow_up(follow_up_id)
    query = """
        DELETE FROM follow_up
        WHERE id = %s
        RETURNING id
    """
    deleted = fetch_one(query, (follow_up_id,))

    if deleted and current:
        _touch_lead(current["lead_id"])
        _insert_interaction(
            current["lead_id"],
            current.get('type') or 'seguimiento',
            f"Seguimiento eliminado: {current.get('title')}",
            {
                "title": current.get('title'),
                "scheduled_at": str(current.get('scheduled_at') or ''),
            },
            performed_by or current.get('assigned_to'),
        )

    return deleted
