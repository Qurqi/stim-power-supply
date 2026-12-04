# Simulation: simplified supply

`stim_supply.cir` is a SPICE netlist of the schematic (rev 1.3, with the JLCPCB part values). Every element is named after its
schematic reference designator (R6, C12, MQ2 = Q2, LT1p/LT1s = T1, …), so you can read it side by side
with `KiCAD_schematics_and_pcb/power_supply.kicad_sch` and `DESIGN.md`. Where several identical parts are lumped into one
element, the name says so: `C16_C18` is C16–C18 in parallel, `R15_R17` is R15–R17 in series.

## Running it

**LTspice:** File → Open → `stim_supply.cir` (choose "All files"), then Run. The measurements appear
under View → SPICE Error Log. Plot any node by name, for example `V(HVP)`.

**ngspice** (also bundled inside KiCad): `ngspice stim_supply.cir`.

Choose the case by editing `.param MODE=` near the top:

| MODE | Case | Length | What to look at |
|---|---|---|---|
| 1 | 9 V in, 131 mA per rail, step to 171 mA at 3 ms | 8 ms | `HVp_avg`, `HVn_avg`, `HVp_ripple`, `HVp_dip`, `Pout/Pin`, `ISW_pk` |
| 2 | same at 12.6 V | 8 ms | `VD2_rev` (rectifier voltage is worst at high input). **Currently fails to start from its preset state (a numerical problem at t = 0)**: for 12.6 V numbers run MODE 3 with `VIN=12.6` and `ILOAD=0.171` instead |
| 3 | start-up from 0 V at 9.1 V (UVLO turns on at 9.0 V), 91 mA per rail | 80 ms | `HVp_max` (overshoot), `IT1_max`/`IT2_max` (transformer peak, limit 10 A), `CS_max` (≥ 0.098 V means the current limit was hit), `T_100V`, `UVLO_min`, `EN_min` |
| 4 | start-up as MODE 3, but loaded only by one channel board with two channel models (below) | 100 ms | same as MODE 3, plus `BRDp_max`/`BRDn_min` (rail at the channel board, limit 110 V) and `IBRDp_max` (current into the board) |
| 5 | over-voltage test: 9 V, 10 mA per rail, U3's LED path breaks at `TFAIL` = 5 ms (dead feedback) | 30 ms | `T_OVP_trip`, `T_OVN_trip`, `T_U1_off`, `HVp_max` / `HVn_min` (peak before the shutdown) |
| 6 | over-voltage test on −HV only: feedback intact, a fault current `IFN` pulls −HV negative from `TFAIL` | 30 ms | `T_OVN_trip` and `LPK_min` (the +HV latch must stay clear, near VIN) |

Modes 1, 2, 5 and 6 skip start-up by presetting the capacitor voltages (`.ic`), so they run in a few minutes.
MODES 3 and 4 are full start-ups (SW1 switches on at 1 ms) and take 4 to 25 minutes. If a run stops with
"Timestep too small", add `.options method=gear`; if it stops inside a `Bm_` measurement source, delete the
`Bm_` lines and the `.meas` lines that use `M_` signals.

Other parameters: `OVPDIS=1` models the J5 jumper fitted (latches disabled); `TSWON` is when SW1 turns on;
`TFAIL` / `IFN` set the MODE 5 / 6 fault; `CTR` / `CTRF` are the optocoupler current transfer ratios.

## Channel model (MODE 4)

The CHANNEL BOARD section near the end of `stim_supply.cir` models what a Rev 1 stimulator board
(`github.com/WeymenKoo/Capstone-Stimulator-Channel`, `02_rev1_channel`) draws from the rails. It is the
channel team's own behavioural rail-load model (`STIM_RAIL` in their `LTSpice_SIM/models`), updated to the
Rev 1 schematic:

- **Board front end, once per board:** 500 mA fuse, 10 Ω series resistor, 1 µF, 200 kΩ bleeder, 10 MΩ
  monitor and reverse diode on each rail.
- **Each channel (`STIM_CH_R1`):** 100 nF on each rail, a bias string of about 1 mA per rail, and the
  floating op-amp supply (INA149 + OPA197, 2.4 mA maximum) carried from +HV to −HV.
- **Commanded load current:** sourced from +HV for a positive command, from −HV for a negative one. It
  flows through the channel's load (`RLOAD`, 10 kΩ) to ground.
- **Idle draw:** about 3.4 mA per rail per channel.

Settings, all near the top of the file:

| Parameter | Meaning |
|---|---|
| `NCH` | channels fitted, 0–2 |
| `CMD1`, `CMD2` | each channel's current command in mA (0 = idle; + sources, − sinks) |
| `RLOAD` | each channel's load in ohms |

For pulses, replace `VCMD1`/`VCMD2` with a `PULSE(...)` or `PWL(...)` source (1 V = 1 mA).

Limits of the channel model:
- The PhotoMOS output switch is assumed on.
- The DN2540 current limiter is not modelled.
- Output compliance is simply the rail minus 10 V.

## Node names

| Netlist | Schematic | | Netlist | Schematic |
|---|---|---|---|---|
| `VIN` | VIN | | `HVP` | +HV |
| `SW` | SW (Q2 drain) | | `HVN` | −HV |
| `SNS` | SNS (top of R6) | | `SEC_P`, `SEC_N` | SEC_P, SEC_N |
| `CS`, `COMP`, `SS`, `UVLO`, `VCC` | U1 pins; `U1_EN` is high while UVLO lets U1 run | | `REF`, `KC`, `LA` | feedback: TL431 REF, cascode collector, LED anode |
| `VSNUB` | SNUB (clamp node) | | `NSS` | start-up network (top of C25) |
| `0` | PGND **and** SGND (see below) | | `BRD_P`, `BRD_N` | the channel board's +HV / −HV (after its 10 Ω resistors) |
| `VBF`, `G8` | VBAT_F (after F1), Q8's gate | | `OVPR`, `OVNR` | failsafe TL431 REF nodes (+HV, −HV) |
| `LP_K`, `LN_K` | +HV / −HV latch: near VIN = clear, near 0 = tripped | | `LP_A`, `LN_A` | the J4 flag nodes |

Currents: `I(VT1)`, `I(VT2)` transformer primaries; `I(Vmeas)` input; `V(M_ISW)` is Q2's current in amps.

## What the model is and isn't

- **U1 is behavioural**, not TI's model: a 252 kHz clock, peak-current comparator with the 46 mV slope
  ramp, 100 mV current limit, ~93 % maximum duty and the UVLO thresholds with their 5 µA hysteresis current. It has no hiccup mode, so check
  `CS_max` yourself: if the limit is reached for 64 cycles in a row the real part shuts down for 32,768 cycles.
- **PGND and SGND are both node 0.** That doesn't change regulation, but it hides anything that couples
  across the isolation gap.
- **Assumed values** (marked `[ASSUME]` in the file): capacitor series resistances, X7R derating, core
  loss, MOSFET capacitances, diode models, battery resistance and inductance, optocoupler speed.
- **Not modelled:** transformer saturation (so currents above 10 A are not self-limiting the way they
  would be on the bench), PCB parasitics, temperature, optocoupler CTR changing with current, the fuse.
- **TL431 model** is sharper than the one used in the earlier P9 simulations, which read about 2 V low.
  Expect +HV within about 0.2 V of 102.5 V.

## Expected results (ngspice, 3 Dec 2026, rev 1.3 part values)

| MODE 1, 9 V in | Value | | MODE 3 / 4, start-up | Value |
|---|---|---|---|---|
| `HVp_avg` / `HVn_avg` at 171 mA | +100.5 / −101.9 V | | `HVp_max` | 99.9 / 100.9 V (no overshoot) |
| `HVp_ripple` / `HVn_ripple` | 0.48 / 0.45 V p-p | | settled +HV / −HV | +99.9 / −102.1 V; +100.0 / −102.0 V |
| `HVp_dip` on the 131 → 171 mA step | 100.1 V | | `IT1_max` / `IT2_max` | 6.3 / 6.3 A; 5.2 / 5.5 A (limit 10 A) |
| `Pout` / `Pin` | 34.6 / 41.5 W (83 %) | | `CS_max` | 44 / 32 mV (limit not reached) |
| `VD2_rev` | 408 V (600 V part) | | over-voltage latches | not set |
| `P_clamp` | 1.59 W | | `T_100V` (MODE 4) | 100 ms, including SW1 at 1 ms and Q8's ramp |

The rails split around the 202.8 V span according to the T1/T2 mismatch (the model uses 11 µH and 9 µH on purpose).

12.6 V, 171 mA per rail (MODE 3 run with `VIN=12.6`, `ILOAD=0.171`, 120 ms): +100.5 / −101.2 V, ripple 0.33 / 0.37 V p-p,
transformer peak 7.7 A at start-up and 7.0 / 7.3 A running, `CS` peak 52 mV, no latch trips.

| MODE 5 (dead feedback) | Value | | MODE 6 (−HV pushed) | Value |
|---|---|---|---|---|
| trip after the fault | 1.1 ms (both latches) | | `T_OVN_trip` | 14.1 ms (only the −HV latch) |
| `HVp_max` / `HVn_min` | +110.2 / −110.1 V | | `LPK_min` | 8.7 V (+HV latch stays clear) |
| afterwards | U1 off, rails decaying | | afterwards | U1 off; the outside source keeps pushing −HV |

Earlier checks with the same circuit: battery hot-plug with SW1 off, 1 mA (Q8 stays off); SW1 on, VIN ramps over
about 9 ms with a 1.45 A peak; J5 fitted with dead feedback, nothing trips and both rails reach the TVS clamps
(about 150 V). Without the start-up network the start-up overshot to 128 V; a bigger C12 (4.7 µF) only brought
that down to 124 V.

### Tolerance sweep, rev 1.2 (+HV sensed only, 3 Dec 2026)

30 random variants plus nominal in each of two load cases, 160 ms each. Every part was drawn uniformly across
its tolerance: VIN 9.1–12.6 V; T1/T2 inductance ±10 %, leakage 0.25 µH ±50 %, winding resistance ±10 %, winding
capacitance ±30 %, independently per transformer; opto CTR 1.0–2.6; UVLO threshold ±2 % and hysteresis ±20 %;
current-limit threshold ±7 %; FSW ±5 %; C12 / output caps ±20–30 %; C25 ±30 %; TL431 reference ±0.5 %;
resistors at their tolerance; battery resistance 0.06–0.24 Ω. Scripts: `mc.py` / `mc2.py` / `summ.py`
(scratch, not kept in the repo); the runs use `.options method=gear interp`.

| | MODE 3 (91 mA per rail) | MODE 4 (channel board, 2 idle channels) |
|---|---|---|
| Runs finished | 27 / 31 (4 stopped on timestep errors at 47–94 ms; all four were rising normally) | 31 / 31 |
| `+HV` peak | 101.9 – 102.9 V | 101.7 – 102.9 V |
| `+HV` settled | 101.8 – 102.8 V | 101.7 – 102.9 V |
| `−HV` settled | −94.8 to −108.6 V | −95.1 to −113.1 V |
| `−HV` worst peak | −108.8 V | **−113.2 V** (2 of 31 runs beyond −110 V) |
| Time to 100 V | 55 – 109 ms | 53 – 109 ms |
| Transformer peak current | 9.1 A max (rated 10 A) | 7.7 A max |
| `CS` peak | 53 mV (limit 100 mV: never reached) | 42 mV |
| UVLO dropouts | none (VIN min 8.48 V) | none |

What it shows:
- **+HV is solid.** The start-up network holds the overshoot under 0.5 V in every run.
- **Start-up time is set by the opto CTR** (correlation 0.9): 53 ms at CTR 1.0, about 110 ms at CTR 2.6. The
  stronger the opto, the harder the start-up network throttles U1.
- **−HV is the weak point.** It is unregulated, and its spread comes mainly from mismatch between T1 and T2:
  winding capacitance ratio (correlation −0.6) and leakage difference (−0.5), more than from inductance. At light
  load (idle channel board) two runs settled past the channel board's 110 V limit (−113.2 V and −112.5 V) and
  several run with a slow −HV oscillation of a few volts.

### Tolerance sweep, rev 1.3 (span +HV to −HV sensed, set to 204.8 V, 3 Dec 2026)

Same 62 random variants (same seeds), with the feedback re-referenced to −HV. 53 of 62 finished (9 stopped on
timestep errors partway through a normal start-up).

| | MODE 3 (91 mA per rail) | MODE 4 (channel board, 2 idle channels) |
|---|---|---|
| `+HV` settled | 100.0 – 106.8 V | 100.8 – 107.9 V |
| `−HV` settled | −98.1 to −104.6 V | −97.1 to −104.0 V |
| highest rail (any time) | 107.0 V | 108.0 V |
| Transformer peak current | 8.6 A max | 7.7 A max |
| `CS` peak | 47 mV | 39 mV |

Mismatch is now shared by both rails: the worst rail went from −113.2 V to 108.0 V. The final part values set the
span to 202.8 V, which scales these by about 0.99 (highest rail about 106.9 V, against the 108.8 V failsafe trip).

## History

This netlist is built from the earlier P9 model (archived in `../stim-power-supply-BACKUP-2026-12-02.tar.gz`,
`sim_ladder/`), with the over-voltage trips, latch, output LC filter and rectifier snubbers removed to match the
simplified schematic, and the 20 kΩ bleeders added. The start-up network was removed, then restored on
3 Dec 2026 after the start-up run showed a 128 V overshoot without it. Rev 1.3 (3 Dec 2026): feedback senses
+HV to −HV, over-voltage failsafe (TL431 detectors, optocouplers, latches) with MODES 5 and 6, battery switch Q8
with its gate network, and the JLCPCB part values.
