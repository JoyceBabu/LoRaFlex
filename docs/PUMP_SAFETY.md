# Pump application safety contract

These are mandatory application requirements. The generic board is not a safety-rated controller; the motor starter and hardware interlock require qualified electrical design, installation and functional testing. Never connect mains or motor current to LoRaFlex. The present repository does not implement or certify the external starter.

## Required behaviour

| Event | Required outcome |
|---|---|
| Boot, reset, brownout, power restoration, supply isolator turned back on | Remote output OFF; no automatic restart |
| Receiver unpowered, reset or not asserting PERMIT (REMOTE) | Motor stops: the PERMIT relay's normally open contact in the starter's stop circuit opens. In REMOTE the motor may run only while the receiver is powered and holds PERMIT ON; only LOCAL runs it without the receiver. |
| MCU reset, hang or flashing | START and PERMIT stay OFF; flashing only with the remote actuator path physically inhibited. |
| Fresh authenticated START in REMOTE | Start without a pre-start warning or deliberate delay (see Maintenance isolation). A new START still needs confirmed contactor dropout on IN2. |
| START with no contactor pickup (supply isolator off, starter fault) | Drop PERMIT and report the start as failed to the remote; never retry automatically. The pickup timeout is set on the bench. |
| STOP while running | Stop immediately upon receipt; no intentional delay |
| 60 minutes continuous remote operation | Automatic stop; duplicate START must not extend limit. 60 minutes is the maximum: application firmware stops at 59 minutes, timed conservatively from START assertion, and an independent external backstop must stop the pump at or before 60 minutes including its tolerance and contactor dropout. The reference model checks only the 60-minute maximum. |
| Switch to LOCAL during a run | Independent hardware inhibit; cancel/stop remote run; report override |
| LOCAL mode | Remote START rejected; local starter operates through existing controls |
| Return to REMOTE | Remain OFF until a new valid START |
| Open/disconnected override sense wire | Treat as inhibit |
| Forged/stale/replayed commands | Reject; never energize from them |
| MCU absent/crashed | Independent external interlock still operates; hardware fail-OFF design required |

Remote indicators should report actual pump state where feedback is available, and clearly distinguish commanded state, acknowledged state, unknown/stale status and local override. A relay command is not proof of motor operation. Link loss while running needs a documented bounded fail-safe policy agreed with the user; do not silently assume STOP can always be delivered. A remote STOP over RF is not an emergency-stop substitute. Preserve local stop, overload, dry-run and existing starter protections.

## Physical override

Large maintained case-mounted DPDT REMOTE/LOCAL toggle, preferably break-before-make; not a PCB tactile switch. One independent pole is a dry contact for IN1 sense (closed in REMOTE, open in LOCAL). Reference (Rev 0.5): J25 (J_FIELD_IN, JST-XH 7) pin 1 IN1 contact, pin 7 GND; R7 1k series, R6 4.7k pull-up to MCU3V3, C6 100 nF; JP1 IN1 row (pins 15-16) to GPIO20. The starter interface uses GPIO3 for the START pulse (J20 J_FIELD_OUT, JST-XH 8, pin 1; GND pin 7) and GPIO1 for PERMIT (J20 pin 3), both through 220 Ohm with fitted 10k pull-downs, driving an external opto-isolated relay module whose START and PERMIT channels are high-level trigger, and IN2 (J25 pin 3, via JP6 to GPIO0) for an NC mirror contact: IN2 low indicates contactor dropout only if the feedback circuit is intact (a short to ground looks the same); high means dropout unconfirmed and inhibits a new START. The board pull-ups for IN1 and IN2 sit on the peripheral side of JP1 and JP6, so a missing shunt also removes the pull-up from the MCU pin: the pump firmware must enable the MCU internal pull-ups on GPIO20 and GPIO0 so a missing shunt reads HIGH (inhibit, dropout unconfirmed), and this is tested with each shunt removed. IN1 LOW permits remote, HIGH inhibits. A shorted sense wire can falsely report remote; not safety-rated. Do not put any external voltage on J20 or J25. Use suitable protection/isolation for noisy or long wiring.

Wiring chosen on 2026-12-17 (DECISIONS.md), not yet built or tested: the low-voltage pole removes 5 V from the relay module and the PERMIT/backstop circuit in LOCAL, so neither the START nor the PERMIT relay can energise, and IN1 is sensed from that switched 5 V through a transistor instead of directly from a dry contact (5 V absent reads LOCAL). The mains pole bypasses the PERMIT contact in LOCAL only. Before connecting the pump: the electrician confirms the separation between the 230 V and 5 V poles, and a test shows that switching to LOCAL during a run stops the motor. The bypass may close before the contactor drops out, leaving the motor running; if it does, the wiring must change. Pressing STOP first is only an interim measure.

Other pole operates an independent external remote-enable inhibit circuit. A toggle alone is insufficient to guarantee stop/no-restart; qualified starter design must ensure transfer to local stops the remote run and local operation requires intended local controls, with safe return to remote. Hardware must ensure de-energize-to-stop and safe output during boot/reset; no bypass of protection. Actual starter wiring and coil/driver ratings are open verification items.

## Maintenance isolation

The motor and pump must be inside a locked guard or enclosure that only authorised maintenance staff open. The starter's supply isolator must be turned off before the enclosure is opened and stay off until it is closed again; with it off the starter must be unable to operate. This procedure, not the remote system, protects people at the pump, and it replaces the pre-start warning (DECISIONS.md, 2026-12-17). Setting LOCAL is not isolation: in LOCAL the starter still runs from its own controls.

Before the pump is connected, the electrician confirms that the isolator disconnects the phase conductor to the starter and the motor, not only the neutral. If the isolator can be turned on by someone who cannot see the open enclosure, it must be lockable.

## Delivery overpressure

A positive-displacement pump (for example a reciprocating piston pump) does not stop delivering against a closed outlet: pressure rises until a pipe, joint, belt or the motor fails, and a remote operator cannot see the delivery valve. For such a pump, one of these is required before remote operation:

- a pressure relief valve on the delivery side, upstream of any isolating valve, discharging to the sump or suction side and set below the pipework rating; or
- a site rule that delivery valves stay open, or are removed or locked open, whenever the selector is in REMOTE.

This is plumbing only; no board or firmware change. The starter's thermal overload is the last line of defence and trips only after the pressure has risen. The run limit also bounds dry running if the pump loses prime.

## Tests

Test immediate STOP, MCU reset and hang, override during a run, disconnected sense wire, return to REMOTE, the run limit (firmware stop at 59 minutes, backstop at or before 60), duplicated START, stale/forged packets, reboot/brownout, failed radio/link and lost ACK. With the supply isolator off: a remote START does not run the motor, PERMIT drops and the remote reports the start as failed; turning the isolator back on leaves the motor stopped. Test hardware interlock with MCU absent, hung or driver commanded ON. Start with dummy low-voltage load and verify actual feedback. Do not connect real pump until qualified review and installation-specific tests pass.
