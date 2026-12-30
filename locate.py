"""Real coordinates for a queue project: EIA-860M plant (same state, county, name, technology), else the OSM substation
named as its point of interconnection. No match = no pin; nothing is estimated."""
import json, math, re
import xl

GENERIC = r"\b(solar|storage|battery|energy|project|center|centre|farm|park|llc|inc|bess|ess|facility|generating|generation|station|power|plant|hybrid|pv|wind|the)\b"
TECH = {"Solar": "Solar", "Battery": "Batter", "Wind Turbine": "Wind", "Natural Gas": "Natural Gas",
        "Geothermal": "Geothermal", "Water": "Hydro", "Pumped-Storage hydro": "Hydro", "Nuclear": "Nuclear", "Biofuel": "Biomass"}


def core(s):
    s = re.sub(r"\(.*?\)", " ", s.lower())
    return " ".join(re.sub(GENERIC, " ", re.sub(r"[^a-z0-9 ]", " ", s)).split())


def sub_name(s):
    s = re.sub(r"\(.*?\)", " ", s.lower())
    s = re.sub(r"\b\d+(\.\d+)?\s*kv\b|\b(substation|switching station|switchyard|sw\.? ?sta(tion)?|switch|bus|sub|station|pp|power plant)\b", " ", s)
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", s).split())


def near(a, b, deg):
    return math.hypot(a[0] - b[0], a[1] - b[1]) <= deg


plants = {}
for sheet, rows in xl.sheets("geo/eia860m.xlsx"):
    if sheet not in ("Operating", "Planned"): continue
    h = {k: i for i, k in enumerate(rows[2])}
    for r in rows[3:]:
        r += [""] * (len(rows[2]) - len(r))
        try: pos = (float(r[h["Latitude"]]), float(r[h["Longitude"]]))
        except ValueError: continue
        k = (r[h["Plant State"]], r[h["County"]].upper(), core(r[h["Plant Name"]]))
        p = plants.setdefault(k, {}).setdefault(r[h["Plant ID"]], {"pos": pos, "name": r[h["Plant Name"]], "tech": ""})
        p["tech"] += r[h["Technology"]] + ";"

subs = {}
for e in json.load(open("geo/osm_substations.json", encoding="utf-8"))["elements"]:
    c = e.get("center", e)
    subs.setdefault(sub_name(e["tags"]["name"]), []).append((c["lat"], c["lon"]))


def locate(name, county, state, fuels, poi, centre):
    """-> (lat, lon, 'plant'|'substation', matched name) or (None, reason)."""
    hits = [p for p in plants.get((state, county, core(name)), {}).values()
            if core(name) and any(TECH.get(f, "~") in p["tech"] for f in fuels)]
    if len(hits) == 1:
        return (*hits[0]["pos"], "plant", hits[0]["name"]), ""
    if re.search(r"\w\s*[-–]\s*[A-Za-z]|\b(line|tap)\b", poi, re.I):
        return None, "connects to a line, not a substation"
    key = sub_name(poi)
    found = [s for s in subs.get(key, []) if key and near(s, centre, 1.5)]
    if not found: return None, "substation not found in OpenStreetMap"
    if not all(near(found[0], s, .02) for s in found): return None, "several substations share this name"
    return (*found[0], "substation", poi), ""


assert core("Tule Wind Energy Center") == "tule" and sub_name("Devers Substation 230kV Bus") == "devers"
