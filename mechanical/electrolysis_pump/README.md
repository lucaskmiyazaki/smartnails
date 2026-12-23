# Electrolysis pump

The resin-printed chip sits on the nail. Two Ni200 electrodes generate gas in a Na₂SO₄ reservoir. The gas pushes liquid from the storage channel through the outlet.

## Bench tests

The [electrolyte retention report](tests/electrolyte-retention/README.md) compares free electrolyte, cotton, and PVA cryogel. It includes resistance measurements, a delivery rate estimate, photos, and a time-lapse of electrolyte displacement. The bulk tests used 20% NaCl, while the design above specifies Na₂SO₄.

## Generate a STEP model

Install the dependencies with `python -m pip install cadquery shapely`, then run these commands from `mechanical/electrolysis_pump/scripts/`.

```sh
python chip.py
python chip.py --shape thumb --inverse --detachable --baffle --param channel_w=1.35
python chip.py --shape thumb --channel-shape spiral --baffle --electrode-x-offsets -2.95 0
python chip.py --shape flat --channel-shape spiral --output ../output/flat_spiral.step
python chip.py --help
```

By default, STEP files go to the component’s `output/` directory. A detachable
reservoir is exported alongside the main file with `_reservoir` appended to
its name. Repeat `--param NAME=VALUE` to override multiple dimensions.
The CLI and library example print each STEP path and the storage channel,
electrolysis chamber, and combined volumes in µL. The measurements exclude
the connecting valve and access bores. Baffles reduce the reported chamber volume.

For Python code, import `build_chip` from [chip.py](scripts/chip.py). It returns
`(main, reservoir_shell)` as CadQuery solids in assembled coordinates. The shell
is `None` for a one-piece build. The [library example](scripts/example.py)
uses `export_chip()` to build, export, and print a summary in one call. Run
`python example.py` to export the asymmetric baffled thumb spiral and the
other example variants.
Set `detachable=True` in the thumb example to also export its reservoir shell.

| Option | Default | Effect |
|---|---|---|
| `shape` | `"index"` | Select `"index"`, `"thumb"`, or rectangular `"flat"`. |
| `channel_shape` | `"serpentine"` | Select `"serpentine"` or `"spiral"`. |
| `inverse` | `False` | Set to `True` for a tip reservoir and a rear-facing outlet through the cuticle wall. |
| `detachable` | `False` | Set to `True` for a separate reservoir shell with a stepped lap joint. |
| `baffle` | `False` | Set to `True` for two ribs inside the reservoir. |
| `electrode_block` | Automatic | Regular chips use rear blocks. Inverse chips use bare top bores. Override with `--electrode-block` or `--no-electrode-block`. |
| `block_angle` | `45` | Curved electrode bore angle above horizontal in degrees, between 0 and 90 exclusive. Use `--block-angle 30` to match the reversed examples. |
| `hole` | `front` for serpentine | Use `--hole front` for the end wall opposite the reservoir or `--hole bottom` for the underside at the last pass. Omit for spirals. |
| `loop_n` | `None` | Fit as many serpentine loops as the available length allows, or give an explicit loop count. |

With `inverse=False`, the reservoir is at the cuticle end. On curved chips, two blocks on the
rear wall hold the angled electrode bores when blocks are enabled. Without
blocks, the electrode bores enter from the top. The default serpentine outlet
faces through the tip wall. The regular spiral has a center underside outlet and a top
refill hole near the tip, with a separate channel feeding the outer spiral.
Flat variants have horizontal electrode bores through the reservoir end
wall. Curved inverse variants use top-entry electrodes at the tip. When enabled,
the blocks tilt toward the tip at `block_angle`. The inverse spiral has a single
opening at the spiral center on the underside, with no separate refill hole.
When enabled, the two baffle
segments sit between the reservoir valve and its nearest electrode.
One-piece reservoirs also have two short separator ribs between the
electrodes. Each rib is 0.65 mm long and the gap between them is 1.30 mm.
The ribs help keep the inserted electrode wires apart.

## Default dimensions

All dimensions are in mm. Pass overrides as keyword arguments, for example `build_chip(wall_th=0.45, channel_w=1.35)`.

| Feature | Parameter | Default |
|---|---|---|
| Maximum body width | `nail_w` | Index and flat 15.0, thumb 17.0 |
| Overall length | `nail_l` + `tip_l` | 25.0 (21.0 + 4.0) |
| Body thickness before adding the arch | `nail_h` | 3.3 |
| Arch height | `nail_curvature_height` | Index 3.2, thumb 4.0, flat 0 |
| Wall, roof, and floor thickness | `wall_th` | 0.4 |
| Tip underside profile | `tip_h`, `taper_l` | 1.5 original tip thickness and a 6.5 underside taper on index and thumb. |
| Feathered tip top | `tip_top_taper_l` | The top follows a 5.0 elliptical blend and meets the original underside at the tip. Set to 0 for the original trimmed tip. |
| Cuticle edge thickness and taper length | `back_edge_h`, `back_taper_l` | An elliptical top blends from a zero-thickness cuticle rim into full thickness over 5.0 on index and thumb. The underside follows the original arch. Set `back_taper_l=0` for an untapered rear. |
| Back and tip outline widths | `back_w`, `tip_w` | 12.0 and 10.5 on index and thumb |
| Top edge fillet | `top_fillet` | 1.4 on index and thumb, 0 on flat |
| Rounded side shoulders | `side_taper_w`, `side_edge_h` | An elliptical blend over 3.0 at each side of the curved shapes, with a nominal 1.25 thickness at the widest edge. |
| Cavity side setback | `cavity_side_inset` | 0.35 per side at the widest section on index and thumb. The storage channel keeps its specified width. |
| Extra storage layout setback | `channel_layout_inset` | 0.65 per side on index and thumb. The spiral and serpentine are routed within this narrower footprint at their normal channel width. |
| Channel width | `channel_w` | 1.4 |
| Nominal reservoir depth | `reservoir_w` | 6.0 along the chip length |
| Reservoir valve and outlet diameters | `valve1_diameter`, `valve2_diameter` | 0.65 and 0.80 |
| Top refill hole diameter | `hole_diameter` | 0.70 near the tip on the regular spiral |
| Electrode hole diameter and spacing | `electrode_diameter`, `electrode_distance` | 0.85 and 5.9 center to center |
| Individual electrode positions | `electrode_x_offsets` | Defaults to symmetric. Pass `(-2.95, 0.0)` to keep the left bore offset and put the right bore on center. |
| Rear electrode block top offset | `electrode_block_drop` | 0.05 below the top surface on regular builds |
| Rear electrode block bottom fillet | `electrode_block_bottom_fillet` | 0.35 on the lower rear edge |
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

## Liquid delivery location: fingertip vs. cuticle

The outlet location affects how much control the user has over the delivered liquid, independently of the pumping mechanism.

<table>
  <tr>
    <td><img src="images/10_fingertip_deliver.png" alt="Liquid delivered to the fingertip" width="350"></td>
    <td><img src="images/11_cuticle_deliver.png" alt="Liquid spreading around the cuticle" width="350"></td>
  </tr>
  <tr>
    <td><b>Fingertip delivery</b></td>
    <td><b>Cuticle delivery</b></td>
  </tr>
</table>

- **Fingertip delivery:** Places the liquid on an accessible contact surface, allowing the user to manipulate, spread, or transfer it through deliberate touch. Viscous liquids can also be manipulated between the fingertips.
- **Cuticle delivery:** The liquid tends to accumulate and spread around the base of the nail and surrounding skin, making it messier and harder for the user to manipulate or transfer intentionally.

Fingertip delivery is therefore preferred for applications that require controlled, intentional interaction with the dispensed liquid. This refers to user control after dispensing, rather than the precision of the pump itself.

These observations are qualitative; the two outlet locations have not yet been compared through a controlled user study.

## SmartNail geometry and perceived miniaturization

Both prototypes have the same nominal body thickness of **3.3 mm**, but their external geometry changes how thick and long they appear.

<table>
  <tr>
    <td><img src="images/07_nail_v1.png" alt="V1 SmartNail side profile" width="350"></td>
    <td><img src="images/06_nail_v2.png" alt="V2 SmartNail side profile" width="350"></td>
  </tr>
  <tr>
    <td><b>V1 — conventional profile</b></td>
    <td><b>V2 — anatomically blended profile</b></td>
  </tr>
</table>

V1 starts at the cuticle, creating a more visible step between the finger and the device. V2 extends proximally, blending into the natural dorsal curvature of the finger before the cuticle. This smoother transition makes the device appear thinner and shorter without reducing its nominal body thickness.

The redesigned geometry also uses tapered lateral edges and a feathered distal tip to reduce visible bulk.

<img src="images/08_nail_top.png" alt="Top view of the SmartNail with spiral microfluidic channel" width="350">

*Top view of the spiral-channel prototype.*

<img src="images/09_finger.png" alt="Natural dorsal finger and nail contour" width="350">

*Anatomical reference for the proximal finger curvature and nail profile used to guide the blended geometry.*

The reduction in perceived thickness and length is a qualitative design observation; it has not yet been quantified through a controlled perceptual study.
