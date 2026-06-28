from fastapi import FastAPI

from app.config import get_settings
from app.routes import debug, deliveries, endpoints, events


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="A webhook delivery platform for learning backend engineering.",
)

app.include_router(endpoints.router)
app.include_router(events.router)
app.include_router(deliveries.router)
app.include_router(debug.router)


@app.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    return {
        "status": "ok",
        "service": settings.app_name,
        "environment": settings.environment,
    }
