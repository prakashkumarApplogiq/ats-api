from __future__ import annotations

import os
import sqlite3


def main() -> None:
    db_path = os.path.join(os.getcwd(), "ats.db")
    con = sqlite3.connect(db_path)
    cur = con.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    tables = [r[0] for r in cur.fetchall()]
    print(tables)


if __name__ == "__main__":
    main()

