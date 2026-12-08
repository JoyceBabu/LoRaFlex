# Pump application safety contract

These are mandatory application requirements. The generic board is not a safety-rated controller; the motor starter and hardware interlock require qualified electrical design, installation and functional testing. Never connect mains or motor current to LoRaFlex. The present repository does not implement or certify the external starter.

## Required behaviour

| Event | Required outcome |
|---|---|
| Boot, reset, brownout, power restoration | Remote output OFF; no automatic restart |
| MCU reset, hang or flashing while a warning is active | The warning buzzer may stay on until firmware clears it at boot (accepted; see DECISIONS.md). START and PERMIT stay OFF; flashing only with the remote actuator path physically inhibited. |
| Warning not verified | Expander fault, expander reset or loss of the commanded warning during the five seconds cancels the pending START; every START needs a verified OFF state and a fresh full warning. |
| Fresh authenticated START in REMOTE | Five-second audible/visual warning before starting |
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

Large maintained case-mounted DPDT REMOTE/LOCAL toggle, preferably break-before-make; not a PCB tactile switch. One independent pole is a dry contact for J15 sense (closed in REMOTE, open in LOCAL). Reference: J15.1 OVR_CONTACT, J15.2 GND, R7 1k series, R6 10k pull-up to MCU3V3, JP1 row 11 to GPIO20. LOW permits remote, HIGH inhibits. A shorted sense wire can falsely report remote; not safety-rated. Do not put any external voltage on J15. Use suitable protection/isolation for noisy or long wiring.

Other pole operates an independent external remote-enable inhibit circuit. A toggle alone is insufficient to guarantee stop/no-restart; qualified starter design must ensure transfer to local stops the remote run and local operation requires intended local controls, with safe return to remote. Hardware must ensure de-energize-to-stop and safe output during boot/reset; no bypass of protection. Actual starter wiring and coil/driver ratings are open verification items.

## Tests

Test warning duration and immediate STOP, override during warning/run, disconnected sense wire, return to REMOTE, 30-minute timeout, duplicated START, stale/forged packets, reboot/brownout, failed radio/link and lost ACK. Test hardware interlock with MCU absent, hung or driver commanded ON. Start with dummy low-voltage load and verify actual feedback. Do not connect real pump until qualified review and installation-specific tests pass.
