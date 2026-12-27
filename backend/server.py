"""One origin for the web app, market utilities and analysis API."""

from pathlib import Path
from fastapi import FastAPI, Request, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from main import app as analytics
from quotes import map_data, company_search
from saved import change, validate_plan
from stress import replay

WEB = Path(__file__).resolve().parents[1] / "web"


def create_app(desktop=False):
    site = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @site.get("/")
    def index():
        return FileResponse(WEB / "index.html", headers={"Cache-Control": "no-store"})

    @site.get("/health")
    def health():
        return {"status": "ok", "storage": "sqlite" if desktop else "browser"}

    @site.exception_handler(ValueError)
    async def bad_request(request, exc):
        return JSONResponse(
            {"error": str(exc)[:180] or "Check request parameters."}, status_code=400
        )

    @site.post("/validate-plan")
    def check(body: dict):
        name, model = validate_plan(body)
        return dict(name=name, parameters=model.model_dump(mode="json"))

    if desktop:

        @site.post("/api/saved")
        def plans(request: Request, body: dict):
            host = request.headers.get("host")
            port = request.scope["server"][1]
            if (
                host not in (f"localhost:{port}", f"127.0.0.1:{port}")
                or request.headers.get("origin") != "http://" + host
                or request.headers.get("content-type", "").split(";")[0]
                != "application/json"
            ):
                raise HTTPException(403)
            return JSONResponse(change(body), headers={"Cache-Control": "no-store"})

    @site.get("/companies")
    def companies(q: str = Query(min_length=1, max_length=80)):
        try:
            return company_search(q.strip())
        except Exception as exc:
            raise HTTPException(502, "Company search unavailable") from exc

    @site.get("/market-map")
    def market():
        return Response(
            map_data(),
            media_type="application/json",
            headers={"Cache-Control": "no-store"},
        )

    @site.post("/api/stress")
    def stress(body: dict):
        return replay(body)

    site.mount("/api", analytics)
    site.mount("/static", StaticFiles(directory=WEB))
    return site


app = create_app()
