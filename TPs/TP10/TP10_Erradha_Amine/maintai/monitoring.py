"""Journal JSON de chaque requête : méthode, route, code, durée."""
import json
import logging
import time

log = logging.getLogger("maintai.requests")


async def log_requests(request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    log.info(json.dumps({"method": request.method, "path": request.url.path,
                         "status": response.status_code,
                         "ms": round(1000 * (time.perf_counter() - start), 1)}))
    return response


if not log.handlers:  # sans handler, les messages INFO seraient perdus
    log.addHandler(logging.StreamHandler())
    log.setLevel(logging.INFO)
