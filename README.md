# KSP Tourist Mission Viewer

A small desktop app that parses a Kerbal Space Program `.sfs` save file,
lists every active tourism contract's objectives grouped by
`(tourist, celestial body)`, and exports the result to Excel.

## Running

```bash
# From this folder:
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate

pip install -r requirements.txt
python app.py
```

## Usage

1. Drop a `.sfs` file on the dashed area at the top (or click it to browse).
2. The table populates with one row per tourist per body.
3. Click **Export to Excel…** to save an `.xlsx` copy.

## Project layout

```
ksp_tourism_app/
├── app.py                        # entry point; wires dependencies
├── domain/
│   ├── models.py                 # TouristObjective, MissionRow
│   └── body_catalog.py           # body ID → name
├── parsing/
│   ├── sfs_reader.py             # file → CONTRACT block strings
│   └── tourism_extractor.py      # CONTRACT block → TouristObjectives
├── services/
│   ├── objective_formatter.py    # {"Flyby","Orbit"} → "Fly by and orbit"
│   ├── mission_aggregator.py     # group objectives → MissionRows
│   └── mission_service.py        # facade the UI depends on
├── export/
│   └── excel_exporter.py         # MissionRows → .xlsx
└── ui/
    ├── drop_zone.py              # file picker + drag-and-drop widget
    ├── mission_table_model.py    # Qt adapter around List[MissionRow]
    └── main_window.py            # layout + signal wiring
```

Each class has one reason to change (SRP). Dependencies are
constructor-injected and flow inward (UI → services → domain), so the
parsing/aggregation/export layers can be unit-tested with plain `pytest`
and no Qt dependency.

## Notes on the save format

- Only active contracts are parsed; `CONTRACT_FINISHED` blocks are skipped.
- Inside a tourism contract, a `KerbalDestinationParameter` with
  `enabled = False` is an objective the tourist has already satisfied — the
  app hides those so the output reflects what still needs flying.
- Body IDs use the stock KSP `FlightGlobals` order. Modded body packs can
  be supported by passing a custom mapping to `BodyCatalog` in
  `MissionService.default()` (or constructing the service directly).
