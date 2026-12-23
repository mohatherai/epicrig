"""One shape for every /api/v1 error: {"error": {"code", "message", "fields"?}}. Details stay in the server log."""
from fastapi.exception_handlers import http_exception_handler, request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

HTTP_CODES = {404: "not_found", 405: "method_not_allowed"}


class ApiError(Exception):
    """Raised by /api/v1 routes."""

    def __init__(self, status, code, message):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


def error_response(status, code, message, fields=None, headers=None):
    body = {"code": code, "message": message}
    if fields:
        body["fields"] = fields
    return JSONResponse({"error": body}, status_code=status, headers=headers)


def _is_v1(request):
    return request.url.path.startswith("/api/v1/")


def install(app, routers):
    """Add the handlers. routers: the API's own routers, used to tell a wrong method from an unknown path."""

    def allowed_methods(path):
        routes = [route for router in routers for route in router.routes]
        return sorted({m for r in routes if getattr(r, "methods", None) and r.path_regex.match(path) for m in r.methods})

    @app.exception_handler(ApiError)
    async def api_error(_request, e):
        return error_response(e.status, e.code, e.message)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request, e):
        if not _is_v1(request):
            return await request_validation_exception_handler(request, e)
        fields = [{"field": ".".join(str(part) for part in x["loc"][1:]) or "body", "message": x["msg"]}
                  for x in e.errors()]                       # never the submitted values or internals
        if any(x["type"] == "json_invalid" for x in e.errors()):
            fields = [{"field": "body", "message": "The body is not valid JSON."}]
        return error_response(422, "validation_error", "Some values are missing or not allowed.", fields)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request, e):
        # The page's static files are mounted at "/", which would answer a wrong method with 404 (or 405 for
        # a path that does not exist). Under /api/ the status is decided by the API's own routes.
        if e.status_code in (404, 405) and request.url.path.startswith("/api/"):
            allowed = allowed_methods(request.url.path)
            if allowed and request.method not in allowed:
                headers = {"Allow": ", ".join(allowed)}
                if _is_v1(request):
                    return error_response(405, "method_not_allowed", f"Use {headers['Allow']} for this path.", headers=headers)
                return JSONResponse({"detail": "Method Not Allowed"}, status_code=405, headers=headers)
            if not allowed:
                e = StarletteHTTPException(404)
        if not _is_v1(request):
            return await http_exception_handler(request, e)
        return error_response(e.status_code, HTTP_CODES.get(e.status_code, "request_error"), str(e.detail))

    @app.exception_handler(Exception)
    async def server_error(_request, _e):                   # the traceback stays in the server log
        return error_response(500, "internal_error", "Something went wrong on the server.")
