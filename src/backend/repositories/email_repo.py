from backend.database.conexion import fetch_all, fetch_one


def get_emails(folder=None, status=None, search=None, page=1, page_size=10):
    conditions = ["e.is_archived = FALSE"]
    params = []

    if folder:
        conditions.append("e.folder = %s")
        params.append(folder)
    if status:
        conditions.append("e.status = %s")
        params.append(status)
    if search:
        conditions.append("(e.subject ILIKE %s OR e.from_address ILIKE %s OR e.to_address ILIKE %s)")
        params += [f"%{search}%", f"%{search}%", f"%{search}%"]

    where = " AND ".join(conditions)
    offset = (page - 1) * page_size

    query = f"""
        SELECT
            e.id,
            e.subject,
            e.body,
            e.from_address,
            e.to_address,
            e.cc_address,
            e.folder,
            e.status,
            e.is_starred,
            e.is_shared,
            e.read_at,
            e.created_at,
            e.sent_by
        FROM email e
        WHERE {where}
        ORDER BY e.created_at DESC
        LIMIT %s OFFSET %s
    """
    params += [page_size, offset]
    return fetch_all(query, params)


def get_emails_count(folder=None, status=None, search=None):
    conditions = ["is_archived = FALSE"]
    params = []

    if folder:
        conditions.append("folder = %s")
        params.append(folder)
    if status:
        conditions.append("status = %s")
        params.append(status)
    if search:
        conditions.append("(subject ILIKE %s OR from_address ILIKE %s OR to_address ILIKE %s)")
        params += [f"%{search}%", f"%{search}%", f"%{search}%"]

    where = " AND ".join(conditions)
    query = f"SELECT COUNT(*) AS total FROM email WHERE {where}"
    return fetch_one(query, params)


def get_email_by_id(email_id: str):
    query = """
        SELECT
            e.id,
            e.subject,
            e.body,
            e.from_address,
            e.to_address,
            e.cc_address,
            e.folder,
            e.status,
            e.is_starred,
            e.is_shared,
            e.read_at,
            e.created_at,
            e.sent_by,
            COALESCE(
                JSON_AGG(
                    JSON_BUILD_OBJECT(
                        'id', ea.id,
                        'file_name', ea.file_name,
                        'file_type', ea.file_type,
                        'file_size', ea.file_size,
                        'file_url', ea.file_url
                    )
                ) FILTER (WHERE ea.id IS NOT NULL),
                '[]'
            ) AS attachments,
            COALESCE(
                JSON_AGG(DISTINCT et.tag_name) FILTER (WHERE et.tag_name IS NOT NULL),
                '[]'
            ) AS tags
        FROM email e
        LEFT JOIN email_attachment ea ON ea.email_id = e.id
        LEFT JOIN email_tag et ON et.email_id = e.id
        WHERE e.id = %s
        GROUP BY e.id
    """
    return fetch_one(query, (email_id,))


def get_email_stats():
    query = """
        SELECT
            COUNT(*)                                           AS total,
            COUNT(*) FILTER (WHERE folder = 'sent')           AS sent,
            COUNT(*) FILTER (WHERE folder = 'inbox')          AS inbox,
            COUNT(*) FILTER (WHERE folder = 'drafts')         AS drafts,
            COUNT(*) FILTER (WHERE folder = 'trash')          AS trash,
            COUNT(*) FILTER (WHERE is_starred = TRUE)         AS starred
        FROM email
        WHERE is_archived = FALSE
    """
    return fetch_one(query)


def create_email(data: dict):
    query = """
        INSERT INTO email (
            id, from_address, to_address, cc_address,
            subject, body, folder, status, is_shared,
            is_starred, created_at
        ) VALUES (
            gen_random_uuid(), %s, %s, %s,
            %s, %s, %s, %s, FALSE,
            FALSE, NOW()
        )
        RETURNING id, subject, created_at
    """
    return fetch_one(query, (
        data.get('from_address'),
        data.get('to_address'),
        data.get('cc_address'),
        data.get('subject'),
        data.get('body'),
        data.get('folder', 'sent'),
        data.get('status', 'sent'),
    ))