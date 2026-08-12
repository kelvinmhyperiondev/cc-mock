import json
import math
import os
from datetime import datetime
from pathlib import Path

from flask import Flask, jsonify, request


DEFAULT_DATA_FILE = Path(__file__).with_name("applications.json")


def create_app(data_file=None, api_key=None):
    app = Flask(__name__)
    app.config["CLIMB_CREDIT_DATA_FILE"] = Path(
        data_file or os.environ.get("MOCK_CLIMB_CREDIT_DATA_FILE", DEFAULT_DATA_FILE)
    )
    app.config["CLIMB_CREDIT_API_KEY"] = api_key or os.environ.get(
        "MOCK_CLIMB_CREDIT_API_KEY"
    )

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    @app.get("/api/v1/applications")
    def applications():
        try:
            page = _positive_integer_argument("page", default=1)
            limit = _positive_integer_argument("limit", default=50)
        except ValueError as error:
            return jsonify({"message": str(error)}), 400

        sort_by = request.args.get("sort_by", "LAST_UPDATED").upper()
        sort_direction = request.args.get("sort_direction", "DESC").upper()
        if sort_by not in {"LAST_UPDATED", "DATE_CREATED"}:
            return jsonify({"message": "Invalid sort_by value."}), 400
        if sort_direction not in {"ASC", "DESC"}:
            return jsonify({"message": "Invalid sort_direction value."}), 400

        try:
            records = _load_applications(app.config["CLIMB_CREDIT_DATA_FILE"])
            records.sort(
                key=lambda record: _sort_datetime(record, sort_by),
                reverse=sort_direction == "DESC",
            )
        except (OSError, TypeError, ValueError, KeyError) as error:
            app.logger.exception("Unable to load mock Climb Credit applications.")
            return jsonify({"message": f"Invalid mock data: {error}"}), 500

        total_records = len(records)
        total_pages = math.ceil(total_records / limit) if total_records else 0
        start = (page - 1) * limit
        end = start + limit

        return jsonify(
            {
                "message": "Information was processed successfully.",
                "data": {
                    "nextPage": page + 1 if page < total_pages else None,
                    "previousPage": page - 1 if page > 1 else None,
                    "currentPage": page,
                    "results": records[start:end],
                    "perPageLimit": limit,
                    "totalRecords": total_records,
                    "totalPages": total_pages,
                },
                "status": 200,
            }
        )

    return app


def _positive_integer_argument(name, default):
    raw_value = request.args.get(name, str(default))
    try:
        value = int(raw_value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{name} must be a positive integer.") from error
    if value < 1:
        raise ValueError(f"{name} must be a positive integer.")
    return value


def _load_applications(data_file):
    records = json.loads(data_file.read_text(encoding="utf-8"))
    if not isinstance(records, list):
        raise ValueError("The data file must contain a JSON array.")
    return records


def _sort_datetime(record, sort_by):
    application = record["application"]
    field = (
        "lastUpdatedDate"
        if sort_by == "LAST_UPDATED"
        else "applicationSubmissionDate"
    )
    value = application.get(field)
    if not isinstance(value, str):
        raise ValueError(f"application.{field} must be an ISO datetime string.")
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


app = create_app()


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "5000")),
        debug=False,
    )
