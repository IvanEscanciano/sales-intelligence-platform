import json

from backend.database.conexion import fetch_all, fetch_one, execute_query


COURSE_INTERESTS = (
    'dam',
    'administracion_finanzas',
    'asistente_bucodental',
)

COURSE_INTEREST_SQL = """
            COALESCE(
                (
                    SELECT li.interest
                    FROM lead_interests li
                    WHERE li.lead_id = l.id
                      AND li.interest IN (
                          'dam',
                          'administracion_finanzas',
                          'asistente_bucodental'
                      )
                    ORDER BY
                        CASE li.interest
                            WHEN 'dam' THEN 1
                            WHEN 'administracion_finanzas' THEN 2
                            WHEN 'asistente_bucodental' THEN 3
                            ELSE 9
                        END,
                        li.created_at
                    LIMIT 1
                ),
                'sin_curso'
            )
"""

LEAD_INTERESTS_ONLY_SQL = """
            COALESCE(
                (
                    SELECT ARRAY_AGG(course_rows.interest ORDER BY course_rows.rank, course_rows.first_seen)
                    FROM (
                        SELECT
                            li.interest,
                            MIN(
                                CASE li.interest
                                    WHEN 'dam' THEN 1
                                    WHEN 'administracion_finanzas' THEN 2
                                    WHEN 'asistente_bucodental' THEN 3
                                    ELSE 9
                                END
                            ) AS rank,
                            MIN(li.created_at) AS first_seen
                        FROM lead_interests li
                        WHERE li.lead_id = l.id
                          AND li.interest IN (
                              'dam',
                              'administracion_finanzas',
                              'asistente_bucodental'
                          )
                        GROUP BY li.interest
                    ) AS course_rows
                ),
                ARRAY[]::text[]
            )
"""

COURSE_INTERESTS_SQL = f"""
            CASE
                WHEN COALESCE((l.metadata->>'course_interests_overridden')::boolean, FALSE)
                THEN {LEAD_INTERESTS_ONLY_SQL}
                ELSE COALESCE(
                    (
                        SELECT ARRAY_AGG(course_rows.interest ORDER BY course_rows.rank, course_rows.first_seen)
                        FROM (
                            SELECT
                                raw_courses.interest,
                                MIN(
                                    CASE raw_courses.interest
                                        WHEN 'dam' THEN 1
                                        WHEN 'administracion_finanzas' THEN 2
                                        WHEN 'asistente_bucodental' THEN 3
                                        ELSE 9
                                    END
                                ) AS rank,
                                MIN(raw_courses.first_seen) AS first_seen
                            FROM (
                                SELECT
                                    li.interest,
                                    li.created_at AS first_seen
                                FROM lead_interests li
                                WHERE li.lead_id = l.id
                                  AND li.interest IN (
                                      'dam',
                                      'administracion_finanzas',
                                      'asistente_bucodental'
                                  )

                                UNION ALL

                                SELECT
                                    metadata_course.interest,
                                    l.created_at AS first_seen
                                FROM jsonb_array_elements_text(
                                    COALESCE(
                                        CASE
                                            WHEN jsonb_typeof(
                                                l.metadata #> '{{interest_by_course,interested_courses}}'
                                            ) = 'array'
                                            THEN l.metadata #> '{{interest_by_course,interested_courses}}'
                                        END,
                                        '[]'::jsonb
                                    )
                                ) AS metadata_course(interest)
                                WHERE metadata_course.interest IN (
                                    'dam',
                                    'administracion_finanzas',
                                    'asistente_bucodental'
                                )
                            ) AS raw_courses
                            GROUP BY raw_courses.interest
                        ) AS course_rows
                    ),
                    ARRAY[]::text[]
                )
            END
"""

IDENTITY_TYPE_SQL = """
            CASE
                WHEN COALESCE(l.gdpr_consent, FALSE) THEN 'identified'
                ELSE 'anonymous'
            END
"""

PRIORITY_SQL = """
            COALESCE(
                l.priority,
                CASE
                    WHEN l.status IN ('new', 'hot') THEN 'high'
                    WHEN l.status = 'in_progress' THEN 'medium'
                    ELSE 'low'
                END
            )
"""

LAST_ACTIVITY_SQL = """
            GREATEST(
                COALESCE(l.updated_at, '1970-01-01'::timestamp),
                COALESCE(
                    (
                        SELECT MAX(m.created_at)
                        FROM conversations c
                        JOIN messages m ON m.conversation_id = c.id
                        WHERE c.lead_id = l.id
                    ),
                    '1970-01-01'::timestamp
                ),
                COALESCE(
                    (
                        SELECT MAX(f.created_at)
                        FROM follow_up f
                        WHERE f.lead_id = l.id
                    ),
                    '1970-01-01'::timestamp
                ),
                COALESCE(
                    (
                        SELECT MAX(f.completed_at)
                        FROM follow_up f
                        WHERE f.lead_id = l.id
                    ),
                    '1970-01-01'::timestamp
                )
            )
"""

FIELD_LABELS = {
    'display_name': 'Nombre',
    'email': 'Email',
    'phone': 'Telefono',
    'city': 'Ciudad',
    'status': 'Estado',
    'priority': 'Prioridad',
    'assigned_to': 'Comercial asignado',
    'course_interests': 'Curso de interes',
    'gdpr_consent': 'Consentimiento RGPD',
}

METADATA_LABELS = {
    'provincia': 'Provincia',
    'documento_identidad': 'Documento de identidad',
    'direccion': 'Direccion',
    'codigo_postal': 'Codigo postal',
    'fecha_nacimiento': 'Fecha de nacimiento',
    'idioma_preferido': 'Idioma preferido',
    'horario_contacto': 'Horario de contacto',
    'metodo_contacto': 'Metodo de contacto',
    'pais': 'Pais',
    'observaciones': 'Observaciones',
    'nivel_digitalizacion': 'Nivel de digitalizacion',
    'financiacion': 'Interes en financiacion',
    'becas': 'Solicitud de becas',
    'situacion_laboral': 'Situacion laboral',
    'cesion_terceros': 'Cesion de datos a terceros',
    'tags': 'Etiquetas',
}


def _as_text(value):
    if value is None:
        return 'Sin dato'
    if isinstance(value, list):
        return ', '.join(str(item) for item in value) if value else 'Sin dato'
    if isinstance(value, bool):
        return 'Si' if value else 'No'
    return str(value)


def _clean_course_list(value):
    if not isinstance(value, list):
        return []
    return [
        course
        for course in value
        if course in COURSE_INTERESTS
    ]


def _insert_lead_interaction(lead_id: str, event_type: str, description: str, metadata=None, performed_by=None):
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


def get_all_leads():
    query = f"""
        SELECT
            l.id,
            l.name,
            l.surname,
            TRIM(CONCAT_WS(' ', l.name, l.surname)) AS display_name,
            l.email,
            l.phone,
            l.city,
            {COURSE_INTEREST_SQL} AS lead_type,
            {COURSE_INTERESTS_SQL} AS course_interests,
            {IDENTITY_TYPE_SQL} AS identity_type,
            l.status,
            {PRIORITY_SQL} AS priority,
            l.gdpr_consent AS has_gdpr_consent,
            l.gdpr_consent,
            l.assigned_to,
            l.metadata,
            l.created_at,
            l.updated_at,
            COUNT(DISTINCT c.id) AS total_conversations,
            COUNT(DISTINCT m.id) AS total_messages,
            MAX(m.created_at) AS last_message_at,
            COUNT(DISTINCT f.id) FILTER (
                WHERE f.status = 'pending'
            ) AS pending_followups_count,
            COUNT(DISTINCT f.id) FILTER (
                WHERE f.status = 'pending'
                  AND f.scheduled_at < NOW()
            ) AS overdue_followups_count,
            MIN(f.scheduled_at) FILTER (
                WHERE f.status = 'pending'
                  AND f.scheduled_at >= NOW()
            ) AS next_follow_up_at,
            GREATEST(
                COALESCE(l.updated_at, '1970-01-01'::timestamp),
                COALESCE(MAX(m.created_at), '1970-01-01'::timestamp),
                COALESCE(MAX(f.created_at), '1970-01-01'::timestamp),
                COALESCE(MAX(f.completed_at), '1970-01-01'::timestamp)
            ) AS last_activity_at
        FROM leads l
        LEFT JOIN conversations c ON c.lead_id = l.id
        LEFT JOIN messages m ON m.conversation_id = c.id
        LEFT JOIN follow_up f ON f.lead_id = l.id
        GROUP BY
            l.id, l.name, l.surname, l.email, l.phone, l.city,
            l.status, l.priority, l.gdpr_consent, l.assigned_to,
            l.metadata, l.created_at, l.updated_at
        ORDER BY last_activity_at DESC, l.created_at DESC
    """
    return fetch_all(query)


def get_recent_leads(limit=6):
    query = f"""
        SELECT
            l.id,
            l.name,
            l.surname,
            TRIM(CONCAT_WS(' ', l.name, l.surname)) AS display_name,
            l.email,
            l.phone,
            l.city,
            {COURSE_INTEREST_SQL} AS lead_type,
            {COURSE_INTERESTS_SQL} AS course_interests,
            {IDENTITY_TYPE_SQL} AS identity_type,
            l.status,
            {PRIORITY_SQL} AS priority,
            l.assigned_to,
            l.created_at,
            l.updated_at
        FROM leads l
        ORDER BY l.updated_at DESC, l.created_at DESC
        LIMIT %s
    """
    return fetch_all(query, (limit,))


def get_lead_by_id(lead_id):
    query = f"""
        SELECT
            l.id,
            l.name,
            l.surname,
            TRIM(CONCAT_WS(' ', l.name, l.surname)) AS display_name,
            l.email,
            l.phone,
            l.city,
            {COURSE_INTEREST_SQL} AS lead_type,
            {COURSE_INTERESTS_SQL} AS course_interests,
            {IDENTITY_TYPE_SQL} AS identity_type,
            l.status,
            {PRIORITY_SQL} AS priority,
            l.gdpr_consent AS has_gdpr_consent,
            l.gdpr_consent,
            l.assigned_to,
            l.metadata,
            l.created_at,
            l.updated_at,
            COUNT(DISTINCT c.id) AS total_conversations,
            COUNT(DISTINCT m.id) AS total_messages,
            MAX(c.started_at) AS last_conversation_at,
            MAX(m.created_at) AS last_message_at,
            COUNT(DISTINCT f.id) FILTER (
                WHERE f.status = 'pending'
            ) AS pending_followups_count,
            COUNT(DISTINCT f.id) FILTER (
                WHERE f.status = 'pending'
                  AND f.scheduled_at < NOW()
            ) AS overdue_followups_count,
            MIN(f.scheduled_at) FILTER (
                WHERE f.status = 'pending'
                  AND f.scheduled_at >= NOW()
            ) AS next_follow_up_at,
            GREATEST(
                COALESCE(l.updated_at, '1970-01-01'::timestamp),
                COALESCE(MAX(m.created_at), '1970-01-01'::timestamp),
                COALESCE(MAX(f.created_at), '1970-01-01'::timestamp),
                COALESCE(MAX(f.completed_at), '1970-01-01'::timestamp)
            ) AS last_activity_at
        FROM leads l
        LEFT JOIN conversations c ON c.lead_id = l.id
        LEFT JOIN messages m ON m.conversation_id = c.id
        LEFT JOIN follow_up f ON f.lead_id = l.id
        WHERE l.id = %s
        GROUP BY
            l.id, l.name, l.surname, l.email, l.phone, l.city,
            l.status, l.priority, l.gdpr_consent, l.assigned_to,
            l.metadata, l.created_at, l.updated_at
    """
    return fetch_one(query, (lead_id,))


def create_lead(fields: dict):
    display_name = (fields.get('display_name') or '').strip()
    name = (fields.get('name') or '').strip()
    surname = (fields.get('surname') or '').strip()

    if display_name and not name:
        parts = display_name.split(' ', 1)
        name = parts[0]
        surname = parts[1] if len(parts) > 1 else ''

    status = fields.get('status') or 'new'
    priority = fields.get('priority') or 'medium'
    assigned_to = fields.get('assigned_to') or None
    course_interests = fields.get('course_interests') or []

    metadata = {
        "origin": "manual",
        "created_from": "commercial_dashboard",
    }
    if isinstance(fields.get('metadata'), dict):
        metadata.update(fields['metadata'])

    query = """
        INSERT INTO leads (
            id,
            name,
            surname,
            email,
            phone,
            city,
            status,
            priority,
            gdpr_consent,
            assigned_to,
            source,
            metadata,
            created_at,
            updated_at
        )
        VALUES (
            gen_random_uuid(),
            %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,NOW(),NOW()
        )
        RETURNING id
    """

    created = fetch_one(
        query,
        (
            name,
            surname,
            fields.get('email') or None,
            fields.get('phone') or None,
            fields.get('city') or None,
            status,
            priority,
            bool(fields.get('gdpr_consent') or fields.get('has_gdpr_consent')),
            assigned_to,
            fields.get('source') or 'manual',
            json.dumps(metadata),
        )
    )

    lead_id = created["id"]
    update_course_interests(lead_id, course_interests)
    return get_lead_by_id(lead_id)


def get_dashboard_stats():
    query = """
        SELECT
            (SELECT COUNT(*) FROM leads) AS total_leads,
            (SELECT COUNT(*) FROM leads WHERE status = 'hot') AS hot_leads,
            (SELECT COUNT(*) FROM conversations WHERE status = 'active') AS active_conversations,
            (SELECT COUNT(*) FROM messages) AS total_messages
    """
    return fetch_one(query)


def update_lead_by_id(lead_id: str, fields: dict):
    if not fields:
        return get_lead_by_id(lead_id)

    performed_by = fields.pop('performed_by', None)
    existing = get_lead_by_id(lead_id)

    if not existing:
        return None

    db_fields = {}
    course_interest_changed = 'lead_type' in fields or 'course_interests' in fields

    if 'course_interests' in fields:
        raw_course_interests = fields.get('course_interests') or []
        if not isinstance(raw_course_interests, list):
            raw_course_interests = []
        course_interests = raw_course_interests
    elif 'lead_type' in fields:
        course_interests = [fields.get('lead_type')] if fields.get('lead_type') else []
    else:
        course_interests = []

    if 'display_name' in fields and fields['display_name']:
        parts = fields['display_name'].strip().split(' ', 1)
        db_fields['name'] = parts[0]
        db_fields['surname'] = parts[1] if len(parts) > 1 else ''

    for col in ['email', 'phone', 'city', 'status', 'priority', 'assigned_to']:
        if col in fields:
            db_fields[col] = fields[col]  # permite None para desasignar

    if fields.get('assigned_to') and db_fields.get('status', existing.get('status')) == 'new':
        db_fields['status'] = 'in_progress'

    if 'metadata' in fields and isinstance(fields.get('metadata'), dict):
        db_fields['metadata'] = fields['metadata']

    if 'has_gdpr_consent' in fields:
        db_fields['gdpr_consent'] = fields['has_gdpr_consent']

    if 'gdpr_consent' in fields:
        db_fields['gdpr_consent'] = fields['gdpr_consent']

    if not db_fields and not course_interest_changed:
        return get_lead_by_id(lead_id)

    if db_fields:
        set_parts = []
        values = []

        for key, value in db_fields.items():
            if key == 'metadata':
                set_parts.append("metadata = COALESCE(metadata, '{}'::jsonb) || %s::jsonb")
                values.append(json.dumps(value))
            else:
                set_parts.append(f"{key} = %s")
                values.append(value)

        set_clause = ", ".join(set_parts)
        values.append(lead_id)

        query = f"""
            UPDATE leads
            SET {set_clause}, updated_at = NOW()
            WHERE id = %s
        """
        execute_query(query, values)

    if course_interest_changed:
        update_course_interests(
            lead_id,
            course_interests
        )

    updated = get_lead_by_id(lead_id)
    changes = []

    for field in ['email', 'phone', 'city', 'status', 'priority', 'assigned_to', 'gdpr_consent']:
        if field in fields or field in db_fields:
            before = existing.get(field)
            after = updated.get(field)
            if before != after:
                changes.append({
                    "field": field,
                    "label": FIELD_LABELS.get(field, field),
                    "old": _as_text(before),
                    "new": _as_text(after),
                })

    if 'display_name' in fields:
        before = existing.get('display_name')
        after = updated.get('display_name')
        if before != after:
            changes.append({
                "field": "display_name",
                "label": FIELD_LABELS["display_name"],
                "old": _as_text(before),
                "new": _as_text(after),
            })

    if course_interest_changed:
        before = _clean_course_list(existing.get('course_interests'))
        after = _clean_course_list(updated.get('course_interests'))
        if before != after:
            changes.append({
                "field": "course_interests",
                "label": FIELD_LABELS["course_interests"],
                "old": _as_text(before),
                "new": _as_text(after),
            })

    if isinstance(fields.get('metadata'), dict):
        before_meta = existing.get('metadata') or {}
        after_meta = updated.get('metadata') or {}
        for key in fields['metadata'].keys():
            before = before_meta.get(key)
            after = after_meta.get(key)
            if before != after:
                changes.append({
                    "field": key,
                    "label": METADATA_LABELS.get(key, key),
                    "old": _as_text(before),
                    "new": _as_text(after),
                })

    if changes:
        readable = "; ".join(
            f"{item['label']}: {item['old']} -> {item['new']}"
            for item in changes
        )
        _insert_lead_interaction(
            lead_id,
            'actualizacion',
            f"Ficha actualizada. {readable}",
            {
                "changes": changes,
                "source": "commercial_dashboard",
            },
            performed_by,
        )

    return updated


def update_course_interest(lead_id: str, course_interest: str | None):
    update_course_interests(
        lead_id,
        [course_interest] if course_interest else []
    )


def update_course_interests(lead_id: str, course_interests: list[str] | None):
    course_interests = course_interests or []
    normalized_courses = []

    for course in course_interests:
        normalized = str(course or '').strip().lower()
        if normalized in COURSE_INTERESTS and normalized not in normalized_courses:
            normalized_courses.append(normalized)

    execute_query(
        """
        DELETE FROM lead_interests
        WHERE lead_id = %s
          AND interest IN (
              'dam',
              'administracion_finanzas',
              'asistente_bucodental'
          )
        """,
        (lead_id,)
    )

    execute_query(
        """
        UPDATE leads
        SET
            metadata = COALESCE(metadata, '{}'::jsonb) || %s::jsonb,
            updated_at = NOW()
        WHERE id = %s
        """,
        (
            json.dumps({"course_interests_overridden": True}),
            lead_id,
        )
    )

    if not normalized_courses:
        return

    for course_interest in normalized_courses:
        execute_query(
            """
            INSERT INTO lead_interests (
                id,
                lead_id,
                interest
            )
            VALUES (gen_random_uuid(),%s,%s)
            """,
            (
                lead_id,
                course_interest
            )
        )


def delete_lead_by_id(lead_id: str):
    for table_name in ("lead_interests", "lead_interactions", "document"):
        execute_query(
            f"""
            DELETE FROM {table_name}
            WHERE lead_id = %s
            """,
            (lead_id,)
        )

    execute_query(
        """
        DELETE FROM follow_up
        WHERE lead_id = %s
        """,
        (lead_id,)
    )
    execute_query(
        """
        UPDATE email
        SET lead_id = NULL
        WHERE lead_id = %s
        """,
        (lead_id,)
    )
    execute_query(
        """
        UPDATE conversations
        SET lead_id = NULL
        WHERE lead_id = %s
        """,
        (lead_id,)
    )
    execute_query(
        """
        UPDATE sessions
        SET lead_id = NULL
        WHERE lead_id = %s
        """,
        (lead_id,)
    )
    query = """
        DELETE FROM leads
        WHERE id = %s
        RETURNING id
    """
    return fetch_one(query, (lead_id,))


def get_leads_by_status_count():
    query = """
        SELECT
            COUNT(*) FILTER (WHERE status = 'new') AS ventas_nuevas,
            COUNT(*) FILTER (WHERE status = 'in_progress') AS ventas_progreso,
            COUNT(*) FILTER (WHERE status = 'lost') AS ventas_paralizadas,
            COUNT(*) FILTER (WHERE status = 'converted') AS ventas_realizadas,
            COUNT(*) FILTER (WHERE status = 'finalized') AS ventas_finalizadas,
            COUNT(*) FILTER (WHERE status = 'hot') AS ventas_seguimiento,
            COUNT(*) AS total
        FROM leads
    """
    return fetch_one(query)


def get_leads_by_status_count_yesterday():
    query = """
        SELECT
            COUNT(*) FILTER (WHERE status = 'new' AND DATE(updated_at) = CURRENT_DATE - 1) AS nuevas_ayer,
            COUNT(*) FILTER (WHERE status = 'in_progress' AND DATE(updated_at) = CURRENT_DATE - 1) AS progreso_ayer,
            COUNT(*) FILTER (WHERE status = 'lost' AND DATE(updated_at) = CURRENT_DATE - 1) AS paralizadas_ayer,
            COUNT(*) FILTER (WHERE status = 'converted' AND DATE(updated_at) = CURRENT_DATE - 1) AS realizadas_ayer,
            COUNT(*) FILTER (WHERE status = 'finalized' AND DATE(updated_at) = CURRENT_DATE - 1) AS finalizadas_ayer,
            COUNT(*) FILTER (WHERE status = 'hot' AND DATE(updated_at) = CURRENT_DATE - 1) AS seguimiento_ayer
        FROM leads
    """
    return fetch_one(query)


def get_recent_activity(limit=6):
    query = """
        SELECT
            TRIM(CONCAT_WS(' ', l.name, l.surname)) AS lead_name,
            l.status,
            l.updated_at,
            c.started_at AS conversation_at,
            m.content AS last_message,
            m.sender_role,
            m.created_at AS message_at
        FROM leads l
        LEFT JOIN conversations c ON c.lead_id = l.id
        LEFT JOIN messages m ON m.conversation_id = c.id
        ORDER BY GREATEST(
            COALESCE(l.updated_at, '1970-01-01'),
            COALESCE(m.created_at, '1970-01-01')
        ) DESC
        LIMIT %s
    """
    return fetch_all(query, (limit,))


def get_alerts():
    query = """
        SELECT
            COUNT(*) FILTER (
                WHERE status = 'new'
                AND assigned_to IS NULL
            ) AS sin_asignar,
            (
                SELECT COUNT(*)
                FROM follow_up f
                WHERE f.status = 'pending'
                  AND DATE(f.scheduled_at) = CURRENT_DATE
            ) AS seguimientos_hoy,
            COUNT(*) FILTER (
                WHERE status = 'lost'
                AND updated_at < NOW() - INTERVAL '7 days'
            ) AS paralizadas_7dias
        FROM leads
    """
    return fetch_one(query)


def get_alert_center(user_id: str | None = None):
    owner_filter = ""
    owner_params = []

    if user_id:
        owner_filter = "AND (l.assigned_to = %s OR f.assigned_to = %s)"
        owner_params = [user_id, user_id]

    task_select = """
        SELECT
            f.id,
            f.lead_id,
            f.type,
            f.title,
            f.description,
            f.scheduled_at,
            f.priority,
            f.status,
            l.email,
            l.phone,
            l.status AS lead_status,
            TRIM(CONCAT_WS(' ', l.name, l.surname)) AS lead_name,
            l.assigned_to AS assigned_to,
            NULLIF(TRIM(CONCAT_WS(' ', u.name, u.surname)), '') AS assigned_to_name
        FROM follow_up f
        JOIN leads l ON l.id = f.lead_id
        LEFT JOIN users u ON u.id = l.assigned_to
        WHERE f.status = 'pending'
    """

    overdue_tasks = fetch_all(
        f"""
        {task_select}
          AND f.scheduled_at < NOW()
          {owner_filter}
        ORDER BY f.scheduled_at ASC
        LIMIT 30
        """,
        tuple(owner_params)
    )

    today_tasks = fetch_all(
        f"""
        {task_select}
          AND f.scheduled_at >= NOW()
          AND f.scheduled_at < CURRENT_DATE + INTERVAL '1 day'
          {owner_filter}
        ORDER BY f.scheduled_at ASC
        LIMIT 30
        """,
        tuple(owner_params)
    )

    upcoming_tasks = fetch_all(
        f"""
        {task_select}
          AND f.scheduled_at >= CURRENT_DATE + INTERVAL '1 day'
          AND f.scheduled_at < NOW() + INTERVAL '7 days'
          {owner_filter}
        ORDER BY f.scheduled_at ASC
        LIMIT 30
        """,
        tuple(owner_params)
    )

    unassigned_leads = fetch_all(
        f"""
        SELECT
            l.id,
            TRIM(CONCAT_WS(' ', l.name, l.surname)) AS display_name,
            l.email,
            l.phone,
            l.status,
            l.priority,
            l.created_at,
            l.updated_at,
            l.assigned_to,
            NULLIF(TRIM(CONCAT_WS(' ', u.name, u.surname)), '') AS assigned_to_name,
            {COURSE_INTERESTS_SQL} AS course_interests
        FROM leads l
        LEFT JOIN users u ON u.id = l.assigned_to
        WHERE l.assigned_to IS NULL
          AND l.status = 'new'
        ORDER BY l.created_at ASC
        LIMIT 30
        """
    )

    # Listas de clientes por estado comercial (global, para reflejar la pestaña de Ventas).
    def _leads_by_status(status: str):
        return fetch_all(
            f"""
            SELECT
                l.id,
                TRIM(CONCAT_WS(' ', l.name, l.surname)) AS display_name,
                l.email,
                l.phone,
                l.status,
                l.priority,
                l.created_at,
                l.updated_at,
                l.assigned_to,
                NULLIF(TRIM(CONCAT_WS(' ', u.name, u.surname)), '') AS assigned_to_name,
                {LAST_ACTIVITY_SQL} AS last_activity_at,
                {COURSE_INTERESTS_SQL} AS course_interests
            FROM leads l
            LEFT JOIN users u ON u.id = l.assigned_to
            WHERE l.status = %s
            ORDER BY last_activity_at DESC
            LIMIT 30
            """,
            (status,)
        )

    in_progress_leads = _leads_by_status('in_progress')
    seguimiento_leads = _leads_by_status('hot')
    paused_leads = _leads_by_status('lost')
    converted_leads = _leads_by_status('converted')

    stale_leads = fetch_all(
        f"""
        SELECT
            l.id,
            TRIM(CONCAT_WS(' ', l.name, l.surname)) AS display_name,
            l.email,
            l.phone,
            l.status,
            l.priority,
            l.created_at,
            l.updated_at,
            l.assigned_to,
            NULLIF(TRIM(CONCAT_WS(' ', u.name, u.surname)), '') AS assigned_to_name,
            {LAST_ACTIVITY_SQL} AS last_activity_at,
            {COURSE_INTERESTS_SQL} AS course_interests
        FROM leads l
        LEFT JOIN users u ON u.id = l.assigned_to
        WHERE l.status IN ('new', 'in_progress', 'hot')
          AND {LAST_ACTIVITY_SQL} < NOW() - INTERVAL '48 hours'
        ORDER BY last_activity_at ASC
        LIMIT 30
        """
    )

    # Conteos globales por estado, para que las cifras coincidan con la pestaña de Ventas.
    status_counts = fetch_one(
        """
        SELECT
            COUNT(*) FILTER (WHERE status = 'new' AND assigned_to IS NULL) AS unassigned_leads,
            COUNT(*) FILTER (WHERE status = 'in_progress') AS in_progress_leads,
            COUNT(*) FILTER (WHERE status = 'hot') AS seguimiento_leads,
            COUNT(*) FILTER (WHERE status = 'lost') AS paused_leads,
            COUNT(*) FILTER (WHERE status = 'converted') AS converted_leads
        FROM leads
        """
    ) or {}

    summary = {
        "overdue_tasks": len(overdue_tasks or []),
        "today_tasks": len(today_tasks or []),
        "upcoming_tasks": len(upcoming_tasks or []),
        "unassigned_leads": status_counts.get("unassigned_leads", 0),
        "in_progress_leads": status_counts.get("in_progress_leads", 0),
        "seguimiento_leads": status_counts.get("seguimiento_leads", 0),
        "paused_leads": status_counts.get("paused_leads", 0),
        "converted_leads": status_counts.get("converted_leads", 0),
        "stale_leads": len(stale_leads or []),
    }

    return {
        "summary": summary,
        "overdue_tasks": overdue_tasks or [],
        "today_tasks": today_tasks or [],
        "upcoming_tasks": upcoming_tasks or [],
        "unassigned_leads": unassigned_leads or [],
        "in_progress_leads": in_progress_leads or [],
        "seguimiento_leads": seguimiento_leads or [],
        "paused_leads": paused_leads or [],
        "converted_leads": converted_leads or [],
        "stale_leads": stale_leads or [],
    }


def get_weekly_stats():
    query = """
        SELECT
            COUNT(*) FILTER (WHERE status = 'new' AND updated_at >= NOW() - INTERVAL '7 days') AS nuevas_semana,
            COUNT(*) FILTER (WHERE status = 'in_progress' AND updated_at >= NOW() - INTERVAL '7 days') AS progreso_semana,
            COUNT(*) FILTER (WHERE status = 'lost' AND updated_at >= NOW() - INTERVAL '7 days') AS paralizadas_semana,
            COUNT(*) FILTER (WHERE status = 'converted' AND updated_at >= NOW() - INTERVAL '7 days') AS realizadas_semana,
            COUNT(*) FILTER (WHERE status = 'finalized' AND updated_at >= NOW() - INTERVAL '7 days') AS finalizadas_semana,
            COUNT(*) FILTER (WHERE status = 'hot' AND updated_at >= NOW() - INTERVAL '7 days') AS seguimiento_semana
        FROM leads
    """
    return fetch_one(query)


def get_user_performance(user_id: str | None = None):
    """
    Rendimiento general (no semanal) del comercial que abre el panel:
    conteo de leads asignados a ese usuario por estado comercial.
    """
    if not user_id:
        return {
            "nuevas_asignadas": 0,
            "progreso_asignadas": 0,
            "seguimiento_asignadas": 0,
            "paralizadas_asignadas": 0,
            "realizadas_asignadas": 0,
            "finalizadas_asignadas": 0,
        }

    query = """
        SELECT
            COUNT(*) FILTER (WHERE status = 'new') AS nuevas_asignadas,
            COUNT(*) FILTER (WHERE status = 'in_progress') AS progreso_asignadas,
            COUNT(*) FILTER (WHERE status = 'hot') AS seguimiento_asignadas,
            COUNT(*) FILTER (WHERE status = 'lost') AS paralizadas_asignadas,
            COUNT(*) FILTER (WHERE status = 'converted') AS realizadas_asignadas,
            COUNT(*) FILTER (WHERE status = 'finalized') AS finalizadas_asignadas
        FROM leads
        WHERE assigned_to = %s
    """
    return fetch_one(query, (user_id,))
