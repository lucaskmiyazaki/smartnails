# Nail

## Structure

```
mechanical/                One folder per component
  electrolysis_pump/       Spiral-chip pump (README: dimensions, print settings, SOP)
    scripts/               CadQuery scripts that generate the 3D models
    output/                Generated models (STL/STEP), git-ignored
  cr1220_battery_holder/   Bayonet holder for a CR1220 coin cell (coin-cell version)
    scripts/
    output/
electronics/               One folder per hardware version
  shopping_list.csv        BOM / shopping list (parts + PCB-making supplies)
  esp32_lipo/              XIAO ESP32-C3 + 3.7 V LiPo (KiCad + PCB-making SOP)
  an54lv15_coin/           AN54LV15 + 3 V coin cell (KiCad), not started
firmware/                  Microcontroller code
```

## Generating 3D models

Requires [CadQuery](https://cadquery.readthedocs.io/):

```
pip install cadquery
python mechanical/electrolysis_pump/scripts/spiral_chip.py
python mechanical/electrolysis_pump/scripts/serpentine_chip.py
python mechanical/cr1220_battery_holder/scripts/cr1220_bayonet_reinforced.py
```

Each script writes to its component's `output/` folder, wherever you run it from.
