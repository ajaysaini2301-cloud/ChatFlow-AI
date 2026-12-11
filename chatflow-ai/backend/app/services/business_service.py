# backend/app/services/business_service.py

from psycopg.rows import dict_row

from app.db import get_db_connection


def get_bot_context(business_id, bot_configuration_id=None) -> dict:
    """
    LLM ka system prompt banane ke liye business ka data nikalta hai:
    business info, settings, published bot instructions aur active FAQs.
    """
    with get_db_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                SELECT b.name, b.industry,
                       s.timezone, s.default_language, s.working_hours
                FROM businesses b
                LEFT JOIN business_settings s ON s.business_id = b.id
                WHERE b.id = %s
                """,
                (business_id,),
            )
            business = cur.fetchone() or {}

            # Published version ki configuration (agar bot configure hai)
            configuration = {}
            if bot_configuration_id:
                cur.execute(
                    """
                    SELECT v.configuration
                    FROM bot_configurations bc
                    JOIN bot_config_versions v ON v.id = bc.active_version_id
                    WHERE bc.id = %s AND bc.business_id = %s
                    """,
                    (bot_configuration_id, business_id),
                )
                row = cur.fetchone()
                configuration = row["configuration"] if row else {}

            # Is bot ki + poore business ki (bot_configuration_id NULL) active FAQs
            cur.execute(
                """
                SELECT item_type, question, answer
                FROM knowledge_items
                WHERE business_id = %s
                  AND status = 'active'
                  AND (bot_configuration_id IS NULL OR bot_configuration_id = %s)
                ORDER BY created_at
                LIMIT 50
                """,
                (business_id, bot_configuration_id),
            )
            knowledge = cur.fetchall()

    return {"business": business, "configuration": configuration, "knowledge": knowledge}