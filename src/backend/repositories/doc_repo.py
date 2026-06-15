from backend.database.conexion import fetch_all, fetch_one, execute_query


def get_folders():
    query = """
        SELECT
            d.id,
            d.name,
            d.is_shared,
            d.created_at,
            COUNT(c.id) AS count
        FROM document d
        LEFT JOIN document c ON c.parent_document_id = d.id AND c.is_folder = FALSE
        WHERE d.is_folder = TRUE AND d.is_archived = FALSE
        GROUP BY d.id, d.name, d.is_shared, d.created_at
        ORDER BY d.created_at ASC
    """
    return fetch_all(query)


def get_documents(folder_id=None, mime_type=None, is_shared=None, search=None, page=1, page_size=10):
    conditions = ["d.is_folder = FALSE", "d.is_archived = FALSE"]
    params = []

    if folder_id:
        conditions.append("d.parent_document_id = %s")
        params.append(folder_id)

    if mime_type:
        conditions.append("d.mime_type ILIKE %s")
        params.append(f"%{mime_type}%")

    if is_shared is not None:
        conditions.append("d.is_shared = %s")
        params.append(is_shared)

    if search:
        conditions.append("d.name ILIKE %s")
        params.append(f"%{search}%")

    where = " AND ".join(conditions)
    offset = (page - 1) * page_size

    query = f"""
        SELECT
            d.id,
            d.name,
            d.mime_type,
            d.file_size,
            d.is_shared,
            d.created_at,
            d.parent_document_id,
            p.name AS folder_name,
            TRIM(CONCAT_WS(' ', u.name, u.surname)) AS uploaded_by
        FROM document d
        LEFT JOIN document p ON p.id = d.parent_document_id
        LEFT JOIN users u ON u.id = d.uploaded_by
        WHERE {where}
        ORDER BY d.created_at DESC
        LIMIT %s OFFSET %s
    """
    params += [page_size, offset]
    return fetch_all(query, params)


def get_documents_count(folder_id=None, mime_type=None, is_shared=None, search=None):
    conditions = ["d.is_folder = FALSE", "d.is_archived = FALSE"]
    params = []

    if folder_id:
        conditions.append("d.parent_document_id = %s")
        params.append(folder_id)
    if mime_type:
        conditions.append("d.mime_type ILIKE %s")
        params.append(f"%{mime_type}%")
    if is_shared is not None:
        conditions.append("d.is_shared = %s")
        params.append(is_shared)
    if search:
        conditions.append("d.name ILIKE %s")
        params.append(f"%{search}%")

    where = " AND ".join(conditions)
    query = f"SELECT COUNT(*) AS total FROM document d WHERE {where}"
    return fetch_one(query, params)


def get_docs_stats():
    query = """
        SELECT
            COUNT(*) FILTER (WHERE is_folder = TRUE AND is_archived = FALSE)  AS total_folders,
            COUNT(*) FILTER (WHERE is_folder = FALSE AND is_archived = FALSE) AS total_docs,
            COUNT(*) FILTER (WHERE is_folder = FALSE AND is_shared = TRUE)    AS shared_count,
            COALESCE(SUM(file_size) FILTER (WHERE is_folder = FALSE), 0)      AS storage_bytes
        FROM document
    """
    return fetch_one(query)


def create_folder(name: str, is_shared: bool = False):
    query = """
        INSERT INTO document (id, name, is_folder, is_shared, created_at)
        VALUES (gen_random_uuid(), %s, TRUE, %s, NOW())
        RETURNING id, name
    """
    return fetch_one(query, (name, is_shared))


def create_document(name: str, mime_type: str, file_size: int, file_url: str,
                    parent_document_id: str = None, uploaded_by: str = None, is_shared: bool = False):
    query = """
        INSERT INTO document (id, name, mime_type, file_size, file_url, parent_document_id,
                              uploaded_by, is_folder, is_shared, created_at)
        VALUES (gen_random_uuid(), %s, %s, %s, %s, %s, %s, FALSE, %s, NOW())
        RETURNING id, name
    """
    return fetch_one(query, (name, mime_type, file_size, file_url,
                             parent_document_id, uploaded_by, is_shared))


def delete_document(doc_id: str):
    query = "DELETE FROM document WHERE id = %s RETURNING id"
    return fetch_one(query, (doc_id,))
