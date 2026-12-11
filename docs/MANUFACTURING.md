# Manufacturing and manual assembly

User selected LionCircuits bare PCB, manual assembly, approximately 10 identical units. No PCBA, CPL, stencil, assembly rails or panelization needed for the intended order. Keep BOM for procurement and population instructions. Do not permanently add process rails.

## Selected quotation settings

| Field | Selection |
|---|---|
| Layers | 2 |
| Material | FR4-TG135 |
| Thickness | 1.6 mm |
| Copper | 1 oz |
| Trace/spacing process | 6 mil standard |
| Minimum drill process | 0.30 mm standard |
| Discrete designs | 1 |
| Board type | Single PCB |
| Surface | Standard HASL (lead-bearing) |
| Mask | Green |
| High drill count | Verify final count with supplier |

Standard HASL selected because quoted lead-free HASL was substantially more expensive. Recheck pricing and requirements before ordering. Use lead handling hygiene, ventilation for soldering and appropriate waste disposal; reconsider finish if compliance or intended use changes. No need for advanced process unless actual design requires it. Standard dimensions are process limits, not preferred trace targets. Verify supplier limits before ordering.

PCB outline 110 × 80 mm (Rev 0.5); no strict maximum. The user values comfortable working space over aggressive shrinking. Obtain current quotes after layout; consider small prototype batch if cost/risk warrants. Avoid congestion; keep labels visible with modules mounted and accessible USB, antenna, jumpers, test points, M3 screws and sockets. THT thermal relief and comfortable pad sizes preferred; check actual lead dimensions and tolerances.

## Enclosure and damp locations

The pump-side unit is intended for damp locations. Moisture, condensation and flux residue cause corrosion, leakage and unreliable contacts; condensation from temperature cycling usually does more harm than the room humidity itself.

- Enclosure: sealed, with a gasketed screw-down lid and no external USB opening. Flash on the bench or with the lid open, after removing JP2 and physically inhibiting the actuator path (PUMP_SAFETY.md). An external USB port or hatch adds a seal that ages and makes it easy to connect USB with external 5 V present.
- Breathing: fit a screw-in membrane breather vent and a desiccant pack of self-indicating, cobalt-free silica gel (orange to green), or weigh the pack each time the box is opened. Check it at 1 month and 3 months, then set the replacement interval from what was seen. Mount the box vertically with cable glands at the bottom and drip loops on every cable, off cold walls and pipes and out of direct sun. Keep it separate from the starter and mains enclosure.
- 3D-printed enclosures: use PETG, ASA (if exposed to sunlight) or ABS, not PLA: PLA softens at about 55–60 °C, degrades in warm damp air and creeps under screw pressure. Do not use carbon-fibre or metal-filled filaments, which attenuate 433 MHz. FDM walls leak through layer lines unless designed for sealing: walls of at least 2.5–3 mm with at least four perimeters and about 1.5 mm solid top and bottom layers, printed hot enough for good layer bonding, then sealed with an epoxy brush coat or, for ABS/ASA, acetone vapour. Use a lid groove with a silicone, EPDM or TPU gasket and screws every 40–50 mm, heat-set brass inserts and stainless screws, and bought nylon cable glands (M12/M16 or PG7/PG9) rather than printed threads.
- LED window (proposed board, both units): the D1 window in the left wall is a hole through the 3 mm wall, 3.0 mm at both faces and 4.0 mm at mid-wall, so a silicone plug is held mechanically both ways. Print the wall solid around the hole and apply the epoxy sealing coat first. With the board removed, clean the hole with isopropyl alcohol, tape the inner face, fill from outside with clear neutral alkoxy-cure silicone (sold as non-corrosive or electronics-grade; oxime-cure types can attack copper and brass, *unverified* for a given product), strike it off flush with the outer face and let it cure before removing the tape, so the fill is flush with the inner face and clear of D1's lens. No bought insert. The handheld's charge-LED hole, in the bottom wall over the charger module's LED, is made the same way.
- Lid status LED (proposed board, receiver, optional): push the 3 mm LED into its lid hole and boss and epoxy it in, so the LED body seals the hole. Solder two stranded, silicone-insulated 26–28 AWG wires, colour-coded for polarity, to the leads, with heat-shrink extending about 5 mm past the epoxy edge. Solder the other ends into the two plated holes on the board and clamp the insulation at the tie point, 5–10 mm beyond the solder-stiffened length. Keep the lead just long enough to set the lid aside, and hold its fold in the lid clip or channel, well inside the gasket line and away from standoffs, the USB shell, the SMA hex and the pigtail. Close the lid checking that the lead never reaches the gasket groove or a screw boss.
- Board mounting: use the four M3 holes on standoffs into printed bosses with inserts, keeping the 3.5 mm screw keepouts clear. Leave headroom for U1 on its female headers (about 8.5 mm above the board), the radio carrier and mated JST plugs, and free space around the U1 antenna end. Test-fit standoffs, module heights and gland positions against the 1:1 print.
- Antenna: in a plastic enclosure the LoRa antenna can be internal on a short IPEX lead, away from the board and contactor wiring. A metal enclosure needs a sealed bulkhead (IPEX-to-SMA) and an external antenna. Record the fitted antenna's gain in `firmware/radio_config.py`, because the legal transmit cap depends on it.
- Assembly: remove flux with isopropyl alcohol and a brush after hand soldering. Prefer gold-plated contacts in damp service: machined-pin sockets for U3, gold-flash female headers for U1 and J2 and gold-flash shunts on JP1, JP3, JP5 and JP6. Optional acrylic conformal coating on the bare soldered board, keeping it off sockets, headers, shunts, JST connectors, the USB connector, buttons and the radio IPEX; do not coat the plug-in modules.
- Field contacts: the IN1/IN2 wetting current is only about 0.58 mA, which does not break through oxide films; specify gold or low-level auxiliary contacts, or an interposing relay with gold contacts, for the override and contactor-feedback circuits.
- Temperature: the Ra-02 module is rated −20 to +70 °C; shade the enclosure and measure its internal temperature in service.

## Fabrication output

Generate fabrication ZIP only from approved, filled CAD; include required copper/mask/silkscreen/outline and PTH/NPTH drill files. Inspect Gerbers and manufacturer preview; confirm dimensions, hole count, board orientation and no obsolete markings. Archive exact release commit, hardware revision and exported files separately from editable source. Keep source filenames stable; no revision suffix. Populate optional parts only as required by documented profile. No fabricated board is assumed functional before bench validation.
