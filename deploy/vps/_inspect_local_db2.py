import sqlite3
from pathlib import Path

c = sqlite3.connect("backend/prisma/dev.db")
print("tables", [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")])
for t in ("brands", "Brand", "categories", "products", "product_images", "sliders"):
    try:
        print(t, c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])
    except Exception as e:
        print(t, "ERR", e)

cols = [r[1] for r in c.execute("PRAGMA table_info(products)")]
print("product cols", cols)
print("sample products", c.execute("SELECT id, name, slug FROM products LIMIT 3").fetchall())
img_cols = [r[1] for r in c.execute("PRAGMA table_info(product_images)")]
print("image cols", img_cols)
print("sample images", c.execute("SELECT * FROM product_images LIMIT 3").fetchall())
print("brands sample", c.execute("SELECT * FROM brands LIMIT 3").fetchall())
c.close()
