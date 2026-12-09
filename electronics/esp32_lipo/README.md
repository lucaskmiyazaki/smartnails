# Smart Nail – ESP32-C3 + LiPo board (v1)

Single-sided board with a XIAO ESP32-C3, a 3.7 V LiPo and the electrolysis pump.
The XIAO and the wires go on the non-copper side (through holes). R1, R2, C1 and Q1
lie flat on the copper side with their legs soldered to pads.
Copper is sized for hand etching: all tracks 0.7 mm, gaps at least 0.7 mm (rules in `Smart_Nail.kicad_dru`).
Materials: [../shopping_list.csv](../shopping_list.csv).

| File | Use |
|---|---|
| `Smart_Nail.kicad_sch` / `.kicad_pcb` | KiCad 10 schematic and PCB |
| `pcb-layout-fabrication.pwma` | Ready-to-print exposure file for the Photon Mono 4K (artwork + 90 s exposure) |
| `Smart_Nail-exposure.svg` | Exposure artwork source: copper layer, 1:1, with punch marks in each pad |
| `Smart_Nail-B_Cu.svg` | Assembly view of the copper side (mirrored, as you see it when soldering) |
| `Smart_Nail-B_Cu.gbr` / `Smart_Nail-drl.gbr` | Gerber copper layer and all 20 holes (one drill file) |
| `Smart_Nail.drl` | Excellon drill file (mm): all 20 holes, one 1.0 mm tool |

## SOP: making the PCB

Wear nitrile gloves and eye protection. Ferric chloride and caustic soda are corrosive and stain.

1. **Artwork.** Print **`pcb-layout-fabrication.pwma`** on the Photon Mono 4K. It already contains
   the artwork and the exposure settings (one 90 s bottom layer).
   If the PCB changes, rebuild the `.pwma` from `Smart_Nail-exposure.svg`. The resist is a negative
   type, so **copper (black in the SVG) must be the lit area**. Render the SVG at the screen's
   pixel pitch (34.609 µm), rotate it 180°, centre it on a 3840 × 2400 black image, and replace
   layer 0 of the existing `.pwma` with it (UVtools, *Import layers*, type *Replace*), which keeps
   the 90 s settings. To regenerate the SVG:
   ```
   kicad-cli pcb export svg --mode-single --layers B.Cu,Edge.Cuts --page-size-mode 2 \
     --exclude-drawing-sheet --black-and-white --drill-shape-opt 1 \
     -o Smart_Nail-exposure.svg Smart_Nail.kicad_pcb
   ```
2. **Clean.** Wipe the copper with isopropanol and a lint-free wipe. Don't touch it afterwards.
3. **Laminate.** Apply the dry-film photoresist to the copper with the laminator.
4. **Expose.** Print the `.pwma` (Photon Mono 4K, **90 s**), with the copper side facing the screen.
5. **Develop.** **1 % sodium carbonate** (10 g/L), **4 min**, with light magnetic stirring.
   Rinse in clean water.
   - Orientation check: looking at the copper side, the text (`100R`, `B+`, …) must read
     normally. If it's mirrored, mirror the artwork.
6. **Etch.** Ferric chloride, **45 min**, until all bare copper is gone. Rinse in water.
7. **Strip.** Remove the leftover resist with caustic soda (NaOH) solution, at the concentration
   from the resist instructions. Rinse. The pads must be bare copper before you solder.
8. **Cut and make the holes.** Cut along the board outline (17.8 × 24.4 mm). All 20 holes are
   **1.0 mm**, so one bit (1/8" shank PCB bit) or one punch does them all. Drill them from
   `Smart_Nail.drl`, or punch them on a scrap plastic sheet using the centre marks.
   1.0 mm is the smallest standard size that takes the XIAO's 0.64 mm square pins (0.91 mm across corners).

   | Holes | Pad | Copper ring left |
   |---|---|---|
   | XIAO pins (14) | 1.6–1.8 mm | 0.3–0.4 mm |
   | Wire holes `B±` `P±` (4) | 1.9 mm | 0.45 mm |
   | XIAO battery links (2, next to C1) | 2.0 mm | 0.5 mm |

   The drill file uses KiCad's top view, as seen from the non-copper side.
   If you drill with the copper side facing up, mirror it in your CNC software.

**Waste:** used etchant and stripper contain copper. Collect them in a closed plastic container
and take them to hazardous-waste collection. Don't pour them down the drain.

## Assembly

1. **Copper side:** solder the parts with their legs bent flat onto the pads, using the copper labels:
   - `100R` (R1) and `100K` (R2): the bodies lie between their pads.
   - 2N7000: the three pads are labelled `D`, `G`, `S` on the copper, with **S** next to the
     `100nF` capacitor. Lay it with the flat printed face down, against the board.
   - `100nF` capacitor: next to the 2N7000. Either way round works.
2. **Battery links:** solder a short wire to each XIAO **BAT+** and **BAT−** pad, on the XIAO's underside.
   Check first that **BAT− beeps to the XIAO GND pin** on a multimeter.
3. **XIAO:** mount it on the non-copper side, with USB at the board edge marked `USB` and the two
   battery links through the small holes. Solder from the copper side.
   Pins 12 (3V3) and 13 (GND) have no copper pad; that's intentional.
4. **Wires:** push them in from the non-copper side and solder on the copper side:
   - Battery: `B+` red, `B-` black.
   - Pump: `P+` and `P-`.
5. **Test:** with the pump on, the voltage across `P+`/`P-` should be within about 0.2 V of the
   voltage across `B+`/`B-`.
6. **Insulate:** cover the copper side with Kapton tape (there's no solder mask).
