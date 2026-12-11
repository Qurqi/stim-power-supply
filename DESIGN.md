# ±102 V flyback supply: how it works, part by part

Simplified design, rev 1.3, 3 Dec 2026 (feedback senses +HV to −HV, over-voltage failsafe and fault header, on-board battery switch). Read this next to the schematic (`KiCAD_schematics_and_pcb/power_supply.kicad_sch`).
Reference designators here match the schematic.

Where each number comes from:
**[calc]** TI LM5155/56 calculator (`calc/LM5155_flyback_calculator.xlsx`, inputs updated 2 Dec 2026 to this
design: 102.5 V, 0.342 A total (2 × 171 mA), 252 kHz, 5 µH / 9 mΩ primary, 0.875 Ω secondary, 68 ms soft start) ·
**[sim]** simulation (`sim/`; section 9 has the 3 Dec 2026 ngspice results for this circuit) ·
**[DS]** datasheet · **[H]** hand calculation shown here.

Nothing here has been built yet.

---

## 1. What it does

| | |
|---|---|
| Input | 9–12.6 V (3-cell Li-ion, or a bench supply set to 9–12.6 V) |
| Outputs | **+HV ≈ +101.4 V, −HV ≈ −101.4 V**. The loop regulates the span +HV to −HV at **202.8 V**, so any mismatch between the two transformers is shared by both rails (across all tolerances: about +99 to +107 V and −96 to −104 V [sim]) |
| Load | up to 171 mA per rail at 9 V input |
| How | one controller (U1) and one MOSFET (Q2) drive **two transformers in parallel**: T1 makes +HV and T2 makes −HV |
| Switching frequency | 252 kHz |
| Protection | an **over-voltage latch** per rail: above ±108.8 V for about 0.2 ms, U1 is stopped and held off until the battery is switched off (section 6a) |
| Also on the board | battery switch (SW1 + Q8), fused battery pass-through for the channel board (F2, J2), fault header J4 (DNP), OVP-disable jumper J5 |

```
                                    ┌──────── T1 ──► D2 ──► C16–C19 ──► +HV ─┐
 J1 ─► F1 ─► Q8 ─► VIN ─► C1–C9 ─────┤                                         ├─► J3 (to channel boards)
 9–12.6 V   (SW1)   │                 └──────── T2 ──► D4 ──► C20–C23 ──► −HV ─┘
                    │                      │                                 │
                    │                      Q2 (switch) ◄── U1 GATE           │
                    │                      │                                 │
                    │                      R6 (6 mΩ sense) ──► U1 CS         │
                    │                                                        │
                    │                  U1 COMP ◄── U3 opto ◄── U2 TL431 ◄────┤ (senses +HV to −HV)
                    │                  U1 UVLO ◄── latches ◄── U5/U7 opto ◄──┘ (over-voltage, each rail)
                    │
                    └─► F2 ─► J2 (battery out to channel board)
```

### The control loop in one paragraph
U1 turns Q2 on at the start of every cycle (252,000 times a second). While Q2 is on, current ramps up in the
transformer primaries and energy is stored in their cores. U1 watches that current through R6 and turns Q2 off once
it reaches a level set by the voltage on the **COMP** pin. When Q2 turns off, the stored energy comes out of the
secondaries through D2 and D4 into the output capacitors. If the span from −HV to +HV rises above 202.8 V, the TL431
(U2) conducts more and lights the optocoupler LED (U3) more. U3 then pulls COMP down, so each pulse stores less energy
and both rails come back down. Both rails are built from the same switch at the same moment; regulating their sum
means a mismatch between T1 and T2 is split between the rails instead of landing on −HV alone.

### Three grounds
| Net | What | Joined to |
|---|---|---|
| PGND | battery negative, power return of the switch loop | AGND at net tie NT1, next to U1 |
| AGND | U1's quiet ground (timing, soft start, UVLO, U3's emitter) | PGND at NT1 only |
| SGND | middle point between +HV and −HV, the output return | **nothing on the input side.** Only T1, T2, U3, U5 and U7 cross the gap |

SGND is kept isolated so the channel boards' own isolation barrier is not bypassed. Measure HV nodes against
TP10 (SGND) and primary nodes against TP9 (PGND). A scope ground clipped to the wrong one bridges the barrier.

---

## 2. Key numbers for the power stage [H]

Turns ratio n = Ns/Np = 10. The two 10 µH primaries in parallel act as one 5 µH primary.

**Duty cycle** (fraction of each cycle that Q2 is on). In a flyback, Vout + Vdiode = n · Vin · D / (1 − D), so
D = (Vout + Vd) / (Vout + Vd + n·Vin):

| Vin | D | Calculator |
|---|---|---|
| 9 V | (102.5 + 0.9) / (103.4 + 90) = **0.535** | 53.3 % [calc] |
| 12.6 V | 103.4 / (103.4 + 126) = **0.45** | |

**Power.** Pout = 2 × 102.5 V × 0.171 A = 35 W. At 86.5 % efficiency [sim], Pin = 40.5 W, so the input current at
9 V is about **4.5 A**.

**Primary current at 9 V, full load** (both transformers together):
- Average while Q2 is on: Iin / D = 4.5 / 0.535 = 8.4 A
- Ripple: ΔI = Vin · D / (L · f) = 9 × 0.535 / (5 µH × 252 kHz) = 3.8 A
- Peak ≈ 8.4 + 3.8/2 ≈ **10.3 A** (ideal). The simulation showed **14.2 A** [sim], which includes the turn-on
  spike and the transformers sharing current unevenly. Re-simulate.
- Each transformer carries about half of that.

**Reflected voltage.** While the secondary conducts, the primary sees Vout / n = 10.3 V on top of Vin.

**Inductance.** The calculator is entered as one equivalent converter: both rails' current (0.342 A) through
one 5 µH primary (two 10 µH in parallel). For its default 60 % ripple target it recommends 6.0 µH [calc]
(about 12 µH per transformer). With 5 µH the ripple is about 72 % instead of 60 %. That's acceptable: the peak
current is 9.2 A in total [calc], well under the 16.2 A limit. Per transformer it's the same thing: each 10 µH
primary carries one rail's current.

---

## 3. Input and controller sheet

### Input
| Ref | Value | Why |
|---|---|---|
| J1 | AMASS XT30PW-M, right-angle PCB male, 15 A | battery in: the usual 3S pack connector (the battery lead carries the XT30 female). Pin 1 = battery +, pin 2 = PGND: **check the +/− marks on the AMASS drawing against footprint pad 1** |
| F1 | 10 A MINI blade fuse in a Littelfuse 178.6764.0001 PCB holder | the battery fuse. Input current is about 4.5 A at 9 V and full load [H]. 10 A rides through start-up and still opens on a short |
| SW1 | Legion RT-S02-127-R4NBR round rocker, ON/OFF, through-hole (LCSC C18221853) | **battery on/off**. Bezel 23 mm, 16.5 mm tall above the board (panel cutout 20.2 mm if it goes through a lid). Rated 15 A 125 VAC but no DC rating is given, so it does not carry the battery current: it only switches Q8's gate (about 60 µA). Terminals 1 and 2 are joined inside the switch (common, to R58); terminal 3 goes to PGND when ON. OFF opens, and R57 holds Q8 off. Footprint `power_supply:SW_Rocker_Legion_RT-S02_Round_P7.00mm` drawn from the manufacturer drawing: check it against a sample |
| Q8 | DMP3013SFV P-MOSFET, −30 V, 9.5 mΩ | carries the battery current: about 0.2 W at 4.5 A [H]; VIN drops about 40 mV more at full load than without it [sim]. No PCB-mount switch was found with a DC rating for 5 A, which is why the current goes through a MOSFET |
| R57, R58, C30 | 100 kΩ, 100 kΩ, 10 nF gate to drain | R57 holds Q8 off. When SW1 turns on, R58 pulls the gate down and C30 (Miller capacitance) limits how fast VIN rises: VIN ramps over about 9 ms and the battery current peaks at 1.45 A while C1–C9 charge [sim], instead of a spark. Draws 63 µA from the battery while ON, nothing while OFF |
| C31 | 220 nF, gate to source | keeps Q8 off when the battery is plugged in with SW1 OFF. Without it, C30 drags the gate low as the source jumps up and Q8 passes about 9 A [sim]. With it: 1 mA [sim] |
| C1 | 330 µF 25 V electrolytic | bulk storage. Its internal resistance also damps the ceramics against the inductance of the battery leads |
| C2–C9 | 8 × 10 µF 50 V X5R 1206 (JLCPCB basic) | carry the switching ripple current, about 4.6 A RMS in total, so about 0.6 A each [sim]. A 50 V part keeps more of its capacitance at 12 V than a 25 V one; X5R is fine to 85 °C. Input ripple 0.21 V p-p [sim] |
| C10 | 100 nF | decoupling on U1's BIAS pin (tied to VIN) |

### Controller U1 (LM51551)
| Ref | Value | Calculation |
|---|---|---|
| U1 | LM51551DSSR | peak-current-mode controller. "51551" has hiccup protection: after 64 cycles at the current limit it stops for 32,768 cycles and then retries |
| C11 | 4.7 µF | decoupling for U1's internal VCC regulator, which runs the gate driver [DS] |
| R1 | 86.6 kΩ 1 % | sets the switching frequency. Calculator: 86.74 kΩ for **252 kHz** [calc]; 86.6 kΩ is the nearest 1 % value |
| R2, R3 | 150 kΩ, 30.0 kΩ (JLCPCB basic; same 6 : 1 ratio as the earlier 140 k / 28.0 k) | **undervoltage lockout**: U1 runs only when VIN is high enough. On: 1.5 V × (R2 + R3)/R3 = 1.5 × 180/30 = **9.0 V**. Off: U1 then pushes 5 µA into the pin, so it turns off at 1.45 V × 180/30 − 5 µA × 150 kΩ = 8.70 − 0.75 = **7.95 V** [calc]. The 1 V gap is needed because VIN sits about 0.5 V below the battery at full load and about 0.7 V below it during start-up (battery and lead resistance): with a 9.0 V battery at full load VIN averages 8.46 V and dips to 8.23 V, which keeps the pin at ≥ 1.51 V against the 1.45 V off point [sim]. An off point near 8.5 V would make a 9 V battery drop out and restart repeatedly. A battery at exactly 9.0 V sits on the on threshold, so whether it starts depends on the part's threshold tolerance; at 9.1 V and above it starts. The divider draws 50 µA from the battery while SW1 is on |
| C13 | 220 pF | filters switching noise off the UVLO pin: (150 k ∥ 30 k) × 220 pF ≈ 5.5 µs, about one switching cycle |
| R4 | 5.1 kΩ | pull-up from VCC to COMP. The optocoupler pulls COMP down against it. Calculator minimum: 2.69 kΩ [calc] |
| Q1, C12 | MMBT5401, 1 µF | **soft start**, explained below |
| NT1 | net tie | joins AGND to PGND at one point, next to U1 |
| — | U1 FB pin → AGND | FB is unused: feedback comes in through COMP from the optocoupler |
| — | U1 PGOOD | not connected |

**Soft start (Q1, C12).** At power-up the output is at 0 V, and a flyback needs output voltage to reset its
transformer each cycle. With nothing limiting it, current climbed to **26 A** in the first few ms [sim], against
the transformers' 10 A rating. U1's SS pin charges C12 slowly. Q1 is a PNP with its emitter on COMP and base on SS,
so COMP can never rise more than about 0.7 V above C12. The current limit therefore ramps up as C12 charges. In
simulation: 220 nF was too fast (hit the limit), 470 nF and 1 µF both worked. **1 µF** is fitted because it is a JLCPCB basic part (680 nF is not).
The calculator's minimum is 186 nF [calc]; it doesn't model the Q1 clamp, so the simulation result is the one to trust.
Q1 is an MMBT5401 (150 V PNP, JLCPCB basic); any small-signal PNP works here.

Soft start limits the *current*, but it can't see the output, so on its own it doesn't stop +HV overshooting.
That job belongs to the start-up network on the feedback sheet (section 6). Re-simulated 3 Dec 2026 without
the network: +HV peaked at 128 V with 680 nF, and still 124 V with C12 = 4.7 µF, so a slower soft start is not a fix.

---

## 4. Power stage sheet

| Ref | Value | Calculation |
|---|---|---|
| T1, T2 | Coilcraft DA2034-ALD | 10 µH ±10 %, 1:10, **10 A peak** (inductance still ≥ 9 µH at 10 A) [DS]. Each carries about half the primary current, so about 7 A at full load and 8.6 A at start-up [sim]. **The margin is thin.** Not stocked at JLCPCB: buy from LCSC (C5354095), Mouser or Coilcraft and hand-solder. Coilcraft's datasheet bars medical use without their approval |
| Q2 | CSD19531Q5A, 100 V, 6 mΩ | sees Vin + Vout/n = 12.6 + 10.3 = 23 V, plus the leakage spike that the clamp holds to about 33 V [sim]. 100 V rating = 3× margin. Conduction loss 0.27 W typ at 6.7 A RMS [calc]. Footprint `Package_TO_SOT_SMD:TDSON-8-1` (pads 1–3 source, 4 gate, 5 drain tab), KiCad's default for this TI symbol: compare with the land pattern in TI's CSD19531Q5A datasheet before ordering |
| R5 | 4.7 Ω | gate resistor. Slows the switching edges to reduce ringing. Starting value, tune on the bench |
| R6 | 6 mΩ 1 % 2512, 3 W | **current sense**. U1 ends the pulse when CS reaches its threshold; the limit is 100 mV / 6 mΩ ≈ 16 A (16.2 A including slope compensation) [calc]. Dissipation I²R ≈ 0.24 W [sim]. Kelvin-connect it |
| R7 | 200 Ω | in series to CS, for **slope compensation**, which stops subharmonic oscillation above 50 % duty. The calculator's condition is 30 µA × f × (1333 Ω + R7) ≥ 0.833 × R6 × (Vout/n) / L. With R6 = 6 mΩ that needs R7 ≥ **22 Ω** [H, calculator's formula], so 200 Ω has a large margin. (The calculator displays 424 Ω, but that's paired with its own recommended 7.8 mΩ sense resistor, not the 6 mΩ fitted.) Also forms the filter with C14 |
| C14 | 2.2 nF | CS filter: τ = 200 Ω × 2.2 nF = 440 ns, longer than the current spike at turn-on (charging transformer capacitance). At 470 pF U1 saw the spike as the limit and skipped pulses [sim] |

**Transformer pins** (from LCSC's EasyEDA data; check against Coilcraft's drawing before ordering):
primary starts pins 7–10 (dot), ends pins 3–6. The four primary windings are paralleled on the PCB.
Secondary pin 1 (dot) and pin 12. Pins 2 and 11 not connected.
- T1 (mirrored, 10 Dec 2026): pins 7–10 (dot) → SW, pins 3–6 → VIN; pin 1 (dot) → SEC_P → D2 → +HV, pin 12 → SGND.
  Both windings are reversed, so the flyback phasing is unchanged; what changes is which winding ends sit on the
  switching nodes. [sim] with an assumed 90 % of the 128 pF interwinding capacitance at the dot ends: T1 and T2 no
  longer match, +HV rises about 3 V (10 mA per rail) to 4.7 V (171 mA per rail, +105.8 V) and −HV falls by as much,
  T1 peak 8.5 A. See `T1_swap_test/sim/`. The rest of this document and `sim/stim_supply.cir` still describe the original T1 wiring.
- T2: pins 7–10 (dot) → VIN, pins 3–6 → SW; pin 1 → −HV, pin 12 → SEC_N → D4 → SGND

### Primary clamp (D1, R8–R10, C15)
Not all the flux in a transformer links to the secondary. The leftover "leakage inductance" (≤ 0.25 µH per
transformer [DS]) holds energy that has nowhere to go when Q2 turns off, so the SW voltage spikes. The clamp
catches it: D1 conducts once SW rises above the clamp node, C15 holds that node steady, and R8–R10 burn the energy.

| Ref | Value | Calculation |
|---|---|---|
| D1 | SS510C, 100 V 5 A Schottky | sees about 33 V reverse [sim] |
| R8–R10 | 3 × 300 Ω 2512 2 W in parallel = 100 Ω | clamp loss 1.3 W [sim], up to 4.5 W estimated [H], so 0.45–1.5 W per resistor. The clamp sits √(P·R) = 11–21 V above VIN. It must stay above the 10.3 V reflected voltage, or the clamp starts eating the main power |
| C15 | 100 nF 100 V | τ = 100 Ω × 100 nF = 10 µs, much longer than the 4 µs switching period, so the clamp voltage is steady |

---

## 5. HV outputs sheet (+HV and −HV, identical, plus J3)

| Ref (+ / −) | Value | Calculation |
|---|---|---|
| D2 / D4 | ES1J, 600 V 1 A ultrafast | reverse voltage = Vout + n·Vin = 102.5 + 126 = 228 V at 12.6 V in [H]. Ringing takes it to **389–470 V** [sim]. Average current = load = 0.171 A |
| C16–C18 / C20–C22 | 3 × 10 µF 200 V electrolytic | Calculator: ≥ 35 µF in total across both rails for a half-load step [calc]; 62 µF fitted. About 50 mA ripple current each vs 180 mA rated [H]. 200 V rating = 2× the rail |
| C19 / C23 | 1 µF 250 V X7R 1812 | low-impedance capacitor right at the diode, to carry the 252 kHz ripple the electrolytics can't |
| D3 / D5 | SMBJ130A TVS | catches fast spikes only. Stands off 130 V, so it doesn't conduct at 102.5 V; it cannot survive a sustained over-voltage. Sustained over-voltage is the failsafe's job (section 6a) |
| R11+R12 / R13+R14 | 2 × 10 kΩ 2512 in series (20 kΩ) | **bleeder**: drains the capacitors when power is off. I = 102.5/20 k = 5.1 mA, P = 0.53 W per rail (0.26 W per resistor, 2512 = 1 W). τ = 20 kΩ × 31 µF = 0.6 s, so about 3 s to discharge. Also a minimum load. Costs about 1 W across both rails |

**Ripple** (now that the LC filter is gone, J3 sees the raw rail). Charge drawn from the caps while D2 is off:
ΔV = I · D / (f · C) = 0.171 × 0.535 / (252 kHz × 31 µF) ≈ 12 mV [H], plus capacitor resistance × the diode's
current pulses, which is likely to dominate. **Re-simulate** and compare with what the channel boards accept.

**How the rails share.** The loop holds +HV − (−HV) at 202.8 V; how that splits between the rails depends on how
well T1 and T2 match (winding capacitance and leakage matter most, inductance less). Nominal parts: about +100.3 /
−100.7 V at full load [sim]. The tolerance sweep (run at a 204.8 V span, 53 of 62 runs completed) gave +HV 100.0 to
108.0 V and −HV −97.1 to −104.7 V; at 202.8 V that is about +99 to +107 V and −96 to −104 V. Before rev 1.3
only +HV was sensed and −HV took all the mismatch: −94.8 to −113.2 V, past the channel boards' 110 V limit.

---

## 6. Main feedback sheet

Job: compare the span from −HV to +HV with 202.8 V and push current through the optocoupler LED when it's too high.
The TL431, its lower divider resistor R18 and the cascode's Zener D6 sit on **−HV** (not SGND), so the divider
R15–R17 / R18 sees the full span. (A resistor from REF to −HV with the TL431 on SGND would not work: a more negative
−HV would then pull REF down and the loop would push *more* power into it.)
Problem: the TL431 is a 36 V part across a 205 V span. Fix: a 300 V transistor (Q3) takes the voltage instead.

```
 +HV ─┬───────────────┬───────────────┬──────────────────┐
      R22–R24         R19–R21         R15–R17            │
      45 kΩ           300 kΩ          199.5 kΩ (0.1 %)   │
      │               │               │                  │
     U3 LED           ├─ D6 12 V ─ −HV REF ──┬── R18 2.49 kΩ ── −HV
      │ (R25 across)  │  Zener        │      │
      KC ─────────── Q3 base          U2 TL431 (anode on −HV)   R26 + C24 from KC to REF
      │ (Q3 collector)│               (cathode ◄─ Q3 emitter)
      │
      └─► D7 ──► NSS ──┬── C25 2.2 µF ── SGND        start-up network
                       ├── R27 + R28 940 kΩ ── +HV
                       └── D8 ──► +HV
```

| Ref | Value | Calculation |
|---|---|---|
| R15–R17, R18 | 3 × 66.5 kΩ + 2.49 kΩ, all 0.1 % | **sets the voltage**: +HV − (−HV) = 2.495 V × (1 + 199.5 k / 2.49 k) = 202.4 V, plus about 0.4 V from the TL431's input current through 199.5 kΩ ≈ **202.8 V**. 1 mA through the divider, 0.2 W total. Three resistors in series because each 1206 can only stand about 200 V and 0.25 W; 67 V and 68 mW each. 66.5 kΩ is also the failsafe dividers' top value, so the board uses one 0.1 % 1206 part (67.3 kΩ and 71.0 kΩ are not stocked by JLCPCB) |
| U2 | TL431BIDBZR, 0.5 % | the 2.495 V reference and error amplifier, referenced to −HV. **TL431, not TL432**: the SOT-23 pinouts differ |
| Q3 | MMBTA42, 300 V NPN | **cascode**: base held 12 V above −HV, so the TL431 cathode (Q3's emitter) never goes more than about 11.3 V above its anode. Q3's collector takes the rest, about 116 V (KC is about +25 V, the emitter about −91 V) |
| R19–R21, D6 | 3 × 100 kΩ 1206, BZT52C12 | bias for Q3's base, now from +HV down to −HV + 12 V: 191 V / 300 kΩ = 0.64 mA, 0.12 W total, 41 mW per resistor |
| R22–R24 | 3 × 15 kΩ 0805 = 45 kΩ | sets the LED current: at most (101.4 − 12)/45 k ≈ 2 mA, 60 mW and 30 V per resistor. Calculator maximum is 76 kΩ, so the LED can always pull COMP fully down [calc] |
| R25 | 2 kΩ across the LED | the TL431 needs about 1 mA to work properly. The LED stays dark until about 1 V is across it, so the first ~0.5 mA goes through R25 and the TL431 is already biased before the LED begins to pull COMP |
| U3 | TCMT1108 optocoupler, CTR 1.0–2.6 | carries the error signal across the isolation gap as light. Collector → COMP, emitter → AGND |
| R26, C24 | 12 kΩ + 68 nF 250 V, KC to REF | **loop compensation**. Together with the TL431 they form an integrator with a zero at 1/(2π × 12 k × 68 n) = 195 Hz (12 kΩ is a JLCPCB basic value; the calculator's own suggestion is 12.2 kΩ). Calculator: crossover 674 / 748 / 792 Hz and phase margin 93° / 92° / 91° at 9 / 11.1 / 12.6 V, so stable [calc]. The calculator models a single output; with total sensing the divider is twice as large but sees twice the change (both rails move together), which equals a 101 kΩ single-rail divider, within 1.4 % of the 99.6 kΩ entered, so its loop results still apply. C24 now sees about 125 V (KC at +25 V, REF near −100 V); rated 250 V |
| C25 | 2.2 µF 250 V X7R (about 1.3 µF at 100 V bias) | **start-up network.** At power-up C25 is empty, so current flows +HV → R22–R24 → LED → KC → D7 → C25. The LED lights while +HV is still climbing and the loop throttles U1 early, instead of only after the TL431 wakes. The LED current is C25 × (rise rate of +HV), and the LED can carry at most about 2 mA, so +HV can rise no faster than about 2 mA / 1.3 µF ≈ 1.5 V/ms [H]. 100 V in 66–83 ms with nominal parts [sim] |
| D7 | BAS21, 250 V | connects KC to C25 only while C25 is below KC (start-up). Afterwards C25 sits near 102 V and KC near 26 V, so D7 is reverse-biased at about 76 V and the network is out of the loop |
| R27, R28 | 2 × 470 kΩ 0805 = 940 kΩ | tops C25 up to +HV after start-up (time constant 1.2 s), so D7 stays off. About 50 V and 5 mW each |
| D8 | BAS21, 250 V | when +HV falls (power off), empties C25 into +HV, so the next start-up is soft again. A restart within a second or two of switching off may still be less soft, because the 20 kΩ bleeders take that long to drain the outputs |

Feedback senses both rails directly at the output capacitors (there is no filter after them any more).

---

## 6a. Over-voltage failsafe and fault header (sheet OVER-VOLTAGE FAILSAFE AND FAULT HEADER)

Job: if either rail stays beyond ±108.8 V (dead feedback, a failed part, or something outside pushing a rail), stop
U1 and keep it stopped, and record which rail it was. It does not depend on any part of the main feedback loop.

**Detectors (secondary side), one per rail.** A TL431 compares a 0.1 % divider with its 2.495 V reference. The +HV
detector sits on SGND; the −HV one is a mirror image referenced to −HV. When a rail passes the trip level the TL431
conducts and lights its own optocoupler (U5 for +HV, U7 for −HV), powered from a local 12 V Zener rail.

**Latches (primary side), one per rail.** Each optocoupler sets a two-transistor latch (BC857 + BC847) powered from
VIN. A set latch pulls U1's UVLO pin to about 0.4 V through D11, which stops U1 (it turns off below 1.45 V). The latch
holds itself on, so the supply stays off even after the rails have collapsed, until VIN goes away (SW1 off or battery
removed) or RESET is shorted to PGND.

| Ref (+HV / −HV) | Value | Calculation |
|---|---|---|
| R30–R32 / R36–R38, R33 / R39 | 3 × 66.5 kΩ + 4.70 kΩ, all 0.1 % | **trip level** = 2.495 V × (1 + 199.5 k / 4.70 k) + 2 µA × 199.5 k = **108.8 V**. With the TL431B (0.5 %) and resistor tolerances: about 108.0 to 109.6 V, inside the channel boards' 110 V. The highest rail in the tolerance sweep, scaled to the 202.8 V span, is about 106.9 V, so a good board does not trip. 0.5 mA, 55 mW per divider |
| C26 / C27 | 47 nF | filter: (199.5 k ∥ 4.70 k) × 47 nF ≈ 0.22 ms, about 58 switching cycles. Ripple, switching spikes and load steps cannot trip it; only a sustained over-voltage can |
| U4 / U6 | TL431BIDBZR | comparator. Same part as U2 |
| R34 / R40, D9 / D10 | 100 kΩ, BZT52C12 | local 12 V rail for the LED: (102 − 12) / 100 k = 0.9 mA, 81 mW in R34. Keeps the TL431 cathode below its 36 V rating |
| R35 / R41 | 3.3 kΩ | LED series resistor. R34 already limits the LED to about 0.9 mA |
| U5 / U7 | TCMT1108 | carry the trip signal across the isolation gap. Collector from VIN through R42 / R46 (22 kΩ), emitter into the latch |
| Q4 + Q5 / Q6 + Q7, R43–R45 / R47–R49 | MMBT5401 + MMBT3904 (JLCPCB basic), 47 kΩ, 100 kΩ, 47 kΩ | the latch. 47 kΩ from VIN feeds it: about 0.2 mA while set, nothing while clear. R44 / R48 and R45 / R49 hold the transistors off until triggered |
| C28 / C29 | 10 nF | on the latch's NPN base: switching noise on the primary side must not set it |
| D11 | BAT54A (common anode on UVLO) | a set latch pulls UVLO to about 0.4 V. While both are clear the diodes are reverse-biased (latch node near VIN) and UVLO works normally |
| D12 | BAT54C (common cathode on RESET) | RESET: shorting it to PGND holds both latch bases near 0.3 V, so neither can set or stay set |
| J5 | 2-pin header, **OVP_DISABLE** | **bench bring-up only.** Jumper fitted: RESET held at PGND, so over-voltage shutdown and the fault flags are off. Jumper removed (normal): protection on. Losing the jumper turns protection back on, never off. With J5 fitted and the feedback dead, both rails run up to the TVS clamps at about 150 V [sim]: bring up on a current-limited bench supply |
| J4 | 1 × 9 pin header, **not fitted** (DNP) | **fault header**, primary side, for troubleshooting. Pins: 1 PGND · 2 battery before F1 · 3 VIN after F1 and the switch · 4 battery out after F2 · 5 VCC · 6 UVLO · 7 +HV latch · 8 −HV latch · 9 RESET. Supply pins go through 1 kΩ (R52–R55), UVLO and the flags through 10 kΩ (R56, R50, R51), so a slipped probe can't short anything. The flags read the latch's supply node: VIN = OK, below 1 V = tripped; shorting a flag can't set a latch. RESET is pin 9, far from PGND on pin 1, so a stray shunt can't leave protection disabled |

How to read J4 after a failure:

| Pin 2 | Pin 3 | Pin 4 | Pin 6 | Pin 7 / 8 | Meaning |
|---|---|---|---|---|---|
| low | low | low | low | — | no battery (or battery flat) |
| high | low | low | low | — | SW1 off, or F1 open |
| high | high | low | — | — | F2 open (channel board's battery feed) |
| high | high | high | below 1.45 V | both high | battery too low: U1 held off by UVLO (below 7.95 V falling) |
| high | high | high | about 0.4 V | 7 low | **+HV over-voltage trip** |
| high | high | high | about 0.4 V | 8 low | **−HV over-voltage trip** |
| high | high | high | above 1.5 V | both high | U1 enabled: look at pin 5 (VCC) and the test points |

Simulated with the final part values [sim]: feedback killed at 5 ms with 10 mA load (MODE 5): both latches trip about
1.1 ms later, U1 stops at once, and the rails peak at +110.2 / −110.1 V before decaying (the delay is the 0.22 ms filter
plus the rail climbing to the trip level at about 12 V/ms). −HV pushed by an outside fault (MODE 6): only the −HV latch
trips, so J4 shows which rail it was. Start-ups (MODES 3 and 4) and full load at 9 V: no false trip. With J5 fitted and
the feedback dead, nothing trips and both rails reach the TVS clamps (about 150 V), as intended for bring-up only.

---

## 7. Connectors and test points

| Ref | What |
|---|---|
| J1 | battery in, AMASS XT30PW-M (section 3) |
| SW1 | battery on/off rocker switch (section 3) |
| J2 + F2 (500 mA fuse) | battery pass-through to the channel board. **Molex Micro-Fit 3.0 43650-0203** (2-pin, right angle): 1 = BATT_OUT, 2 = PGND. Mates with channel board J2 (VBAT_IN) |
| J3 | +HV / SGND / −HV to the channel board. **Molex Micro-Fit 3.0 43650-0303** (3-pin, right angle): 1 = +HV, 2 = SGND, 3 = −HV. Mates with channel board J1 (HV_IN) |

J2 and J3 are the same parts with the same pinout as the channel board's inputs (Capstone-Stimulator-Channel,
`02_rev1_channel`, checked 3 Dec 2026). The J2 footprint is copied from the channel board library
(`lib/power_supply.pretty`, 3D model in `lib/3d_models`). J3 uses KiCad's 43650-0300 footprint, as the channel board does;
check the -0303's press-fit clip holes against the Molex drawing before layout. Micro-Fit 3.0 is rated 600 V, so 204 V
between +HV and −HV is fine. Headers and crimps are all tin.

Cables (one set per channel board, wired straight through: pin 1 to pin 1). Not on the schematic, so order them separately:

| Part | MPN (Molex) | Qty per channel board |
|---|---|---|
| Micro-Fit 3.0 receptacle, 3 circuits (HV cable) | 43645-0300 | 2 |
| Micro-Fit 3.0 receptacle, 2 circuits (battery cable) | 43645-0200 | 2 |
| Micro-Fit 3.0 crimp, female, tin, 20–24 AWG | 43030-0007 | 10 (6 + 4) |
| Wire, 22 AWG, rated ≥ 300 V | — | as needed |

| Ref | What |
|---|---|
| J4 (DNP) | fault header, 1 × 9, 2.54 mm (section 6a) |
| J5 | OVP_DISABLE jumper header, 1 × 2, 2.54 mm: **remove the jumper for normal use** |
| TP1–TP10 | plated holes (Keystone 5000-series footprint), not assembled: probe the hole or hand-fit a Keystone 5000 (red) / 5001 (black) loop. On the schematic each sits with its circuit: TP1 +HV, TP2 −HV, TP10 SGND on HV OUTPUTS; TP3 SW, TP4 SNS on POWER STAGE; TP5 COMP, TP6 UVLO, TP7 VCC, TP8 SS, TP9 PGND on INPUT AND CONTROLLER |
| TP1 +HV, TP2 −HV, TP10 SGND | output side: measure against **TP10** |
| TP3 SW, TP4 SNS, TP5 COMP, TP6 UVLO, TP7 VCC, TP8 SS, TP9 PGND | input side: measure against **TP9** |

---

## 7a. JLCPCB assembly (parts checked 3 Dec 2026)

Every assembled part has an LCSC number in its `LCSC` field and is in JLCPCB's assembly library. The schematic's
BOM export (`Reference, Value, Footprint, LCSC`, DNP excluded) is the JLCPCB BOM.

| | |
|---|---|
| Hand-fit, not assembled | **T1, T2** (DA2034-ALD: not in JLCPCB's library; buy from Coilcraft, Mouser or LCSC C5354095), the two **MINI blade fuses** (0297010.WXNV in F1, 0297002.WXNV in F2: push into the holders), J4 (DNP), test points (plated holes only) |
| Mix | 61 BOM lines: 28 basic and 6 preferred (no loading fee), 25 extended part numbers (each about $3 loading fee per order) |
| Through-hole | F1/F2 holders, J1 (XT30), J2/J3 (Micro-Fit), J5, SW1, C16–C18/C20–C22: need JLCPCB's THT assembly option |
| Watch at ordering | stock changes daily; the thinnest were Q8 DMP3013SFV-HXY (C22366584, about 680), SW1 RT-S02-127-R4NBR (C18221853, about 114: order spares), U1 LM51551DSSR (C778612, about 1,300). Short extended parts can be pre-ordered into your JLCPCB parts stock |

Cost-driven value changes (all re-simulated or re-checked in the calculator, none changes function):

| Was | Now | Why it is safe |
|---|---|---|
| R15–R17 67.3 k, R30–R32 / R36–R38 71.0 k, R33 / R39 4.99 k (0.1 %) | all tops 66.5 k, R33 / R39 4.70 k | 67.3 k and 71.0 k 0.1 % are not stocked. One shared value: rails ±101.4 V (was ±102.4), trip ±108.8 V (was ±109.4) |
| R2 / R3 140 k / 28.0 k | 150 k / 30.0 k (basic) | same 6 : 1 ratio: on 9.0 V, off 7.95 V (was 8.0) |
| R4 5.11 k, R26 12.7 k, R5 3.3 Ω | 5.1 k, 12 k, 4.7 Ω (basic) | pull-up well above its 2.69 k minimum; loop still 92° phase margin; gate resistor was a starting value |
| R19–R21 110 k, R22–R24 14.7 k (1206), R27/R28 499 k (1206) | 100 k (1206), 15 k (0805), 470 k (0805) (basic) | Q3 bias 0.64 mA; LED current 2 mA max (limit 76 k); 0805 rated 150 V, these see ≤ 51 V |
| C12 680 nF | 1 µF (basic) | 470 nF and 1 µF both simulated fine |
| C2–C9 10 µF 25 V X7R | 10 µF 50 V X5R (basic) | more capacitance left at 12 V bias |
| Q1 MMBT3906, Q4/Q6 BC857, Q5/Q7 BC847 | MMBT5401, MMBT3904 (basic) | any small-signal PNP / NPN works in these places. Q3 stays MMBTA42 (300 V needed) |
| SS510C, ES1J, BAT54A/C (extended or unassigned) | preferred SS510C, ES1J, BAT54A, BAT54C | same parts, no loading fee |
| J1 placeholder | AMASS XT30PW-M | standard 3S connector, 15 A, cannot be confused with J2/J3 |

---

## 8. Layout rules

1. **Switch loop.** C2–C9 → T1/T2 primaries → Q2 → R6 → back to C2–C9 carries 14 A pulses. Make this loop as small
   and wide as possible. It is the main source of noise.
2. **Parallel the transformer primaries** on the PCB: join pins 7–10 and pins 3–6 with short, wide copper.
3. **Symmetry.** Route T1 and T2 to VIN and SW with equal lengths so they share current evenly.
4. **Sense filter at the pin.** R7 and C14 next to U1, with C14 returned to U1's ground. Kelvin-connect R6.
5. **Two ground regions.** PGND/AGND pour on the input side, SGND pour on the output side. Keep a gap on every layer,
   crossed only by T1, T2, U3, U5 and U7. On the board (2 layers, 132 × 102 mm) the gap is a vertical keepout band
   (rule area ISOLATION_BARRIER, 4.73 mm, the transformers' own pin 1 to pin 3 gap) running top to bottom: primary on
   the left (battery in J1 and out J2 on the left edge, fault header J4 on the bottom edge), secondary on the right
   (J3 on the right edge). T1 and T2 are rotated 90° and stacked; U5 sits above T1, U3 between them, U7 below T2. Both
   fail-safe latches, D11 and D12 sit together above J4 (left of U1), so only the four opto lines (OVP_TRIG/OVP_G
   from U5, OVN_TRIG/OVN_G from U7) run any distance. Each detector's opto end (U4/R35, U6/R41) sits beside its
   optocoupler and the +HV/−HV ends of its strings face the rail capacitors. The feedback's R25, Q3 and U2 sit at
   U3's LED pins, with the strings running right toward the +HV trunk to J3. The −HV detector (R36–R41, U6, D10, C27) and the feedback's U2, R18, D6
   are referenced to −HV: keep them on the output side next to −HV. The transformer limits the gap: 4.73 mm pad to pad between its primary and
   secondary pins.
6. **High voltage spacing.** The rails are 205 V apart and SEC_P/SEC_N ring to 390–470 V. JLCPCB's minimums are
   manufacturing limits, not voltage clearances: give these nets extra room.
7. **Resistor strings** (R15–R17, R19–R21, R22–R24, bleeders): lay out in a line so the voltage steps down along
   the board.
8. **Quiet nodes.** Keep U2's REF pin and the KC node away from SW, SEC_P and SEC_N.
9. **Heat.** R8–R10 dissipate 1.3–4.5 W: give them copper and keep them away from the electrolytics.
10. **Hand-fit parts.** T1 and T2 are about 30 × 25 mm and 11.4 mm tall, gull-wing SMD.
11. **Battery path.** J1 → F1 → Q8 → VIN carries 4.5 A: wide copper, Q8's drain pad on a copper area. SW1 where a
    finger can reach it (23 mm bezel, 16.5 mm tall); its traces only carry gate current.
12. **Fuse holders.** F1 and F2 are the same MINI blade holder: leave finger room to pull the fuses.
13. **Failsafe dividers** (R30–R32, R36–R38): in a line like the other strings; C26 / C27 right at the TL431 REF pins.
14. **Hand soldering.** All chip resistors and capacitors use KiCad's hand-solder footprints (longer pads); 0603 is
    the smallest part. U1 (WSON-12), Q2 (SON 5 × 6) and Q8 (DFN 3 × 3) have pads under the body: hot air or a hotplate.
15. **Tuning parts: keep them reachable** (not under T1/T2, the electrolytics or the fuse holders, values on the
    silkscreen if space allows): R5 (gate drive), R7 / C14 (current-sense filter), R1 (frequency), R2 / R3 (UVLO),
    R26 / C24 (loop compensation), C12 (soft start), R22–R24 and R25 (LED current), C25 / R27–R28 (start-up network),
    R18 (output span; all three dividers share R15–R17's 66.5 k value), R33 / R39 and C26 / C27 (trip level and delay),
    R58 / C30 / C31 (switch-on ramp).

---

## 9. What to simulate, then check on the bench

Simulated 3 Dec 2026 with the final (JLCPCB) part values (ngspice, `sim/stim_supply.cir`). All of it still needs
checking on the bench.

| # | Check | Simulation result | Bench |
|---|---|---|---|
| 1 | **Start-up overshoot** (channel boards limited to 110 V) | no overshoot: +HV peaks at its final value (99.9 V at 91 mA, 100.9 V with an idle channel board). 128 V without the start-up network | scope on +HV and −HV |
| 1a | **Tolerance sweep** (62 start-ups at a 204.8 V span, 53 completed, see `sim/README.md`) | highest rail 108.0 V (+HV, idle board), about 106.9 V at the final 202.8 V span; transformer ≤ 8.6 A; current limit never reached; no UVLO dropouts. Before total sensing −HV reached −113.2 V | measure both rails at idle on several boards |
| 1b | **Battery switch** | SW1 on: VIN ramps over about 9 ms, battery peak 1.45 A. Battery plugged in with SW1 off: 1 mA, Q8 stays off | scope VIN at switch-on |
| 1c | **Over-voltage failsafe** | trips about 1.1 ms after the feedback dies, rails peak at ±110.2 V; one-rail faults trip only that latch; no false trips | lift U3's LED with J5 out: the supply must latch off |
| 2 | **Output ripple at J3** (no LC filter any more) | 0.48 V p-p on +HV, 0.45 V p-p on −HV at 171 mA, 9 V | check the channel boards tolerate it |
| 3 | Start-up current in T1/T2 (limit 10 A) | 6.3 A at 91 mA load | |
| 4 | Regular switching with C14 = 2.2 nF | not checked (the controller model is simplified) | look for skipped pulses on SW |
| 5 | Rail levels at full load | 9 V: +100.5 / −101.9 V; 12.6 V: +100.5 / −101.2 V (nominal 11 / 9 µH transformer mismatch) | |
| 6 | D2/D4 reverse voltage (600 V part) | 408 V at 9 V (481 V at 12.6 V, previous run) | |
| 7 | Clamp loss (R8–R10) and transformer temperature at full load | 1.59 W clamp; 34.6 W out for 41.5 W in (83 %) | measure temperatures |

---

## 10. Removed in this simplification

All of it is in `../stim-power-supply-BACKUP-2026-12-02.tar.gz` if needed later. The start-up network was
removed too, then restored on 3 Dec 2026 (as C25, D7, D8, R27, R28) after simulation showed +HV overshooting to 128 V without it.

| Removed | What it did | Consequence |
|---|---|---|
| Two over-voltage trip blocks + latch (37 parts) | shut the supply off and held it off if either rail passed 109.8 V | **Restored in rev 1.3** as a simpler block (section 6a): one TL431 detector and one latch per rail, plus the fault header and the OVP-disable jumper |
| Output LC filter (L, ferrite bead, 1 µF, damping 10 µF + 10 Ω per rail) | cut ripple to 6–7 mV | see check 2 above |
| Rectifier RC snubbers (220 Ω + 22 pF footprints) | optional, for bench tuning of diode ringing | add back if D2/D4 ringing is too high |
| Compensation footprints (249 kΩ + 4.7 nF, do-not-fit) | unused | — |
| 9 V LDO (already replaced by F2/J2 before this) | — | — |
