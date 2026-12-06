"""
JC2001 Smart Study Assistant System PoC MVP
Main FastAPI Application Entrypoint
"""

import logging
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.app.config import settings
from backend.app.routers.health import router as health_router
from backend.app.routers.quiz import router as quiz_router
from backend.app.routers.diagnose import router as diagnose_router
from backend.app.routers.reports import router as reports_router
from backend.app.routers.auth import router as auth_router
from backend.app.routers.retrieval import router as retrieval_router
from backend.app.routers.suggestions import router as suggestions_router
from backend.app.routers.workspace import router as workspace_router

# Configure root logger
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("smartstudy_api")

def create_app() -> FastAPI:
    """FastAPI application factory."""
    application = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        description="JC2001 Smart Study Assistant System (智学罗盘) PoC MVP API Service"
    )

    # Allow the local app and known local development servers, never arbitrary websites.
    local_origins = [f'http://{host}:{port}' for host in ('localhost', '127.0.0.1')
                     for port in {settings.PORT, 3000, 5500}]
    application.add_middleware(
        CORSMiddleware,
        allow_origins=local_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )
    application.add_middleware(TrustedHostMiddleware, allowed_hosts=['127.0.0.1', 'localhost'])

    @application.exception_handler(RequestValidationError)
    async def safe_validation_error(request, error):
        # FastAPI's default includes input values, potentially echoing a key/password.
        return JSONResponse(status_code=422, content={'detail': [
            {key: item[key] for key in ('type', 'loc', 'msg') if key in item}
            for item in error.errors()
        ]})

    @application.middleware("http")
    async def fresh_frontend(request, call_next):
        origin = request.headers.get('origin')
        if request.url.path.startswith('/api/') and (
            (origin is not None and origin not in local_origins)
            or request.headers.get('sec-fetch-site') == 'cross-site'
        ):
            response = JSONResponse(status_code=403, content={'detail': '不允许外部网站访问本机学习服务。'})
        else:
            response = await call_next(request)
        response.headers.setdefault('Cache-Control', 'no-store, max-age=0')
        response.headers.update({
            'Pragma': 'no-cache', 'Expires': '0',
            'X-Content-Type-Options': 'nosniff', 'X-Frame-Options': 'DENY',
            'Referrer-Policy': 'no-referrer',
            'Content-Security-Policy': "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; connect-src 'self' https:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
        })
        return response

    # 2. Register /api endpoints
    application.include_router(health_router, prefix="/api")
    application.include_router(quiz_router, prefix="/api")
    application.include_router(diagnose_router, prefix="/api")
    application.include_router(reports_router, prefix="/api")
    application.include_router(auth_router, prefix="/api")
    application.include_router(retrieval_router, prefix="/api")
    application.include_router(suggestions_router, prefix="/api")
    application.include_router(workspace_router, prefix="/api")


    # 3. Mount frontend static directory at root / for single-port instant preview
    frontend_dir = settings.FRONTEND_DIR
    if frontend_dir.exists() and frontend_dir.is_dir():
        logger.info(f"Mounting static frontend directory from: {frontend_dir}")
        application.mount(
            "/",
            StaticFiles(directory=str(frontend_dir), html=True),
            name="frontend"
        )
    else:
        logger.warning(f"Frontend directory not found at {frontend_dir}; skipping static mount.")

    return application


app = create_app()
