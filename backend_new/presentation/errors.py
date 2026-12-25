"""One shape for every error: {"error": {"code", "message", "fields"?}}. Details stay in the server log."""
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from ..business.fps_check import UnknownName
from ..business.problems import Problem
from ..business.shop_pages import NotFound
from ..business.startup import DatabaseUnavailable
from ..config import log

HTTP_CODES = {404: "not_found", 405: "method_not_allowed"}
PROBLEMS = {"signed_out": 401, "wrong_login": 401, "blocked": 403, "not_allowed": 403, "shop_closed": 403, "phone_unchecked": 403, "private_limit": 409, "too_many_laptops": 429, "too_many_accounts": 429, "not_yours": 404, "link_invalid": 404, "phone_used": 409,
            "terms_changed": 409, "no_terms": 409, "no_commission": 409, "nothing_changed": 409, "photo_count": 409, "price_changed": 409, "already_reserved": 409, "answered": 409, "too_much": 409,
            "code_unknown": 404, "no_reservation": 404, "too_many_reservations": 429, "photo_size": 413, "too_many_tries": 429}       # the others: 422


def error_response(status, code, message, fields=None, headers=None):
    body = {"code": code, "message": message}
    if fields:
        body["fields"] = fields
    return JSONResponse({"error": body}, status_code=status, headers=headers)


def install(app):
    @app.exception_handler(UnknownName)
    async def unknown_name(_request, e):
        return error_response(422, "unknown_value", str(e))

    @app.exception_handler(Problem)
    async def problem(_request, e):
        return error_response(PROBLEMS.get(e.code, 422), e.code, str(e))

    @app.exception_handler(NotFound)
    async def not_found(_request, e):
        return error_response(404, "not_found", str(e))

    @app.exception_handler(DatabaseUnavailable)
    async def unavailable(_request, e):
        log.error("Database unavailable: %s", e)
        return error_response(503, "unavailable", "The data is unavailable right now. Please try again in a moment.")

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_request, e):
        fields = [{"field": ".".join(str(part) for part in x["loc"][1:]) or "body", "message": x["msg"]}
                  for x in e.errors()]                       # never the submitted values or internals
        if any(x["type"] == "json_invalid" for x in e.errors()):
            fields = [{"field": "body", "message": "The body is not valid JSON."}]
        return error_response(422, "validation_error", "Some values are missing or not allowed.", fields)

    @app.exception_handler(HTTPException)
    async def http_error(_request, e):
        return error_response(e.status_code, HTTP_CODES.get(e.status_code, "request_error"), str(e.detail), headers=e.headers)

    @app.exception_handler(Exception)
    async def server_error(_request, _e):                   # the traceback stays in the server log
        return error_response(500, "internal_error", "Something went wrong on the server.")
