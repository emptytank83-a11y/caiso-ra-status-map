"""CAISO NQC lists 2022-2026 -> resources that were RA qualified, pinned at EIA-860M plants matched by name.
Qualified = on the 'NQC List' tab, not Energy Only, and a value above zero in some month."""
import collections, re
import xl
from locate import plants, core

YEARS = range(2022, 2027)
NOISE = r"\b(unit|units|aggregate|agg|bes|bt|hybrid|gen|sta|plant|power|energy|storage|solar|generating|station|facility|llc|the|hydroelectric|project|power house|ph|no)\b"
TECHS = {"Solar": "Solar", "Batteries": "Storage", "Wind": "Wind", "Natural Gas": "Gas"}


def key(s):
    s = re.sub(NOISE, " ", core(s))
    s = re.sub(r"(\s+(\d+[a-z]?|[ivx]+|[a-z]))+\s*$", "", s.strip())  # trailing unit numbers
    return " ".join(s.split())


def hint(rid, name):
    t = (rid.split("_", 2)[-1] + " " + name).upper()
    if re.search(r"BESS|BES\d?\b|BT\d|BATT|STORAGE", t): return "Batteries"
    if re.search(r"SOL|SR\d|PV", t): return "Solar"
    for pattern, tech in ((r"HYDRO|POWERHOUSE|POWER HOUSE", "Hydro"), (r"BIOGAS|BIOMASS|LANDFILL", "Biomass|Landfill"),
                          (r"PEAKER|COGEN", "Natural Gas"), (r"GEYSERS", "Geothermal")):
        if re.search(pattern, t): return tech
    if re.search(r"WIND|WD\d", t): return "Wind"
    return ""


def num(v):
    try: return float(v)
    except ValueError: return 0.0


index = collections.defaultdict(dict)
for (state, county, _), group in plants.items():
    for pid, p in group.items():
        if state in ("CA", "AZ", "NV"):
            index[key(p["name"])][pid] = dict(p, state=state, county=county.title())


# looser matches checked by eye and found wrong or doubtful: no pin
REJECT = ("SIERRA PACIFIC", "MADERA CANAL", "MADERA CHOWCHILLA", "COACHELLA", "GEYSERS AIDLIN", "GEYSERS CALISTOGA",
          "CHEVRON", "SUMMER WHEAT", "TRANQUILLITY", "PLACERITA CANYON", "GOLETA QFS", "SANTA CRUZ LANDFILL")


def match(rid, name):
    if name.upper().startswith(REJECT): return None
    k = key(name)
    if len(k) < 3: return None
    found = list(index.get(k, {}).values())
    h = hint(rid, name)
    if h: found = [p for p in found if re.search(h, p["tech"])]
    for states in (("CA",), ("AZ", "NV")):
        s = [p for p in found if p["state"] in states]
        if len(s) == 1: return s[0]
        if s: return None  # ambiguous: no pin
    pre = {pid: p for q, g in index.items() if len(min(q, k, key=len)) >= 6 and (q.startswith(k + " ") or k.startswith(q + " "))
           for pid, p in g.items() if p["state"] == "CA" and (not h or re.search(h, p["tech"]))}
    return next(iter(pre.values())) if len(pre) == 1 else None


def source(tech):
    have = [label for word, label in TECHS.items() if word in tech]
    for base in ("Solar", "Wind"):
        if base in have: return base + (" + storage" if "Storage" in have else "")
    if have: return have[0]
    return "Other (geothermal, hydro, etc.)"


def load():
    res = {}
    for y in YEARS:
        rows = next(r for s, r in xl.sheets(f"nqc/nqc{y}.xlsx") if "NQC List" in s)
        h = {c: i for i, c in enumerate(rows[0])}
        assert "Deliverability Status" in h and rows[0][11] == "SEP", f"{y} layout changed"
        for r in rows[1:]:
            r = r + [""] * (len(rows[0]) - len(r))
            rid, status = r[0].strip(), r[h["Deliverability Status"]].strip()
            if not rid or "PDR" in rid + r[2].upper() or status == "EO" or max(map(num, r[3:15])) <= 0: continue
            d = res.setdefault(rid, {"id": rid, "years": []})
            d["years"].append(y)
            d.update(name=r[2].strip(), area=r[1].strip(), status=status, sep=round(num(r[11]), 2))  # latest year wins
    for d in res.values():
        p = match(d["id"], d["name"])
        if p:
            d.update(lat=p["pos"][0], lon=p["pos"][1], match=p["name"], loose=key(d["name"]) != key(p["name"]), county=p["county"], state=p["state"], src=source(p["tech"]))
    return list(res.values())


assert key("Alta Wind 11") == "alta" and key("ALAMITOS GEN STA. UNIT 3") == "alamitos"
if __name__ == "__main__":
    R = load()
    m = [d for d in R if "lat" in d]
    print(len(R), "qualified |", len(m), "mapped |", len({d["match"] for d in m}), "plants | in 2026:", sum(2026 in d["years"] for d in R))
    print(collections.Counter(d["status"] for d in R))
    for d in m[::12]: print(d["name"], "->", d["match"], d["county"], d["src"])
    print("UNMATCHED", [d["name"] for d in R if "lat" not in d][::15])
