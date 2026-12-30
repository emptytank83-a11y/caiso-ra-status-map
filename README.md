# CAISO RA status map (unofficial)

Interactive map of projects that CAISO's public queue report lists with Full or Partial Capacity Deliverability Status. Open `index.html`.

**Live map:** https://emptytank83-a11y.github.io/caiso-ra-status-map/

## Two views
- **RA qualified plants:** resources on CAISO's Net Qualifying Capacity lists for 2022 to 2026, above zero and not Energy Only. Demand response is left out. This does not show who holds an RA contract. Pins are EIA plant locations matched by name, some approximately; unmatched ones are in `nqc_unmapped.csv`.
- **Deliverability:** projects the queue report lists as Full or Partial.

## Read before using
- **Listed status is not the same as earning RA today.** Only operating projects can. Projects still in the queue depend on construction and any required grid upgrades. A few have no recorded allocation and are labelled "Unconfirmed".
- **The map is incomplete.** Projects that could not be located are listed in `ra_unmapped.csv`.
- White-edged pins are EIA plant coordinates. Dashed pins are the **connection substation, not the project site**. Matching is by name and was only spot-checked.
- CAISO's files give no date for when status was granted, so "last 5 years" is an approximation.

## Sources (snapshot of 30 December 2026)
- CAISO Net Qualifying Capacity lists, compliance years 2022 to 2026 (caiso.com)
- CAISO Public Queue Report and 2024, 2025 TPD Allocation Cycle Results (caiso.com)
- EIA Form 860M, November 2026 (eia.gov)
- Substations: (c) OpenStreetMap contributors, ODbL
- Imagery: Esri, Maxar, Earthstar Geographics
