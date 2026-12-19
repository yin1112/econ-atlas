from io import BytesIO
from python_calamine import CalamineWorkbook

URL = "https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/CMO-Historical-Data-Monthly.xlsx"
PRODUCTS = {"Crude oil, Brent":("BRENT","($/bbl)"),"Natural gas, US":("GAS_US","($/mmbtu)"),
            "Gold":("GOLD","($/troy oz)"),"Copper":("COPPER","($/mt)"),"Maize":("MAIZE","($/mt)")}


def prices(table,products):
    for name,(code,unit) in products.items():
        col = table[4].index(name)
        if table[5][col]!=unit or table[4].count(name)!=1:
            raise ValueError("Pink Sheet 列或单位异常")
        for row in table[6:]:
            if row[col] not in ("","…","..",None):
                yield code,"WLD",row[0].replace("M","-"),row[col]


def parse(content):
    workbook = CalamineWorkbook.from_filelike(BytesIO(content))
    return prices(workbook.get_sheet_by_name("Monthly Prices").to_python(),PRODUCTS)
