# Pump application safety contract

These are mandatory application requirements. The generic board is not a safety-rated controller; the motor starter and hardware interlock require qualified electrical design, installation and functional testing. Never connect mains or motor current to LoRaFlex. The present repository does not implement or certify the external starter.

## Required behaviour

| Event | Required outcome |
|---|---|
| Boot, reset, brownout, power restoration | Remote output OFF; no automatic restart |
| MCU reset, hang or flashing while a warning is active | The warning buzzer may stay on until firmware clears it at boot (accepted; see DECISIONS.md). START and PERMIT stay OFF; flashing only with the remote actuator path physically inhibited. |
| Warning not verified | Expander fault, expander reset or loss of the commanded warning during the five seconds cancels the pending START; every START needs a verified OFF state and a fresh full warning. |
| Warning silent (sounder, driver or wiring fault) | With warning current feedback fitted, feedback that does not follow every beep of the warning pattern cancels the pending START and reports a warning fault to the remote. Feedback proves current, not audibility. |
| Fresh authenticated START in REMOTE | Five-second audible/visual warning before starting, sounded as a pulsed pattern |
| STOP during warning or running | Cancel warning or stop immediately upon receipt; no intentional delay |
| 30 minutes continuous remote operation | Automatic stop; duplicate START must not extend limit. 30 minutes is the maximum: application firmware stops at 29 minutes, timed conservatively from START assertion, and an independent external backstop must stop the pump at or before 30 minutes including its tolerance and contactor dropout. The reference model checks only the 30-minute maximum. |
| Switch to LOCAL during warning/run | Independent hardware inhibit; cancel/stop remote run; report override |
| LOCAL mode | Remote START rejected; local starter operates through existing controls |
| Return to REMOTE | Remain OFF until a new valid START |
| Open/disconnected override sense wire | Treat as inhibit |
| Forged/stale/replayed commands | Reject; never energize from them |
| MCU absent/crashed | Independent external interlock still operates; hardware fail-OFF design required |

Remote indicators should report actual pump state where feedback is available, and clearly distinguish commanded state, acknowledged state, unknown/stale status and local override. A relay command is not proof of motor operation. Link loss while running needs a documented bounded fail-safe policy agreed with the user; do not silently assume STOP can always be delivered. A remote STOP over RF is not an emergency-stop substitute. Preserve local stop, overload, dry-run and existing starter protections.

## Physical override

Large maintained case-mounted DPDT REMOTE/LOCAL toggle, preferably break-before-make; not a PCB tactile switch. One independent pole is a dry contact for IN1 sense (closed in REMOTE, open in LOCAL). Reference (Rev 0.5): J25 (J_FIELD_IN, JST-XH 7) pin 1 IN1 contact, pin 7 GND; R7 1k series, R6 4.7k pull-up to MCU3V3, C6 100 nF; JP1 IN1 row (pins 15-16) to GPIO20. The starter interface uses GPIO3 for the START pulse (J20 J_FIELD_OUT, JST-XH 8, pin 1; GND pin 7) and GPIO1 for PERMIT (J20 pin 3), both through 220 Ohm with fitted 10k pull-downs, driving an external opto-isolated relay module whose START and PERMIT channels are high-level trigger, and IN2 (J25 pin 3, via JP6 to GPIO0) for an NC mirror contact: IN2 low indicates contactor dropout only if the feedback circuit is intact (a short to ground looks the same); high means dropout unconfirmed and inhibits a new START. The board pull-ups for IN1 and IN2 sit on the peripheral side of JP1 and JP6, so a missing shunt also removes the pull-up from the MCU pin: the pump firmware must enable the MCU internal pull-ups on GPIO20 and GPIO0 so a missing shunt reads HIGH (inhibit, dropout unconfirmed), and this is tested with each shunt removed. IN1 LOW permits remote, HIGH inhibits. A shorted sense wire can falsely report remote; not safety-rated. Do not put any external voltage on J20 or J25. Use suitable protection/isolation for noisy or long wiring.

Other pole operates an independent external remote-enable inhibit circuit. A toggle alone is insufficient to guarantee stop/no-restart; qualified starter design must ensure transfer to local stops the remote run and local operation requires intended local controls, with safe return to remote. Hardware must ensure de-energize-to-stop and safe output during boot/reset; no bypass of protection. Actual starter wiring and coil/driver ratings are open verification items.

## Tests

Test warning duration and immediate STOP, MCU reset and hang mid-warning (warning clears at boot), disconnected sounder, open driver and feedback stuck high or low (START cancelled, fault reported), warning audibility at the installation, override during warning/run, disconnected sense wire, return to REMOTE, 30-minute timeout, duplicated START, stale/forged packets, reboot/brownout, failed radio/link and lost ACK. Test hardware interlock with MCU absent, hung or driver commanded ON. Start with dummy low-voltage load and verify actual feedback. Do not connect real pump until qualified review and installation-specific tests pass.
