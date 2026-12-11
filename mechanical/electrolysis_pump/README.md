# Electrolysis pump

The resin-printed chip sits on the nail. Two Ni200 electrodes generate gas in a Na₂SO₄ reservoir. The gas pushes liquid from the storage channel through the outlet.

## Generate a STEP model

Install the dependencies with `python -m pip install cadquery shapely`. Start Python from `mechanical/electrolysis_pump/scripts/` and import `build_chip` from [chip.py](scripts/chip.py).

```python
from pathlib import Path

import cadquery as cq
from chip import build_chip

output = Path("../output")
output.mkdir(exist_ok=True)

# Default index serpentine, one piece.
main, _ = build_chip()
cq.exporters.export(main, str(output / "index_serpentine.step"))

# Inverse thumb serpentine with a detachable reservoir and a narrower channel.
main, shell = build_chip(
    shape="thumb",
    channel_shape="serpentine",
    inverse=True,
    detachable=True,
    baffle=True,
    channel_w=1.35,
)
cq.exporters.export(main, str(output / "thumb_inverse_main.step"))
cq.exporters.export(shell, str(output / "thumb_inverse_reservoir.step"))
```

`build_chip()` returns `(main, reservoir_shell)` in assembled coordinates. The shell is `None` for a one-piece build. For a flat spiral, use `build_chip(shape="flat", channel_shape="spiral")`.

| Option | Default | Effect |
|---|---|---|
| `shape` | `"index"` | Select `"index"`, `"thumb"`, or rectangular `"flat"`. |
| `channel_shape` | `"serpentine"` | Select `"serpentine"` or `"spiral"`. |
| `inverse` | `False` | Set to `True` for a tip reservoir and a rear-facing outlet through the cuticle wall. |
| `detachable` | `False` | Set to `True` for a separate reservoir shell with a stepped lap joint. |
| `baffle` | `False` | Set to `True` for two ribs inside the reservoir. |
| `loop_n` | `None` | Fit as many serpentine loops as the available length allows, or give an explicit loop count. |

With `inverse=False`, the reservoir is at the cuticle end. The serpentine outlet faces through the tip wall. The regular spiral has a center underside outlet and a top refill hole. The inverse spiral routes its outlet above the storage passes. All variants use top-entry electrode holes.

## Default dimensions

All dimensions are in mm. Pass overrides as keyword arguments, for example `build_chip(wall_th=0.45, channel_w=1.35)`.

| Feature | Parameter | Default |
|---|---|---|
| Maximum body width | `nail_w` | Index and flat 15.0, thumb 17.0 |
| Overall length | `nail_l` + `tip_l` | 25.0 (21.0 + 4.0) |
| Body thickness before adding the arch | `nail_h` | 3.3 |
| Arch height | `nail_curvature_height` | Index 3.2, thumb 4.0, flat 0 |
| Wall, roof, and floor thickness | `wall_th` | 0.4 |
| Tip thickness and taper length | `tip_h`, `taper_l` | 1.5 and 6.5 on index and thumb. Flat has uniform thickness. |
| Back and tip outline widths | `back_w`, `tip_w` | 12.0 and 10.5 on index and thumb |
| Top edge fillet | `top_fillet` | 1.4 on index and thumb, 0 on flat |
| Channel width | `channel_w` | 1.4 |
| Nominal reservoir depth | `reservoir_w` | 6.0 along the chip length |
| Reservoir valve and outlet diameters | `valve1_diameter`, `valve2_diameter` | 0.65 and 0.80 |
| Top refill hole diameter | `hole_diameter` | 0.70 on the regular spiral |
| Electrode hole diameter and spacing | `electrode_diameter`, `electrode_distance` | 0.85 and 5.9 center to center |
| Detachable joint overlap and glue gap | `overlap`, `glue_gap` | 0.65 and 0.05 |
| Reservoir baffle gap | `baffle_gap` | 0.65 |

## Print settings (transparent resin)

| Normal layers | | Bottom layers | | Print control | |
|---|---|---|---|---|---|
| Layer thickness | 0.030 mm | Bottom layers | 5 | Z lift distance | 6 mm |
| Exposure | 3 s | Bottom exposure | 30 s | Z lift speed | 2 mm/s |
| Off time | 2 s | Bottom off time | 2 s | Z retract speed | 3 mm/s |
| Wait before/after lift | 0 s | Wait before/after lift | 0 s | | |

## SOP

Wear nitrile gloves. Uncured resin and isopropanol (IPA) are irritants.

1. **Print** with the settings above.

   <img src="images/01_empty_chip.png" alt="Empty printed serpentine chip" width="700">

2. **Wash.** IPA bath on the magnetic stirrer for **5 min**.
3. **Flush the channels.** Using a syringe with a **23 G needle**, push IPA through the outlet, both electrode holes, and the refill hole if present, until it comes out clean.
4. **Dry and check.** Blow air through, or suck the liquid out, until no liquid is left. Each opening should pass air freely; a blocked channel won't clear later.
5. **Prepare the reservoir medium.** The goal is to retain the Na₂SO₄ electrolyte around the electrodes, reduce electrode dewetting, and allow generated gas to escape toward valve 1.

   | Material | Method / concept | Test status |
   |---|---|---|
   | Agar | A gel prepared with Na₂SO₄ solution. | Tested; did not work very well. |
   | Cotton | A porous, absorbent wick saturated with Na₂SO₄ solution. | Shown in the photographed assembly; performance not specified. |
   | PVA (polyvinyl alcohol) | A porous PVA cryogel intended to retain electrolyte while allowing gas passage. | Not tested yet. |

   For the cotton version, use tweezers to place the cotton in the accessible reservoir before attaching the shell. Keep valve 1 and the electrode holes clear. For a one-piece build, verify that the selected medium can be introduced through the electrode holes.

   <img src="images/02_cotton_and_tweezers.png" alt="Cotton held by tweezers before placement in the reservoir" width="700">

   *Cotton preparation for the electrolysis reservoir.*

6. **Fill the reservoir with Na₂SO₄ solution.** For the cotton version, use a syringe to wet the cotton and fill the reservoir through an accessible opening, such as an electrode hole on a one-piece build. Leave a **small air pocket next to valve 1**, where the reservoir connects to the storage channel.
   - Concentration: saturated is roughly 28 g anhydrous Na₂SO₄ per 100 mL water at 25 °C (≈2 M). Solubility drops steeply below about 20–25 °C, so a saturated solution can crystallize when it cools and block the 0.65 mm valve. About 14 g per 100 mL (≈1 M) conducts well and is safer. These are approximate; check against your salt's datasheet.
   - Decahydrate (Glauber's salt) needs **2.27×** the mass of anhydrous salt.

   <img src="images/03_syringe.png" alt="Syringe needle positioned at the electrolysis reservoir" width="700">

   *Introducing the electrolyte into the reservoir.*

7. **Load the liquid.** On the regular spiral, inject it through the **refill hole** until it almost reaches the **outlet**, then seal the refill hole with super glue. The serpentine and inverse spiral use the outlet for access to the storage channel.

   <img src="images/04_filled_chip.png" alt="Chip with red liquid in the storage channel" width="700">

   *Storage channel filled with red liquid for visualization.*

8. **Electrodes.** Insert **Ni200 wire** into both electrode holes: **20 AWG (0.81 mm)** for the 0.85 mm holes. Use 21 AWG (0.72 mm) if the printed holes come out tight. Seal both holes with super glue.

   <img src="images/05_electrodes.png" alt="Loaded chip with two installed nickel electrodes" width="700">

   *Loaded chip with both electrodes installed.*

9. **Wire it up.** The **electrode next to valve 1** is the **cathode**, which makes H₂. Connect it to `P-` and connect the other electrode (anode, O₂) to `P+`. See the [ESP32 board wiring](../../electronics/esp32_lipo/README.md).

