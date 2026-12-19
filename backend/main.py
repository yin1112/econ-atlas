from pathlib import Path

from fastapi import FastAPI

from .catalog import DB, load_catalog
from .platform_api import install


def create_app(db: Path) -> FastAPI:
    app = FastAPI(title="Econ Atlas", version="1.1.0")

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    install(app, db, load_catalog())
    return app


app = create_app(DB)
