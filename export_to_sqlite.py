"""
Copy every table from the MySQL database (bincom_test) into a single SQLite
file, bincom.sqlite3, so the site can be hosted where MySQL isn't available
(for example, a free PythonAnywhere account).

Run it on your PC while MySQL is running in XAMPP:
    python export_to_sqlite.py

It uses the same DB_* settings as Django (default: root, no password, localhost).
"""
import os
import sqlite3
from pathlib import Path

import pymysql

OUT = Path(__file__).resolve().parent / "bincom.sqlite3"

src = pymysql.connect(
    host=os.environ.get("DB_HOST", "localhost"),
    port=int(os.environ.get("DB_PORT", "3306")),
    user=os.environ.get("DB_USER", "root"),
    password=os.environ.get("DB_PASSWORD", ""),
    database=os.environ.get("DB_NAME", "bincom_test"),
    charset="utf8mb4",
)
if OUT.exists():
    OUT.unlink()
dst = sqlite3.connect(OUT)


def sqlite_type(mysql_type):
    t = mysql_type.lower()
    if "int" in t:
        return "INTEGER"
    if any(x in t for x in ("float", "double", "decimal")):
        return "REAL"
    return "TEXT"


with src.cursor() as cur:
    cur.execute("SHOW TABLES")
    tables = [row[0] for row in cur.fetchall()]

    for table in tables:
        cur.execute(f"SHOW COLUMNS FROM `{table}`")
        cols = cur.fetchall()  # (Field, Type, Null, Key, Default, Extra)
        col_defs = []
        for name, ctype, _null, key, _default, extra in cols:
            if key == "PRI" and "auto_increment" in extra:
                col_defs.append(f'"{name}" INTEGER PRIMARY KEY AUTOINCREMENT')
            else:
                col_defs.append(f'"{name}" {sqlite_type(ctype)}')
        dst.execute(f'CREATE TABLE "{table}" ({", ".join(col_defs)})')

        cur.execute(f"SELECT * FROM `{table}`")
        rows = cur.fetchall()
        if rows:
            marks = ", ".join("?" for _ in cols)
            clean = [tuple(str(v) if hasattr(v, "isoformat") else v for v in r) for r in rows]
            dst.executemany(f'INSERT INTO "{table}" VALUES ({marks})', clean)
        print(f"{table}: {len(rows)} rows")

dst.commit()
dst.close()
src.close()
print(f"\nDone. Created {OUT.name}")
