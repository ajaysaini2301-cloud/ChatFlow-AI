import uuid

from flask import Blueprint, jsonify, request, current_app

from app.services.business_service import Business


business_bp = Blueprint(
    "business",
    __name__,
    url_prefix="/api/businesses"
)

NAME_MAX_LENGTH = 200
INDUSTRY_MAX_LENGTH = 80


@business_bp.post("")
def business_create():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Valid JSON request body is required"
        }), 400

    name = data.get("name")
    industry = data.get("industry")

    if not isinstance(name, str) or not name.strip():
        return jsonify({
            "error": "Business name is required"
        }), 400

    if not isinstance(industry, str) or not industry.strip():
        return jsonify({
            "error": "Industry is required"
        }), 400

    name = name.strip()
    industry = industry.strip()

    if len(name) > NAME_MAX_LENGTH:
        return jsonify({
            "error": f"Business name must be at most {NAME_MAX_LENGTH} characters"
        }), 400

    if len(industry) > INDUSTRY_MAX_LENGTH:
        return jsonify({
            "error": f"Industry must be at most {INDUSTRY_MAX_LENGTH} characters"
        }), 400

    try:
        business = Business.business_create(name, industry)

        return jsonify({
            "message": "Business created successfully",
            "business": business
        }), 201

    except Exception:
        current_app.logger.exception("Business creation failed")

        return jsonify({
            "error": "Failed to create business"
        }), 500


@business_bp.get("")
def business_list():
    try:
        businesses = Business.business_list()

        return jsonify({
            "businesses": businesses
        }), 200

    except Exception:
        current_app.logger.exception("Business listing failed")

        return jsonify({
            "error": "Failed to fetch businesses"
        }), 500


@business_bp.get("/<business_id>")
def business_get(business_id):

    try:
        uuid.UUID(business_id)
    except ValueError:
        return jsonify({
            "error": "Invalid business id"
        }), 400

    try:
        business = Business.business_get(business_id)
    except Exception:
        current_app.logger.exception("Business fetch failed")

        return jsonify({
            "error": "Failed to fetch business"
        }), 500

    if business is None:
        return jsonify({
            "error": "Business not found"
        }), 404

    return jsonify({
        "business": business
    }), 200