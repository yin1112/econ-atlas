import pytest


@pytest.fixture
def rows():
    # World Bank WDI, NY.GDP.MKTP.CD, 2023 (2026-12-16 edition), other years omitted.
    values = {"WLD": 107497875590360, "EAS": 31601141271157.3, "CHN": 18270356654533.2}
    # Growth rates below are synthetic, including contraction and zero.
    growth = [dict(countryiso3code=code, date="2023", value=value,
                   indicator={"id": "NY.GDP.MKTP.KD.ZG"})
              for code, value in zip(values, [0, 2.1, -1.25])]
    return [dict(countryiso3code=code, date="2023", value=value,
                 indicator={"id": "NY.GDP.MKTP.CD"}) for code, value in values.items()] + growth


@pytest.fixture
def db(tmp_path, monkeypatch, rows):
    from backend import sync
    monkeypatch.setattr(sync, "download", lambda catalog: rows)
    return tmp_path / "test.duckdb"
