import json
import re
import urllib.parse
import urllib.request


def norm_size(s: object) -> str:
    return re.sub(r"\s+", "", str(s or "").upper())


def norm_pattern(p: object) -> str:
    s = str(p or "").upper()
    s = s.replace("'", "").replace("’", "").replace("`", "")
    s = s.replace("N-BLUE", "NBLUE").replace("N BLUE", "NBLUE")
    s = s.replace("NFERA-", "NFERA ").replace("NF SUPREME", "NFERA SUPREME")
    s = s.replace("ROADIAN HTX RH5", "ROHTX").replace("ROADIAN HTX", "ROHTX")
    s = s.replace("ROADIAN 542", "RO542").replace("RO-542", "RO542").replace("RO 542", "RO542")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def pattern_match(want: str, have: str) -> bool:
    w = norm_pattern(want)
    h = norm_pattern(have)
    if w == h:
        return True
    if w == "NFERA" and h.startswith("NFERA"):
        return True
    if w == "NPRIZ" and h.startswith("NPRIZ"):
        return True
    if w == "NBLUE HD" and h.startswith("NBLUE HD"):
        return True
    if w == "NBLUE HD PLUS" and h.startswith("NBLUE HD"):
        return True
    if w == "ROHTX" and ("ROHTX" in h or "HTX" in h):
        return True
    if w == "RO542" and ("RO542" in h or "542" in h):
        return True
    if w == "NFERA SUPREME" and "SUPREME" in h:
        return True
    return False


wanted = [
    (1, "245/45R20", "NFERA AU7", 2025),
    (2, "195/45R16", "NBLUE HD PLUS", 2025),
    (3, "205/55R16", "NBLUE HD PLUS", 2025),
    (4, "205/55R17", "NBLUE HD PLUS", 2025),
    (5, "235/55R17", "NFERA", 2025),
    (6, "285/65R17", "ROHTX", 2025),
    (7, "225/45R18", "NPRIZ", 2025),
    (8, "225/50R18", "NPRIZ", 2025),
    (9, "225/55R18", "NPRIZ", 2025),
    (10, "235/40R18", "NFERA", 2025),
    (11, "265/60R18", "NFERA", 2025),
    (12, "275/35R18", "NFERA", 2025),
    (13, "285/60R18", "ROHTX", 2025),
    (14, "225/40R19", "NFERA", 2025),
    (15, "225/55R19", "NFERA SUPREME", 2025),
    (16, "235/50R19", "NFERA SUPREME", 2025),
    (17, "235/55R19", "NFERA SUPREME", 2025),
    (18, "245/40R19", "NFERA", 2025),
    (19, "245/45R19", "NFERA", 2025),
    (20, "195/60R16", "NBLUE HD", 2024),
    (21, "205/60R16", "NBLUE HD", 2024),
    (22, "235/60R16", "NBLUE HD PLUS", 2024),
    (23, "225/55R17", "CP671", 2024),
    (24, "225/60R17", "NBLUE HD PLUS", 2024),
    (25, "235/50R18", "NFERA SUPREME", 2024),
    (26, "245/60R18", "NFERA SUPREME", 2024),
    (27, "265/60R18", "RO542", 2024),
]


def main() -> None:
    url = "https://rubberbazar.com/api/products?brand=" + urllib.parse.quote("نکسن") + "&limit=100&page=1"
    with urllib.request.urlopen(url, timeout=30) as r:
        products = json.load(r)["data"]["products"]

    site = []
    for p in products:
        site.append(
            {
                "size": norm_size(p.get("tireSizeLabel")),
                "pattern": norm_pattern(p.get("tirePattern")),
                "year": p.get("tireYear"),
                "stock": p.get("stock") or 0,
                "name": p.get("name"),
                "barcode": p.get("barcode"),
            }
        )

    found = []
    missing = []
    year_mismatch = []
    zero_stock = []

    for row, size, pat, year in wanted:
        size_n = norm_size(size)
        cands = [s for s in site if s["size"] == size_n and pattern_match(pat, s["pattern"])]
        if not cands:
            missing.append((row, size, pat, year))
            continue
        best = next((c for c in cands if c["year"] == year), cands[0])
        if best["year"] != year:
            year_mismatch.append((row, size, pat, year, best["year"], best["stock"], best["pattern"]))
        elif best["stock"] <= 0:
            zero_stock.append((row, size, pat, year, best["stock"], best["pattern"]))
        else:
            found.append((row, size, pat, year, best["stock"], best["pattern"], best["year"]))

    print(f"FOUND {len(found)}/{len(wanted)}")
    for x in found:
        print("OK", x)
    print(f"YEAR_DIFF {len(year_mismatch)}")
    for x in year_mismatch:
        print("YEAR", x)
    print(f"ZERO {len(zero_stock)}")
    for x in zero_stock:
        print("ZERO", x)
    print(f"MISSING {len(missing)}")
    for x in missing:
        print("MISS", x)


if __name__ == "__main__":
    main()
