# RCD / Earth-Leakage Circuit Breaker – Trip Module (KiCad 7)

A custom KiCad re-design of the RCCB/RCBO electronic trip board in the reference
photo (silkscreen `ZCT1`, `RT`, `RD`, `CS`, `COB1`, `D4`, `MAIN`). Each panel module
was rebuilt as one standalone 60 × 36 mm, 2-layer board.

![schematic](rcd_breaker_schematic.png)

| Top | Bottom (mirrored) |
|---|---|
| ![top](fab/preview_top.png) | ![bottom](fab/preview_bottom_mirrored.png) |

## 3D model

![3D render](3d/render_angled.png)

* `3d/rcd_breaker.step`: STEP model of the board with all parts. Opens in FreeCAD, Fusion 360,
  SolidWorks or Onshape, so you can check fit in the breaker housing.
* `3d/rcd_breaker.glb`: textured model with solder mask, silkscreen, traces and holes. Opens in
  Blender, Windows 3D Viewer or any glTF web viewer.
* `3d/render_*.png`: angled, top, bottom and side renders.

To regenerate the STEP file (it needs KiCad's 3D model library):

```bash
kicad-cli pcb export step --subst-models -f -o 3d/rcd_breaker.step rcd_breaker.kicad_pcb
```

## How it works

```
L ─► trip-coil solenoid ─► J1-1 ─┬─ RV1 (MOV) ─┬─ D1..D4 bridge ─► VDC ─┬─ Q1 SCR ─► GND
N ───────────────────────► J1-2 ─┘             ┘                        └─ RD1 ─► VS ─ CS1
ZCT secondary ─► ZCT1 ─ C1 ─► U1 (leakage detector) ─ OS ─► Q1 gate
TEST button ─► J2 ─ RT1 ─► N
```

When the earth-leakage current seen by the ZCT goes over the threshold, U1 fires Q1.
The SCR shorts the bridge output, so a large current flows through the trip
coil and the breaker trips.

## Bill of materials

| Ref | Value | Footprint | Matches the original |
|---|---|---|---|
| J1 | AC in (L from coil, N) | SolderWire 0.75 mm², P7 mm | square wire pads |
| J2 | TEST button wire | SolderWire 0.5 mm² | – |
| ZCT1 | ZCT secondary | SolderWire 0.25 mm², P4.2 mm | ZCT1 |
| RV1 | 10D471K varistor | RV_Disc_D12mm_P7.5mm | large blue disc |
| D1–D4 | 1N4007 | DO-41 | D-series diodes |
| Q1 | BT169D SCR | TO-92 Inline Wide | (inside COB) |
| RD1 | 100 kΩ 1 W | Axial DIN0414 | RD |
| RT1 | 3.9 kΩ 1 W | Axial DIN0414 | RT |
| CS1 | 10 µF 25 V | CP Radial D5 P2 | CS |
| C1 | 10 nF 50 V ceramic | C_Disc D7.5 P5 | small blue disc |
| U1 | 54123-type leakage IC | SOIC-8 (bottom) | COB1 |
| C2, C3, C4 | 10 nF, 47 nF, 4.7 nF | 0805 (bottom) | (inside COB) |
| H1 | 6.4 mm rivet hole | MountingHole M6 | big round hole |

## Assumptions to check before ordering

The photo only shows the top side, so some of the design is inferred:

* **U1 pin-out.** The original uses a chip-on-board die (COB1). U1 is an SOIC-8
  with the 54123 / FM2145-class pin-out (1 VR, 2 IN, 3 GND, 4 OD, 5 NR, 6 SC, 7 OS, 8 VS).
  Check this against the datasheet of the IC you fit, then edit
  `rcd_breaker.kicad_sym` and the `PARTS` table to match.
* **Values.** RD1, RT1, C1–C4 and RV1 are typical values for 230 V / 30 mA.
  RT1 sets the TEST current: aim for about 1.5–2.5 × IΔn.
* **Bridge.** Only two diodes are visible on the original board. This design uses
  a full 4-diode bridge.
* **Mechanical.** The outline and hole positions do not match your breaker
  housing. Measure the original board and adjust `BOARD_W/H` and the `pcb` coordinates.

## Safety and design rules

The whole board is at mains potential and has no isolation.

| Net class | Nets | Clearance | Width |
|---|---|---|---|
| HV | AC_L, AC_N, VDC, TEST | 1.0 mm | 0.8 mm |
| PWR | GND (SCR pulse path) | 0.25 mm | 0.8 mm |
| Default | ZCT_A/B, VS, TRIG, NR, SC | 0.2 mm | 0.3 mm |

The board passes DRC with 0 errors and 0 unconnected pads. It is autorouted on two
layers with no vias. Conformal-coat the finished boards.

## Files

* `rcd_breaker.kicad_pro / .kicad_sch / .kicad_pcb`: open in KiCad 7 or newer.
* `rcd_breaker.kicad_sym` + `sym-lib-table`: project symbols (SCR, leakage IC).
* `rcd_breaker_schematic.pdf`: the printable schematic.
* `3d/`: STEP and GLB 3D models, plus renders.
* `fab/rcd_breaker_gerbers.zip`: Gerbers and Excellon drill files, ready to upload to a PCB fab.
* `fab/rcd_breaker-pos.txt`: pick-and-place positions.
* `tools/generate.py`: the `PARTS` table is the single source of truth. It writes the
  project, schematic and an **unrouted** board.
* `tools/route.py`: autoroutes the board with Freerouting 2.x and imports the result.

To regenerate after you edit `PARTS`:

```bash
python3 tools/generate.py && python3 tools/route.py /path/to/freerouting.jar
```
