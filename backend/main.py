from pathlib import Path

import duckdb
from fastapi import FastAPI, HTTPException

from .catalog import DB, Catalog, load_catalog


def create_app(db: Path) -> FastAPI:
    app = FastAPI(title="Econ Atlas", version="0.1.0")
    catalog = load_catalog()
    if db.exists():
        with duckdb.connect(str(db), read_only=True) as conn:
            # Keep labels and units paired with the snapshot until the next sync.
            catalog = Catalog.model_validate_json(conn.sql("select catalog_json from indicator").fetchone()[0])

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/regions")
    def regions() -> Catalog:
        return catalog

    @app.get("/api/series/{indicator}/{region}")
    def series(indicator: str, region: str):
        place = next((r for r in catalog.regions if r.code == region), None)
        if not place or indicator != catalog.indicator:
            raise HTTPException(404, "未知指标或地区")
        points, synced_at = [], None
        if db.exists():
            with duckdb.connect(str(db), read_only=True) as conn:
                synced_at = conn.sql("select synced_at from refresh").fetchone()[0]
                rows = conn.execute(
                    "select year, amount from observations where region = ? order by year",
                    [region]).fetchall()
                points = [{"year": year, "value": value} for year, value in rows]
        return {**catalog.model_dump(exclude={"regions"}), "region": place,
                "synced_at": synced_at, "points": points}

    return app


app = create_app(DB)
