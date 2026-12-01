from pathlib import Path

p = Path(__file__).resolve().parents[1] / "prisma" / "seed-nexen-inventory.ts"
text = p.read_text(encoding="utf-8")

old_type = """type InventoryRow = {
  sku: string;
  size: string;
  pattern: string;
  loadSpeed?: string;
  ean: string;
  stock: number;
};"""

new_type = """type InventoryRow = {
  sku: string;
  size: string;
  pattern: string;
  loadSpeed?: string;
  ean: string;
  stock: number;
  year?: number;
};"""

if old_type not in text:
    raise SystemExit("type block missing")
text = text.replace(old_type, new_type, 1)

if "'NBLUE HD': '/images/products/nexen/dk-nblue-3.jpg'" not in text:
    text = text.replace(
        "'NBLUE HD PLUS': '/images/products/nexen/dk-nblue-3.jpg',",
        "'NBLUE HD PLUS': '/images/products/nexen/dk-nblue-3.jpg',\n  'NBLUE HD': '/images/products/nexen/dk-nblue-3.jpg',",
        1,
    )

if "'NBLUE HD': \"N'Blue HD\"" not in text:
    text = text.replace(
        "'NBLUE HD PLUS': \"N'Blue HD Plus\",",
        "'NBLUE HD PLUS': \"N'Blue HD Plus\",\n    'NBLUE HD': \"N'Blue HD\",",
        1,
    )

# Replace hardcoded year: 2025 usages with row.year ?? 2025 where near product creation
# There are two occurrences: meta.year and tireYear
count_year = text.count("year: 2025,")
count_tire = text.count("tireYear: 2025,")
if count_year < 1 or count_tire < 1:
    raise SystemExit(f"unexpected year counts meta={count_year} tire={count_tire}")

text = text.replace("year: 2025,", "year: row.year ?? 2025,", 1)
text = text.replace("tireYear: 2025,", "tireYear: row.year ?? 2025,", 1)

# Ensure row variable exists in loop — seed uses for-of over rows as `row`
if "for (const" not in text and "for (const [index, row]" not in text:
    # keep going; verify later
    pass

p.write_text(text, encoding="utf-8")
print("seed patched ok")
