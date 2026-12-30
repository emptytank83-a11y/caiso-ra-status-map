"""CAISO queue report (+ 2024/2025 TPD results) -> ra_map.html: projects with Full/Partial deliverability, coloured by source.
Pins only at matched real coordinates (locate.py); the rest go to ra_unmapped.csv."""
import csv, datetime, json, re
import nqc
import xl
from locate import locate

# approximate county centroids (lat, lon)
C = {k: v for k, v in (l.split(":") for l in """ALAMEDA:37.65,-121.9
CALAVERAS:38.2,-120.55
CLARK:36.2,-115.0
CLARK/NYE:36.2,-115.7
COLUSA:39.18,-122.24
CONTRA COSTA:37.92,-121.95
FRESNO:36.76,-119.65
IMPERIAL:33.04,-115.35
INYO:36.5,-117.4
KERN:35.34,-118.73
KINGS:36.08,-119.82
L.A:34.32,-118.22
LOS ANGELES:34.32,-118.22
LA PAZ:33.73,-113.98
LAKE:39.1,-122.75
MADERA:37.22,-119.76
MARICOPA:33.35,-112.49
MERCED:37.19,-120.72
MONTEREY:36.22,-121.24
NAPA:38.5,-122.33
NYE:36.6,-116.2
ORANGE:33.7,-117.76
RIVERSIDE:33.73,-115.99
SACRAMENTO:38.45,-121.34
SAN BENITO:36.61,-121.08
SAN BERNARDINO:34.84,-116.18
SAN DIEGO:33.03,-116.74
SAN FRANCISCO:37.76,-122.44
SAN JOAQUIN:37.93,-121.27
SAN LUIS OBISPO:35.38,-120.4
SAN MATEO:37.43,-122.33
SANTA CLARA:37.23,-121.7
SANTA CRUZ:37.06,-122.0
SOLANO:38.27,-121.94
SONOMA:38.53,-122.89
STANISLAUS:37.56,-121.0
TULARE:36.22,-118.8
TUOLUMNE:38.03,-119.95
VENTURA:34.45,-119.08
YUMA:32.77,-113.9
BAJA CALIFORNIA:32.45,-115.9
TECATE:32.55,-116.63""".split("\n"))}


def year(v):
    try: return (datetime.date(1899, 12, 30) + datetime.timedelta(days=float(v))).year
    except ValueError: return None


def source(fuels):
    f = {x for x in fuels if x}
    b = "Battery" in f
    for fuel, label in (("Solar", "Solar"), ("Wind Turbine", "Wind"), ("Natural Gas", "Gas")):
        if fuel in f:
            return label + (" + storage" if b and label != "Gas" else "")
    return "Storage" if f == {"Battery"} else "Other (geothermal, hydro, etc.)"


tpd = {}
for y in (2024, 2025):
    for _, rows in xl.sheets(f"tpd{y}.xlsx"):
        for r in rows:
            r += [""] * 5
            if r[2].strip() not in list("ABCD"): continue
            won = r[3].startswith(("FCDS", "PCDS")) if y == 2024 else float(r[4] or 0) > 0
            if won: tpd.setdefault(r[1].split("\n")[0].strip(), set()).add(y)

out, unplaced = [], []
for sheet, rows in xl.sheets("publicqueuereport.xlsx"):
    if "Withdrawn" in sheet: continue
    done = "Completed" in sheet
    h = {k.replace("\n", " "): i for i, k in enumerate(rows[3])}
    for r in rows[4:]:
        r += [""] * (len(rows[3]) - len(r))
        g = lambda k: r[h[k]].strip() if k in h else ""
        status = g("Full Capacity, Partial or Energy Only (FC/P/EO)")
        if status not in ("Full Capacity", "Partial Capacity"): continue
        county = g("County").upper()
        online = year(g("Actual On-line Date" if done else "Current On-line Date"))
        applied = year(g("Queue Date"))
        won = sorted(tpd.get(g("Queue Position"), []))
        fuels = [g(f"Fuel-{i}") for i in (1, 2, 3)]
        centre = tuple(map(float, C[county].split(","))) if county in C else (0, 0)
        hit, why = locate(g("Project Name"), county, g("State"), fuels, g("Station or Transmission Line"), centre)
        recent = bool(won or (applied or 0) >= 2022 or (done and (online or 0) >= 2022))
        if not hit:
            unplaced.append([g("Project Name"), g("Queue Position"), float(g("Net MWs to Grid") or 0), county.title(), g("Station or Transmission Line"), recent, why])
            continue
        out.append({"name": g("Project Name"), "q": g("Queue Position"), "src": source(fuels),
                    "mw": float(g("Net MWs to Grid") or 0), "status": status, "stage": "Online" if done else "In queue",
                    "county": county.title(), "state": g("State"), "poi": g("Station or Transmission Line"),
                    "online": online, "applied": applied, "tpd": won,
                    "recent": recent,
                    "cert": "Operating" if done else "Allocated, not yet operating" if g("TPD Allocation Group") or g("TPD Allocation Percentage") else "Unconfirmed: no allocation recorded", "lat": hit[0], "lon": hit[1], "at": hit[2], "match": hit[3]})

assert len(out) + len(unplaced) > 300 and all(32 < p["lat"] < 43 for p in out), "queue report layout changed"
with open("ra_unmapped.csv", "w", newline="", encoding="utf-8") as fh:
    csv.writer(fh).writerows([["name", "queue", "mw", "county", "poi", "last_5_years", "why_not_mapped"]] + unplaced)
Q = nqc.load()
NQ = [d for d in Q if "lat" in d]
with open("nqc_unmapped.csv", "w", newline="", encoding="utf-8") as fh:
    csv.writer(fh).writerows([["resource_id", "name", "local_area", "status", "years"]] + [[d["id"], d["name"], d["area"], d["status"], " ".join(map(str, d["years"]))] for d in Q if "lat" not in d])
open("ra_map.html", "w", encoding="utf-8").write("""<!doctype html><meta charset="utf-8"><title>CAISO RA qualified plants and deliverability status</title><meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"><script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>html,body{margin:0;height:100%;font:13px system-ui}#map{height:100%}
#panel{max-height:85vh;overflow:auto;position:absolute;z-index:1000;top:10px;right:10px;background:#fff;color:#111;padding:10px 12px;border-radius:8px;box-shadow:0 1px 8px #0004;width:260px}
label{display:block;margin:3px 0}i{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:5px}select,input[type=search]{width:100%;margin:4px 0;box-sizing:border-box}</style>
<div id="map"></div><div id="panel"><b>CAISO RA map</b><select id="view"><option value="nqc">RA qualified plants (CAISO NQC list)</option><option value="q">Deliverability: Full or Partial (queue report)</option></select>
<p id="totals"></p>
<div id="nqcbox"><select id="yr"><option value="">Any year 2022 to 2026</option><option>2026</option><option>2025</option><option>2024</option><option>2023</option><option>2022</option></select>
<small><p>RA qualified = on CAISO's Net Qualifying Capacity list with a value above zero and not Energy Only. It does not show who has an RA contract. Demand response is left out.</p></small></div>
<div id="qbox"><select id="st"><option value="">Full and Partial</option><option>Full Capacity</option><option>Partial Capacity</option></select><p><small><b>Not all of these earn RA today.</b> Only operating projects can. For projects still in the queue the status depends on being built and on any required grid upgrades. Unofficial, check CAISO before relying on it.</small></p><select id="cert_"><option value="">Any stage</option><option>Operating</option><option>Allocated, not yet operating</option><option>Unconfirmed: no allocation recorded</option></select>
<select id="period"><option value="recent">Last 5 years (approximate)</option><option value="all">All current holders</option>
<option value="online">Came online 2022 or later</option><option value="tpd">Won capacity in 2024 or 2025</option></select>
</div><input type="search" id="box" placeholder="Search name, county, substation">
<div id="legend"></div><p id="count"></p><small>White edge = EIA plant location. Black dashed edge = connection substation, not the project site. Projects without a match are not shown (see ra_unmapped.csv). Circle size = MW. RA view pins are EIA plant locations matched by name; unmatched ones are counted and listed in nqc_unmapped.csv. Queue view does not have the date status was granted. Sources: CAISO NQC lists 2022-2026 and public queue report, EIA 860M.</small></div>
<script>
const P=__DATA__;
const N=__NQC__, NT=__TOTAL__;
const COL={"Solar":"#eda100","Solar + storage":"#eb6834","Storage":"#4a3aa7","Wind":"#2a78d6","Wind + storage":"#1baf7a","Gas":"#e34948","Other (geothermal, hydro, etc.)":"#777"};
const map=L.map('map').setView([36.2,-118.5],6), layer=L.layerGroup().addTo(map);
const tile=(u,a)=>L.tileLayer(u,{attribution:a,maxZoom:18});
const sat=L.layerGroup([tile('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}','Imagery &copy; Esri, Maxar, Earthstar Geographics'),tile('https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}','')]).addTo(map);
L.control.layers({Satellite:sat,Street:tile('https://tile.openstreetmap.org/{z}/{x}/{y}.png','&copy; OpenStreetMap')},null,{position:'bottomleft',collapsed:false}).addTo(map);
const esc=s=>String(s??'').replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
legend.innerHTML=Object.entries(COL).map(([k,c])=>`<label><input type="checkbox" checked value="${k}"><i style="background:${c}"></i>${k}</label>`).join('');
function pins(S,size,popup){
  const G={};
  S.forEach(p=>(G[p.lat+','+p.lon]??=[]).push(p));
  Object.values(G).forEach(g=>{const p=g[0], mw=g.reduce((s,x)=>s+size(x),0), sub=g.every(x=>x.at=='substation');
    L.circleMarker([p.lat,p.lon],{radius:4+Math.sqrt(mw)/4,color:sub?'#000':'#fff',weight:sub?2:1,dashArray:sub?'3 3':null,fillColor:COL[p.src],fillOpacity:.85})
    .bindPopup(g.map(popup).join('<hr>'),{maxHeight:300}).addTo(layer)});
}
const sum=(a,f)=>Math.round(a.reduce((s,x)=>s+f(x),0)).toLocaleString();
function draw(){
  layer.clearLayers();
  const on=new Set([...legend.querySelectorAll(':checked')].map(x=>x.value)), q=box.value.toLowerCase(), w=period.value, ra=view.value=='nqc';
  nqcbox.hidden=!ra; qbox.hidden=ra;
  if(ra){
    const S=N.filter(p=>on.has(p.src)&&(!yr.value||p.years.includes(+yr.value))&&(p.name+p.county+p.match).toLowerCase().includes(q));
    pins(S,p=>p.sep,p=>`<b>${esc(p.name)}</b><br>${esc(p.id)} - ${p.src}<br>September value: ${p.sep} MW<br>Status: ${({FC:'Full',PD:'Partial',ID:'Interim'})[p.status]||p.status} deliverability<br>On RA list: ${p.years.join(', ')}<br>${esc(p.county)}, ${p.state}<br>${p.loose?'Approximate name match to':'Matched by name to'}: ${esc(p.match)}`);
    count.textContent=`Showing ${new Set(S.map(p=>p.match)).size} plants (${S.length} units), ${sum(S,p=>p.sep)} MW September value`;
  } else {
    const S=P.filter(p=>on.has(p.src)&&(!st.value||p.status==st.value)&&(!cert_.value||p.cert==cert_.value)&&(w=='all'||(w=='recent'&&p.recent)||(w=='online'&&p.stage=='Online'&&p.online>=2022)||(w=='tpd'&&p.tpd.length))&&(p.name+p.county+p.poi).toLowerCase().includes(q));
    S.sort((a,b)=>b.mw-a.mw);
    pins(S,p=>p.mw,p=>`<b>${esc(p.name)}</b><br>Queue ${esc(p.q)} - ${p.src} - ${p.mw} MW<br>Queue report lists: ${p.status}<br><b>${p.cert}</b><br>${esc(p.poi)}<br>${esc(p.county)}, ${p.state}<br>Applied ${p.applied??'?'}; online ${p.online??'?'}${p.tpd.length?'<br>Won capacity: '+p.tpd.join(', '):''}<br><i style="width:auto;height:auto">Pin: ${p.at=='plant'?'EIA plant location, '+esc(p.match):'connection substation (OpenStreetMap), not the project site'}</i>`);
    count.textContent=`Showing ${S.length} projects, ${sum(S,p=>p.mw)} MW`;
  }
  const n=s=>P.filter(p=>p.recent&&p.status==s).length;
  totals.innerHTML=`<b>RA qualified 2022-2026:</b> ${NT} units (${N.length} on map)<br><b>Deliverability, recent:</b> ${n('Full Capacity')} Full, ${n('Partial Capacity')} Partial (on map)`;
}
panel.addEventListener('input',draw); draw();
</script>""".replace("__TOTAL__", str(len(Q))).replace("__NQC__", json.dumps(NQ).replace("</", "<\\/")).replace("__DATA__", json.dumps(out).replace("</", "<\\/")))
from collections import Counter
print(len(out), "mapped", Counter(p["at"] for p in out), "| recent mapped", sum(p["recent"] for p in out), "| unmapped", len(unplaced), Counter(u[-1] for u in unplaced), "| recent unmapped", sum(u[5] for u in unplaced))
