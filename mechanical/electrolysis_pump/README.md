# Electrolysis pump – spiral chip

Resin-printed microfluidic pump that sits on the nail. Two Ni200 electrodes split water in a Na₂SO₄ reservoir. The H₂ gas pushes the liquid stored in a spiral channel out through an exit hole on the underside.

`serpentine_chip.py` is an earlier variant with a serpentine channel instead of the spiral. It uses the same principle and is not covered here.

Generate the model with `python scripts/spiral_chip.py` (needs `cadquery` and `shapely`). It writes `output/microfluidic_spiral_v2_VERIFICADO.step`.

## Tip-reservoir serpentine variants

Run `python scripts/serpentine_tip.py` from this directory to generate the
index and thumb main bodies (`output/serpentine_tip_index.step` and
`output/serpentine_tip_thumb.step`) and their matching `_right_reservoir.step`
shells. Each uses the outline, arch, and tip taper of its corresponding
spiral model.

The outlet points rearward through the cuticle wall. The eight-pass
serpentine terminates at the left side of the tip reservoir, where the valve
connects the two cavities. The channel is accessed through the rear outlet.
The right half of the tip reservoir slides off toward the nail tip. Its
L-shaped lap joint uses a 0.65 mm overlap and 0.05 mm glue gap. Each
reservoir half carries one top electrode hole.

## Dimensions (`Params` in `scripts/spiral_chip.py`, mm)

| Feature | Value |
|---|---|
| Body (W × L × H) | 15.0 (max) × 25.0 × 4.0, arched 1.75 across the width (total height 5.75) |
| Nail outline (top view) | 13.0 wide at the back, widest (15.0) 11.0 from the tip end, 11.0 wide at the tip; back corners rounded R 2.0 |
| Electrode (back) wall | outward arc, 1.2 sagitta (`back_curvature`) |
| Tip | 4.0 long including the refill channel (`tip_l`); trimmed flat by a vertical plane like a cut nail (no round on the tip end); top stays flat, bottom rises smoothly so it thins from 4.0 to 2.0 (`tip_h`), starting 6.5 from the tip end (`taper_l`), before the refill channel |
| Electrode blocks | protrude 2.05 at the back, and reach in over the top round so they sit on the wall; total length 28.05 |
| Walls / roof / floor | 0.60 everywhere; under the top round the outer channels and the reservoir get a matching rounded top-outer corner (R − 0.60) |
| Channels (spiral + refill) | 1.25 wide × 2.80 high |
| Spiral (liquid store) | follows the outline; ~102 mm long, ~356 µL |
| Refill channel | runs along the front of the spiral, ~36 µL, floor follows the tip taper; joins the spiral's outer loop on the right |
| Electrolysis reservoir | follows the outline, 6.0 deep at the center × 2.8, ~197 µL |
| Valve 1 (reservoir → spiral) | Ø 0.65, near the reservoir roof, on the refill-hole side |
| Exit hole (spiral centre, underside) | Ø 0.80 |
| Refill hole (top, front corner) | Ø 0.70 |
| Electrode holes | Ø 0.85 at 45°, 9.0 apart |
| Top outline edges (sides, back) | rounded, R 1.9 (`top_fillet`); must stay below `back_corner_r` and `tip_h` |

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
3. **Flush the channels.** Using a syringe with a **23 G needle**, push IPA through every opening (refill hole, exit hole, both electrode holes) until it comes out clean.
4. **Dry and check.** Blow air through, or suck the liquid out, until no liquid is left. Each opening should pass air freely; a blocked channel won't clear later.
5. **Prepare the reservoir medium.** The goal is to retain the Na₂SO₄ electrolyte around the electrodes, reduce electrode dewetting, and allow generated gas to escape toward valve 1.

   | Material | Method / concept | Test status |
   |---|---|---|
   | Agar | A gel prepared with Na₂SO₄ solution. | Tested; did not work very well. |
   | Cotton | A porous, absorbent wick saturated with Na₂SO₄ solution. | Shown in the photographed assembly; performance not specified. |
   | PVA (polyvinyl alcohol) | A porous PVA cryogel intended to retain electrolyte while allowing gas passage. | Not tested yet. |

   For the cotton version, use tweezers to place the cotton in the accessible reservoir before closing the lid. Do not obstruct valve 1 or the electrode holes. If using the enclosed spiral design, verify that the selected medium can be introduced through the available openings before assembly.

   <img src="images/02_cotton_and_tweezers.png" alt="Cotton held by tweezers before placement in the reservoir" width="700">

   *Cotton preparation for the electrolysis reservoir.*

6. **Fill the reservoir with Na₂SO₄ solution.** For the cotton version, use a syringe to wet the cotton and fill the reservoir through the accessible opening (an electrode hole in the enclosed spiral design). Leave a **small air pocket next to valve 1**, the reservoir outlet on the refill-hole side.
   - Concentration: saturated is roughly 28 g anhydrous Na₂SO₄ per 100 mL water at 25 °C (≈2 M). Solubility drops steeply below about 20–25 °C, so a saturated solution can crystallize when it cools and block the 0.65 mm valve. About 14 g per 100 mL (≈1 M) conducts well and is safer. These are approximate; check against your salt's datasheet.
   - Decahydrate (Glauber's salt) needs **2.27×** the mass of anhydrous salt.

   <img src="images/03_syringe.png" alt="Syringe needle positioned at the electrolysis reservoir" width="700">

   *Introducing the electrolyte into the reservoir.*

7. **Load the liquid.** Inject it through the **refill hole** until it almost reaches the **exit hole**. Seal the refill hole with super glue.

   <img src="images/04_filled_chip.png" alt="Chip with red liquid in the storage channel" width="700">

   *Storage channel filled with red liquid for visualization.*

8. **Electrodes.** Insert **Ni200 wire** into both electrode holes: **20 AWG (0.81 mm)** for the 0.85 mm holes. Use 21 AWG (0.72 mm) if the printed holes come out tight. Seal both holes with super glue.

   <img src="images/05_electrodes.png" alt="Loaded chip with two installed nickel electrodes" width="700">

   *Loaded chip with both electrodes installed.*

9. **Wire it up.** The **electrode next to valve 1** (same side as the refill hole) is the **cathode**, which makes H₂. Connect it to the **negative** side, `P-` on the [ESP32 board](../../electronics/esp32_lipo/README.md). The other electrode (anode, O₂) goes to `P+`.

