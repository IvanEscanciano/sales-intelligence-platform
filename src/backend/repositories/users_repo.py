from backend.database.conexion import execute_query, fetch_one


def get_user_by_email(email):
    query = """
        SELECT
            id,
            name,
            surname,
            email,
            password_hash,
            role,
            phone,
            avatar_url,
            active AS is_active,
            created_at
        FROM users
        WHERE email = %s
        LIMIT 1
    """
    return fetch_one(query, (email,))


def get_user_by_id(user_id):
    query = """
        SELECT
            id,
            name,
            surname,
            email,
            role,
            phone,
            avatar_url,
            active AS is_active,
            password_hash,
            created_at
        FROM users
        WHERE id = %s
        LIMIT 1
    """
    return fetch_one(query, (user_id,))


def update_user_by_id(user_id: str, fields: dict):
    allowed = ['name', 'surname', 'email', 'phone', 'role']
    db_fields = {k: v for k, v in fields.items() if k in allowed}

    if 'is_active' in fields:
        db_fields['active'] = fields['is_active']

    if not db_fields:
        raise ValueError("No hay campos para actualizar")

    set_clauses = ", ".join([f"{key} = %s" for key in db_fields.keys()])
    values = tuple(db_fields.values()) + (user_id,)
    query = f"""
        UPDATE users
        SET {set_clauses}, updated_at = NOW()
        WHERE id = %s
    """
    execute_query(query, values)
    return get_user_by_id(user_id)
