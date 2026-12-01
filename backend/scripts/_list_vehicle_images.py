from pathlib import Path
import sqlite3

candidates = [
    Path("prisma/dev.db"),
    Path("dev.db"),
    Path("../backend/prisma/dev.db"),
]
root = Path(__file__).resolve().parents[1]
for c in [root / "prisma" / "dev.db", root / "dev.db"]:
    if c.exists():
        db = c
        break
else:
    raise SystemExit("db not found")

con = sqlite3.connect(db)
print("DB", db)
print("BRANDS")
for (b,) in con.execute(
    "select distinct tireBrand from Product where isActive=1 and tireBrand is not null order by 1"
):
    print(" ", b)
print("MODELS")
for row in con.execute(
    """
    select m.slug, v.slug, v.name, v.image, m.logo
    from VehicleModel v
    join VehicleMake m on m.id=v.makeId
    where v.isActive=1
    order by m.sortOrder, v.sortOrder
    """
):
    print("|".join("" if x is None else str(x) for x in row))
