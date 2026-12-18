import json
from pathlib import Path

import duckdb
from fastapi import FastAPI, HTTPException

from .catalog import DB, Catalog, load_catalog


def create_app(db: Path) -> FastAPI:
    app = FastAPI(title="Econ Atlas", version="0.5.0")
    snapshot = None
    legacy = False
    configured = load_catalog()
    if db.exists():
        with duckdb.connect(str(db), read_only=True) as conn:
            # Keep labels and units paired with the snapshot until the next sync.
            raw = json.loads(conn.sql("select catalog_json from indicator").fetchone()[0])
            legacy = "indicators" not in raw
            if legacy:
                raw = {"regions": raw.pop("regions"), "indicators": [raw]}
            catalog = Catalog.model_validate(raw)
            snapshot = conn.sql("select synced_at from refresh").fetchone()[0]
    else:
        catalog = configured

    exclude_version = {"indicators": {"__all__": {"upstream_date"}}}
    pending = catalog.model_dump(exclude=exclude_version) != configured.model_dump(exclude=exclude_version)

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/regions")
    def regions():
        return {**catalog.model_dump(), "legacy": legacy, "update_available": pending, "synced_at": snapshot,
                "sync_failed": db.with_suffix(".sync-failed").exists()}

    @app.get("/api/series/{indicator}/{region}")
    def series(indicator: str, region: str):
        place = next((r for r in catalog.regions if r.code == region), None)
        metric = next((i for i in catalog.indicators if i.indicator == indicator), None)
        if not place or not metric:
            raise HTTPException(404, "未知指标或地区")
        if not metric.applies(place):
            return {**metric.model_dump(), "region": place, "status": "not_applicable",
                    "synced_at": None, "points": []}
        points, synced_at = [], None
        if db.exists():
            with duckdb.connect(str(db), read_only=True) as conn:
                synced_at = conn.sql("select synced_at from refresh").fetchone()[0]
                query = "select year, amount from observations where region = ?"
                params = [region]
                if not legacy:
                    query += " and indicator = ?"
                    params.append(indicator)
                rows = conn.execute(query + " order by year", params).fetchall()
                points = [{"year": year, "value": value} for year, value in rows]
        return {**metric.model_dump(), "region": place,
                "status": "available" if points else "not_synced",
                "synced_at": synced_at, "points": points}

    return app


app = create_app(DB)
