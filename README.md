# ±102 V isolated flyback supply (STIM power board)

![3D render of the STIM power board](docs/board_3d.png)

*KiCad 3D render of the board, parts placed, not yet routed. Low-voltage primary on the left, ±102 V secondary
right of the isolation barrier. Top view: [docs/board_top.png](docs/board_top.png).*

Makes about ±101 V (the span +HV to −HV regulated at 202.8 V) from a 9–12.6 V battery for the stimulator's channel boards: one LM51551
controller, one MOSFET, two Coilcraft DA2034-ALD transformers. Up to 171 mA per rail.

Status: schematic rev 1.3 (3 Dec 2026): ERC clean, simulated (`sim/`), every assembled part chosen from JLCPCB's
library with an LCSC number, hand-solder footprints. Ready for layout. T1/T2 are bought separately and hand-soldered.

| Path | What |
|---|---|
| `DESIGN.md` | **Start here.** How the circuit works, every part with its calculation, layout rules, what to simulate |
| `KiCAD_schematics_and_pcb/power_supply.kicad_pro` | KiCad 10 project. The top sheet is a block diagram; each block is its own sheet |
| `KiCAD_schematics_and_pcb/lib/` | project symbols (LM51551, DA2034-ALD), footprints (DA2034, MINI fuse holder, Micro-Fit 43650-0203, Legion rocker switch) and a 3D model |
| `Datasheets/` | datasheets for the major parts and the transformer, named by reference designator |
| `sim/` | SPICE simulation of the schematic, with expected results |
| `calc/LM5155_flyback_calculator.xlsx` | TI's design calculator with this design entered (source of the [calc] numbers) |

Sheets, in signal order: INPUT AND CONTROLLER (battery input, switch, battery output J2/F2, U1) → POWER STAGE →
HV OUTPUTS (+HV, −HV, connector J3), with MAIN FEEDBACK closing the loop and OVER-VOLTAGE FAILSAFE AND FAULT HEADER.
Each test point is on the sheet of the circuit it measures.

The design before simplification (over-voltage trips, latch, output filter, all simulations and records) is
archived in `../stim-power-supply-BACKUP-2026-12-02.tar.gz`.

**Not for use on a person** as it stands: nothing has been built or tested yet, and the transformer's maker
requires their approval for medical use. The over-voltage failsafe (rev 1.3) is a protection layer, not a safety
certification.
