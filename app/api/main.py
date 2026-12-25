from fastapi import FastAPI

from app.api.routes.accounts_routes import router as router_account
from app.api.routes.admin_routes import router as admim_router
from app.api.routes.exception_handlers import register_exception_handlers
from app.api.routes.health_routes import router as router_health
from app.api.routes.statement_routes import router as router_statement
from app.api.routes.transaction_routes import router as router_transaction
from app.api.routes.user_routes import router as router_user
from app.config.settings import settings
from app.core.lifespan import lifespan
from app.core.logging_config import setup_logging
from app.middleware.logging_middleware import logging_middleware
from app.middleware.rate_limiter import RateLimitMiddleware

setup_logging()


def create_app() -> FastAPI:
    app = FastAPI(
        title="API SistemaBanco",
        version="1.0.7",
        debug=settings.DEBUG,
        lifespan=lifespan,
    )

    app.include_router(router_user)
    app.include_router(router_account)
    app.include_router(router_transaction)
    app.include_router(router_statement)
    app.include_router(router_health)
    app.include_router(admim_router)

    register_exception_handlers(app)

    # Último middleware registrado é o mais externo: até bloqueios de
    # rate limit precisam de request ID e log de acesso.
    app.add_middleware(RateLimitMiddleware)
    app.middleware("http")(logging_middleware)

    return app


app = create_app()
