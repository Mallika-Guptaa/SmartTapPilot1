import logging
import httpx
import globals
# from globals import smarttap_relay_logger as logger
from flask import Blueprint, Response, jsonify, request

# smarttap_relay.py: This module acts as a relay for requests to the SmartTap API.
#   It validates incoming requests against a predefined set of allowed methods and paths,
#   forwards valid requests to the SmartTap upstream server, and returns the response back to the client.
#   Unauthorized requests are logged and responded to with an error message.


bp = Blueprint("smarttap_relay", __name__)
SMARTTAP_UPSTREAM = "http://127.0.0.1:8000" # This should be the base URL of the SmartTap upstream server running the SmartTap service. Adjust as necessary.

# Add the exact paths from SmartTap's openapi.json. Currently configured for only the Pilot 1 endpoints. Adjust as necessary for other endpoints.
ALLOWED_REQUESTS = {
    ("GET", "/api/health"),
    ("GET", "/api/ready"),
    ("POST", "/api/query"),
    ("POST", "/api/followup"),
    # ("POST", "/api/confirmation"),
    ("POST", "/api/confirmation/edit"),
    ("POST", "/api/confirmation/confirm"),
}

@bp.route("/smarttap/<path:smarttap_path>", methods=["GET", "POST"])
def relay_smarttap(smarttap_path: str):
    upstream_path = "/" + smarttap_path.lstrip("/")
    request_key = (request.method.upper(), upstream_path)
    globals.smarttap_relay_logger.info(f"smarttap_relay: SmartTap relay request: {request.method} {upstream_path}")

    # Check to make sure the request is allowed based on method and path
    if request_key not in ALLOWED_REQUESTS:
        globals.smarttap_relay_logger.warning(f"smarttap_relay: Unauthorized SmartTap request: {request.method} {upstream_path}")
        return jsonify({
            "error": "SmartTap endpoint is not allowed",
            "method": request.method,
            "path": upstream_path,
        }), 404

    
    upstream_url = f"{SMARTTAP_UPSTREAM}{upstream_path}"
    # globals.smarttap_relay_logger.info(f"smarttap_relay: Relaying request to SmartTap upstream URL: {upstream_url}")

    request_headers = {
        "Accept": request.headers.get("Accept", "application/json"),
        "Content-Type": request.headers.get(
            "Content-Type",
            "application/json",
        ),
    }
    # globals.smarttap_relay_logger.info(f"smarttap_relay: Request headers for upstream request: {request_headers}")

    try:
        with httpx.Client(
            timeout=httpx.Timeout(300.0, connect=5.0)
        ) as client:
            upstream_response = client.request(
                method=request.method,
                url=upstream_url,
                params=request.args,
                content=request.get_data(),
                headers=request_headers,
            )
    except httpx.RequestError as exc:
        globals.smarttap_relay_logger.exception("smarttap_relay: SmartTap upstream request failed")

        return jsonify({
            "error": "SmartTap backend is unavailable",
            "detail": str(exc),
        }), 502
    
    response_headers = {}

    for header_name in (
        "Content-Type",
        "Content-Disposition",
        "Cache-Control",
        "X-Request-ID",
    ):
        value = upstream_response.headers.get(header_name)

        if value:
            response_headers[header_name] = value

    globals.smarttap_relay_logger.info(f"smarttap_relay: Upstream response status: {upstream_response.status_code}")
    # globals.smarttap_relay_logger.info(f"smarttap_relay: Upstream response headers: {response_headers}")
    # globals.smarttap_relay_logger.info(f"smarttap_relay: Upstream response content: {upstream_response.content.decode('utf-8', errors='replace')}")

    return Response(
        upstream_response.content,
        status=upstream_response.status_code,
        headers=response_headers,
    )