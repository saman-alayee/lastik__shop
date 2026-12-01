"""Compare Nexen PDF price list vs live rubberbazar API."""
from __future__ import annotations

import json
import re
import urllib.request
from pathlib import Path

import pymupdf

PDF = Path(r"C:\Users\Dart\Downloads\Telegram Desktop\سبد (4اذر ماه) NEXEN_261201_171820.pdf")
API = "https://rubberbazar.com/api/products?brand=%D9%86%DA%A9%D8%B3%D9%86&limit=50"


def normalize_pattern(value: str) -> str:
    return (
        str(value or "")
        .upper()
        .replace("'", "")
        .replace("’", "")
        .replace("N-BLUE", "NBLUE")
        .replace("N BLUE", "NBLUE")
        .replace("NF SUPREME", "NFERA SUPREME")
        .replace("NFERA  SUPREME", "NFERA SUPREME")
        .replace("RO-542", "RO542")
        .replace("ROADIAN 542", "RO542")
        .replace("ROADIAN HTX RH5", "ROHTX")
        .replace("ROHTX", "ROHTX")
        .replace(" ", "")
        .strip()
    )


def parse_pdf_rows():
    doc = pymupdf.open(PDF)
    rows = []
    for page in doc:
        tables = page.find_tables()
        for table in tables.tables:
            for raw in table.extract():
                if not raw or not raw[0] or not str(raw[0]).isdigit():
                    continue
                size = str(raw[1] or "").replace(" ", "").upper()
                pattern = str(raw[2] or "").strip()
                year = int(str(raw[4]).strip()) if str(raw[4] or "").strip().isdigit() else None
                price_rial = int(re.sub(r"[^\d]", "", str(raw[6] or "0")) or 0)
                rows.append(
                    {
                        "row": int(raw[0]),
                        "size": size,
                        "pattern": pattern,
                        "year": year,
                        "price_rial": price_rial,
                        "price_toman": price_rial // 10,
                    }
                )
    return rows


def fetch_site():
    req = urllib.request.Request(API, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.loads(r.read().decode("utf-8"))
    data = payload.get("data") or payload
    products = data.get("products") if isinstance(data, dict) else data
    return products or []


def main():
    pdf_rows = parse_pdf_rows()
    products = fetch_site()
    print(f"PDF rows={len(pdf_rows)} site nexen products={len(products)}")

    ok = 0
    mismatch = []
    missing = []

    for row in pdf_rows:
        matches = []
        for p in products:
            size = str(p.get("tireSizeLabel") or "").replace(" ", "").upper()
            if size != row["size"]:
                continue
            pat = normalize_pattern(p.get("tirePattern") or "")
            want = normalize_pattern(row["pattern"])
            # soft pattern match for NFERA family / NPRIZ / etc
            if want in pat or pat in want or want[:5] == pat[:5]:
                matches.append(p)
        if not matches:
            # fallback size-only if unique
            size_matches = [
                p
                for p in products
                if str(p.get("tireSizeLabel") or "").replace(" ", "").upper() == row["size"]
            ]
            matches = size_matches

        if not matches:
            missing.append(row)
            continue

        # prefer year match
        year_matches = [p for p in matches if p.get("tireYear") == row["year"]]
        chosen = year_matches[0] if year_matches else matches[0]
        site_price = int(chosen.get("effectivePrice") or chosen.get("price") or 0)
        pdf_toman = row["price_toman"]
        same = site_price == pdf_toman
        status = "OK" if same else "DIFF"
        if same:
            ok += 1
        else:
            mismatch.append((row, chosen, site_price, pdf_toman))
        print(
            f"{status} #{row['row']} {row['size']} {row['pattern']} {row['year']} "
            f"pdf={pdf_toman:,} site={site_price:,} "
            f"({chosen.get('tirePattern')} y={chosen.get('tireYear')})"
        )

    print("---")
    print(f"MATCH {ok}/{len(pdf_rows)}")
    print(f"DIFF {len(mismatch)}")
    print(f"MISSING {len(missing)}")
    for row in missing:
        print(f"  MISS #{row['row']} {row['size']} {row['pattern']} {row['price_toman']:,}")


if __name__ == "__main__":
    main()
