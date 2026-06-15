# ============================================================
# SESSION IMPORT SERVICE V2 - AUTO DASHBOARD IMPORT
# ============================================================

import json
import uuid

from backend.database.conexion import (
    get_connection
)

# ============================================================
# CONFIG
# ============================================================

VALID_INTEREST_LEVELS = {

    "cold",
    "warm",
    "hot",
    "low",
    "medium",
    "high"
}

CHATBOT_ROLES = {

    "assistant",
    "bot",
    "chatbot"
}

PLACEHOLDER_VALUES = {

    "",
    "...",
    "null",
    "none"
}

# ============================================================
# IMPORT JSON FILE
# ============================================================

def import_session_json_file(
    json_path,
    source="json_file"
):

    with open(
        json_path,
        "r",
        encoding="utf-8"
    ) as json_file:

        payload = json.load(
            json_file
        )

    if isinstance(payload, list):

        results = []

        for index, item in enumerate(payload):

            if not isinstance(
                item,
                dict
            ):

                continue

            results.append(

                import_session_payload(

                    item,

                    source=f"{source}[{index}]"
                )
            )

        return {

            "imported_sessions": len(
                results
            ),

            "results": results
        }

    return import_session_payload(

        payload,

        source=source
    )

# ============================================================
# IMPORT PAYLOAD
# ============================================================

def import_session_payload(
    payload,
    source="session_payload"
):

    session_payload = payload.get(
        "session"
    ) or {}

    if not session_payload:

        raise ValueError(
            "El JSON no contiene session."
        )

    # ========================================================
    # IDS
    # ========================================================

    raw_session_id = session_payload.get(
        "session_id"
    )

    session_id = _safe_uuid(

        raw_session_id,

        "session"
    )

    conversation_id = _safe_uuid(

        f"conversation:{raw_session_id or session_id}",

        "conversation"
    )

    # ========================================================
    # LEAD
    # ========================================================

    lead_data = session_payload.get(
        "lead_data"
    ) or {}

    lead_type = (

        session_payload.get(
            "lead_type"
        ) or "anonymous"

    ).strip().lower()

    gdpr_consent = (
        lead_type == "identified"
    )

    name = _clean_text(
        lead_data.get("name")
    )

    surname = _clean_text(
        lead_data.get("surname")
    )

    email = _clean_text(
        lead_data.get("email")
    )

    phone = _clean_text(
        lead_data.get("phone")
    )

    city = _clean_text(
        lead_data.get("city")
    )

    # ========================================================
    # SCORING
    # ========================================================

    lead_scoring = session_payload.get(
        "lead_scoring"
    ) or {}

    interests = session_payload.get(
        "interests"
    ) or []

    conversation = session_payload.get(
        "conversation"
    ) or []

    session_metadata = session_payload.get(
        "metadata"
    ) or {}

    interest_by_course = (
        session_payload.get("interest_by_course")
        or session_metadata.get("interest_by_course")
        or {}
    )

    score = _normalize_score(

        lead_scoring.get(
            "score"
        )
    )

    lead_status = _resolve_lead_status(
        lead_scoring
    )

    interest_level = (
        _normalize_interest_level(

            lead_scoring.get(
                "interest_level"
            )
        )
    )

    summary_text = _build_summary(

        lead_scoring,

        interests,

        conversation
    )

    # ========================================================
    # DB
    # ========================================================

    connection = get_connection()

    try:

        with connection:

            with connection.cursor() as cursor:

                lead_id = _resolve_lead_id(

                    cursor,

                    lead_data,

                    email,

                    session_id
                )

                # ====================================================
                # METADATA
                # ====================================================

                lead_metadata = {

                    "source": source,

                    "lead_type": lead_type,

                    "raw_lead_data": lead_data,

                    "interest_by_course": interest_by_course
                }

                conversation_metadata = {

                    "source": source,

                    "interest_count": len(
                        interests
                    ),

                    "interest_by_course": interest_by_course
                }

                interaction_metadata = {

                    "source": source,

                    "messages_imported": len(
                        conversation
                    ),

                    "interests_imported": len(
                        interests
                    ),

                    "score": score,

                    "interest_by_course": interest_by_course
                }

                # ====================================================
                # LEADS
                # ====================================================

                cursor.execute(
                    """
                    INSERT INTO leads (
                        id,
                        name,
                        surname,
                        email,
                        phone,
                        city,
                        status,
                        gdpr_consent,
                        metadata
                    )
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)

                    ON CONFLICT (id)

                    DO UPDATE SET

                        name = EXCLUDED.name,
                        surname = EXCLUDED.surname,
                        email = EXCLUDED.email,
                        phone = EXCLUDED.phone,
                        city = EXCLUDED.city,
                        status = COALESCE(leads.status, EXCLUDED.status),
                        gdpr_consent = EXCLUDED.gdpr_consent,
                        metadata = EXCLUDED.metadata
                    """,
                    (
                        lead_id,
                        name,
                        surname,
                        email,
                        phone,
                        city,
                        lead_status,
                        gdpr_consent,
                        json.dumps(lead_metadata)
                    )
                )

                # ====================================================
                # CONVERSATIONS
                # ====================================================

                cursor.execute(
                    """
                    INSERT INTO conversations (
                        id,
                        lead_id,
                        status,
                        metadata
                    )
                    VALUES (%s,%s,%s,%s)

                    ON CONFLICT (id)

                    DO UPDATE SET

                        lead_id = EXCLUDED.lead_id,
                        status = EXCLUDED.status,
                        metadata = EXCLUDED.metadata
                    """,
                    (
                        conversation_id,
                        lead_id,
                        "active",
                        json.dumps(
                            conversation_metadata
                        )
                    )
                )

                # ====================================================
                # SESSIONS
                # ====================================================

                cursor.execute(
                    """
                    INSERT INTO sessions (
                        id,
                        lead_id,
                        conversation_id,
                        is_active,
                        raw_data
                    )
                    VALUES (%s,%s,%s,%s,%s)

                    ON CONFLICT (id)

                    DO UPDATE SET

                        lead_id = EXCLUDED.lead_id,
                        conversation_id = EXCLUDED.conversation_id,
                        is_active = EXCLUDED.is_active,
                        last_activity = CURRENT_TIMESTAMP,
                        raw_data = EXCLUDED.raw_data
                    """,
                    (
                        session_id,
                        lead_id,
                        conversation_id,
                        True,
                        json.dumps(payload)
                    )
                )

                # ====================================================
                # MESSAGES
                # ====================================================

                imported_messages = 0

                for index, message in enumerate(
                    conversation
                ):

                    content = _clean_text(
                        message.get(
                            "content"
                        )
                    )

                    if not content:
                        continue

                    sender_role = _map_sender_role(
                        message.get(
                            "role"
                        )
                    )

                    message_id = _safe_uuid(

                        f"message:{conversation_id}:{index}:{sender_role}:{content}",

                        "message"
                    )

                    cursor.execute(
                        """
                        INSERT INTO messages (
                            id,
                            conversation_id,
                            sender_role,
                            content
                        )
                        VALUES (%s,%s,%s,%s)

                        ON CONFLICT (id)

                        DO UPDATE SET

                            sender_role = EXCLUDED.sender_role,
                            content = EXCLUDED.content
                        """,
                        (
                            message_id,
                            conversation_id,
                            sender_role,
                            content
                        )
                    )

                    imported_messages += 1

                # ====================================================
                # SUMMARY
                # ====================================================

                summary_id = _safe_uuid(

                    f"summary:{conversation_id}",

                    "summary"
                )

                cursor.execute(
                    """
                    INSERT INTO conversation_summaries (
                        id,
                        conversation_id,
                        summary,
                        interest_level,
                        score,
                        intention,
                        urgency
                    )
                    VALUES (%s,%s,%s,%s,%s,%s,%s)

                    ON CONFLICT (id)

                    DO UPDATE SET

                        summary = EXCLUDED.summary,
                        interest_level = EXCLUDED.interest_level,
                        score = EXCLUDED.score,
                        intention = EXCLUDED.intention,
                        urgency = EXCLUDED.urgency
                    """,
                    (
                        summary_id,
                        conversation_id,
                        summary_text,
                        interest_level,
                        score,
                        _clean_text(
                            lead_scoring.get(
                                "intention"
                            )
                        ),
                        _clean_text(
                            lead_scoring.get(
                                "urgency"
                            )
                        )
                    )
                )

                # ====================================================
                # INTERESTS
                # ====================================================

                imported_interests = 0

                for interest in _unique_values(
                    interests
                ):

                    interest_id = _safe_uuid(

                        f"interest:{lead_id}:{interest}",

                        "interest"
                    )

                    cursor.execute(
                        """
                        INSERT INTO lead_interests (
                            id,
                            lead_id,
                            interest
                        )
                        VALUES (%s,%s,%s)

                        ON CONFLICT (id)

                        DO UPDATE SET

                            interest = EXCLUDED.interest
                        """,
                        (
                            interest_id,
                            lead_id,
                            interest
                        )
                    )

                    imported_interests += 1

                # ====================================================
                # INTERACTIONS
                # ====================================================

                interaction_id = _safe_uuid(

                    f"interaction:{session_id}",

                    "interaction"
                )

                cursor.execute(
                    """
                    INSERT INTO lead_interactions (
                        id,
                        lead_id,
                        session_id,
                        conversation_id,
                        event_type,
                        description,
                        metadata
                    )
                    VALUES (%s,%s,%s,%s,%s,%s,%s)

                    ON CONFLICT (id)

                    DO UPDATE SET

                        event_type = EXCLUDED.event_type,
                        description = EXCLUDED.description,
                        metadata = EXCLUDED.metadata
                    """,
                    (
                        interaction_id,
                        lead_id,
                        session_id,
                        conversation_id,
                        "json_import",
                        "Importacion automatica chatbot.",
                        json.dumps(
                            interaction_metadata
                        )
                    )
                )

        return {

            "lead_id": str(
                lead_id
            ),

            "session_id": str(
                session_id
            ),

            "conversation_id": str(
                conversation_id
            ),

            "messages_imported": imported_messages,

            "interests_imported": imported_interests,

            "gdpr_consent": gdpr_consent,

            "lead_status": lead_status
        }

    finally:

        connection.close()

# ============================================================
# HELPERS
# ============================================================

def _resolve_lead_id(

    cursor,

    lead_data,

    email,

    session_id
):

    raw_lead_id = (

        lead_data.get(
            "id"
        ) or session_id
    )

    candidate_id = _safe_uuid(

        raw_lead_id,

        "lead"
    )

    if email:

        cursor.execute(
            """
            SELECT id
            FROM leads
            WHERE id = %s OR email = %s
            LIMIT 1
            """,
            (
                candidate_id,
                email
            )
        )

    else:

        cursor.execute(
            """
            SELECT id
            FROM leads
            WHERE id = %s
            LIMIT 1
            """,
            (
                candidate_id,
            )
        )

    row = cursor.fetchone()

    if row:
        return row[0]

    return candidate_id

def _resolve_lead_status(
    lead_scoring
):
    # Los leads que llegan desde la conversacion empiezan como cliente nuevo.
    # El paso a progreso, seguimiento, paralizada o realizada lo fija el equipo comercial.
    return "new"

def _normalize_interest_level(
    value
):

    value = _clean_text(
        value
    )

    level_map = {
        "cold": "low",
        "warm": "medium",
        "hot": "high",
    }

    if value in level_map:
        return level_map[value]

    if value in {"low", "medium", "high"}:
        return value

    return None

def _normalize_score(
    value
):

    if value is None:
        return None

    try:

        return int(value)

    except Exception:

        return None

def _map_sender_role(
    value
):

    value = (

        _clean_text(value)
        or "user"

    ).lower()

    if value in CHATBOT_ROLES:
        return "chatbot"

    return "user"

def _build_summary(

    lead_scoring,

    interests,

    conversation
):

    partes = []

    intention = _clean_text(

        lead_scoring.get(
            "intention"
        )
    )

    urgency = _clean_text(

        lead_scoring.get(
            "urgency"
        )
    )

    score = _normalize_score(

        lead_scoring.get(
            "score"
        )
    )

    if intention:

        partes.append(
            f"Intencion: {intention}."
        )

    if urgency:

        partes.append(
            f"Urgencia: {urgency}."
        )

    if score is not None:

        partes.append(
            f"Score: {score}."
        )

    if interests:

        partes.append(

            "Intereses: "
            + ", ".join(interests)
            + "."
        )

    partes.append(
        f"Mensajes: {len(conversation)}."
    )

    return " ".join(
        partes
    )

def _unique_values(
    values
):

    final = []

    vistos = set()

    for value in values:

        value = _clean_text(
            value
        )

        if not value:
            continue

        if value in vistos:
            continue

        vistos.add(
            value
        )

        final.append(
            value
        )

    return final

def _clean_text(
    value
):

    if value is None:
        return None

    value = str(
        value
    ).strip()

    if value.lower() in PLACEHOLDER_VALUES:
        return None

    return value

def _safe_uuid(
    value,
    prefix
):

    if isinstance(
        value,
        uuid.UUID
    ):

        return value

    if value is not None:

        try:

            return uuid.UUID(
                str(value)
            )

        except Exception:

            pass

    seed = (

        f"{prefix}:{value}"

        if value is not None

        else prefix
    )

    return uuid.uuid5(

        uuid.NAMESPACE_URL,

        seed
    )
