from backend.database.conexion import fetch_one, fetch_all


def get_stats_overview():
    query = """
        SELECT
            COUNT(*)                                            AS total_leads,
            COUNT(*) FILTER (
                WHERE status IN ('converted', 'finalized')
            )                                                  AS converted,
            ROUND(
                COUNT(*) FILTER (
                    WHERE status IN ('converted', 'finalized')
                )
                * 100.0 / NULLIF(COUNT(*), 0), 1
            )                                                   AS conversion_rate,
            ROUND(
                AVG(
                    EXTRACT(EPOCH FROM (updated_at - created_at)) / 86400
                ) FILTER (WHERE status IN ('converted', 'finalized')), 1
            )                                                   AS avg_cycle_days
        FROM leads
    """
    return fetch_one(query)


def get_leads_by_status():
    query = """
        SELECT
            status,
            COUNT(*)                                        AS count,
            ROUND(COUNT(*) * 100.0 / NULLIF(SUM(COUNT(*)) OVER (), 0), 1) AS percentage
        FROM leads
        GROUP BY status
        ORDER BY count DESC
    """
    return fetch_all(query)


def get_leads_by_source():
    query = """
        SELECT
            COALESCE(source, 'desconocido')                 AS source,
            COUNT(*)                                        AS count,
            ROUND(COUNT(*) * 100.0 / NULLIF(SUM(COUNT(*)) OVER (), 0), 1) AS percentage
        FROM leads
        GROUP BY source
        ORDER BY count DESC
    """
    return fetch_all(query)


def get_activities_summary():
    query = """
        SELECT
            event_type,
            COUNT(*)                                        AS count,
            ROUND(COUNT(*) * 100.0 / NULLIF(SUM(COUNT(*)) OVER (), 0), 1) AS percentage
        FROM lead_interactions
        GROUP BY event_type
        ORDER BY count DESC
    """
    return fetch_all(query)
