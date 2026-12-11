from flask import Blueprint, jsonify

from app.db import get_db_connection

health_bp = Blueprint("health", __name__)

@health_bp.get("/api/health")
def health_chack():
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT current_database(), 1")
                database_name, result = cur.fetchone()

        return jsonify({
            "status":"ok",
            "database":database_name,
            "database_connected": result ==1,
        }), 200

    except Exception:
            return jsonify({
                 "status": "error",
                 "database_connected":False,
                 "message":"database connection failed",
            }), 503

    
