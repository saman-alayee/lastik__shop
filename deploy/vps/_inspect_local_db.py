import sqlite3
from pathlib import Path

for name in ("dev.db", "prod.db"):
    p = Path("backend/prisma") / name
    if not p.exists():
        print(name, "MISSING")
        continue
    c = sqlite3.connect(p)
    tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY 1")]
    print("===", name, "size", p.stat().st_size, "tables", len(tables))
    for t in ("users", "products", "brands", "categories", "orders", "product_images"):
        if t in tables:
            print(" ", t, c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])
    if "users" in tables:
        rows = c.execute(
            "SELECT phone, firstName, lastName, role, isActive FROM users ORDER BY role, phone"
        ).fetchall()
        for r in rows:
            print("  user", r)
    c.close()
