# Pump/switch bench firmware with adaptive transmit power

Breadboard bench firmware for the remote pump link, ported from the earlier bench firmware (kept outside the repository) to protocol 1.0. It keeps that firmware's pairing, buttons, indicators, grants and pump states. It adds automatic transmit power, a duty-cycle budget and a protocol version, and uses the 29-minute firmware run limit. Bench use with LED loads only; it is not deployed pump firmware. Requirements and limits: [FIRMWARE.md](../../docs/FIRMWARE.md) and [PUMP_SAFETY.md](../../docs/PUMP_SAFETY.md).

Boards: XIAO ESP32-C6 at the pump, C3 Super Mini at the switch, wired as for the earlier bench firmware (pins below). Keep both 433 MHz antennas fitted before any transmission.

## Files to copy to each board

From the repository root:

```sh
FW=firmware; B=firmware/bench
for board in id:58:E6:C5:10:49:DC id:44:B1:76:19:3C:98; do
    mpremote connect "$board" fs cp $FW/protocol.py $FW/airtime.py $FW/tx_power.py \
        $FW/radio_tx.py $FW/radio_config.py $FW/sx1278.py $B/pump_control.py :/
done
```

`main.py` is run, not installed, so the board's own startup program is unchanged. Delete the earlier `pump_link.py` and `pump_radio.py` from the boards only after this firmware works; the earlier firmware needs them.

Pairing: boards already paired for the earlier bench firmware keep `/pump-pair.key` and their NVS boot counter; do not re-pair them. Protocol 1.0 derives new direction keys from that key with a versioned label, and the boot counter keeps every frame identifier unique. `provision.py` is only for unpaired boards and refuses to overwrite a pairing (see its rules before using it).

Set `radio_config.py` to the gain of the antennas actually fitted before range tests. With the default 0 dBd and no feed loss, the cap is 10 dBm conducted.

## Run

Pump (C6) in terminal 1, then the switch (C3) in terminal 2. `monitor_signal` prints link figures for every exchange:

```sh
mpremote connect id:58:E6:C5:10:49:DC exec "monitor_signal = True" run firmware/bench/main.py
mpremote connect id:44:B1:76:19:3C:98 exec "monitor_signal = True" run firmware/bench/main.py
```

If `exec` followed by `run` does not keep the variable on your mpremote version, run without it: transmit level changes are always printed.

The program uses the hardware watchdog (5 s). After an interrupted run a board may reboot into its existing startup program.

## Transmit power and airtime

- Both units start at 2 dBm after every boot. While the switch gets no confirmed reply, it retries every 2 s and its level climbs linearly to the cap within 30 s. Each request tells the pump how many requests went unanswered and how well the last reply was heard, so the pump raises or lowers its reply level the same way.
- STOP, and the pump's reply to STOP, always go out at the cap.
- Levels step down 1 dB at a time, never below 2 dBm, when the other unit reports at least 10 dB SNR margin; without SNR reports a periodic probe is used.
- Each unit keeps a one-hour duty-cycle budget: routine traffic stops at 8 % (288 s of transmission per hour), STOP and its reply may use up to 10 %. A frame is about 308 ms; polling every 6 s uses about 5 %. A withheld transmission is printed; a withheld START is not retried.
- Units of a different protocol major version (including the earlier bench firmware) are never acted on. The pump answers such frames at most once a minute with a 5-byte version report; the switch prints "Peer runs incompatible protocol" and shows unknown status.

Printed lines: `Switch TX level 5 dBm (cap 10) after 3 unanswered`, `Pump TX level 4 dBm (cap 10)`; with `monitor_signal`, RSSI and SNR in both directions and the level used.

## Pins

C3 switch: radio SCK GPIO4, MOSI GPIO6, MISO GPIO10, NSS GPIO5, radio RST unconnected; green LED GPIO3, red LED GPIO0 (330 Ω); ON button GPIO1 and OFF button GPIO21 to GND. Disconnect any DIO0/DIO1 jumpers from GPIO3/GPIO0.

C6 pump: SCK D8/GPIO19, MISO D9/GPIO20, MOSI D10/GPIO18, NSS D1/GPIO1; run LED D5/GPIO23, warning LED D6/GPIO16, selector contact D7/GPIO17 to GND (closed = REMOTE). The radio is polled; DIO lines are not used.

These are the breadboard pins, not the LoRaFlex PCB map (`firmware/board_config.py`).

## Controls and indications

Unchanged from the earlier bench firmware. In REMOTE, a fresh ON press requests the five-second warning, then the run output; OFF cancels either stage. Repeated ON cannot extend the run; the run stops after 29 minutes. Timeout, reboot and LOCAL clear the run request. A held ON button at switch boot cannot start the pump. START needs a pump grant less than 15 s old; an unconfirmed START is never retried automatically. STOP has priority and is retried for up to 10 s.

| Switch indicators | Meaning |
|---|---|
| Red steady | Remote output off |
| Green blinking alone | Five-second warning |
| Green steady | Remote run output commanded |
| Both steady | Local override / remote inhibited |
| Both blinking | Starting up, awaiting confirmation, status unknown or incompatible peer |

## Bench acceptance

1. Host tests pass (`./validate_kicad.sh`, or `python3 firmware/bench/test_bench.py` and the firmware tests).
2. The earlier bench acceptance steps (selector open/closed, warning timing, OFF during warning, LOCAL during warning and run, power cycling each board, run limit now 29 minutes).
3. Adaptive power: with both units close, both stay at 2 dBm. Unplug the pump: the switch climbs to the cap within about 30 s and stays there. Plug it back in: both return towards 2 dBm (with SNR reports, about 1 dB a minute). Press OFF: the STOP is sent at the cap. Repeat with one antenna removed or shielded to see a partial climb.
4. Run the earlier bench firmware on one board: the other prints the incompatible-protocol message and acts on nothing.
5. Repeat over the real route; record levels, RSSI and SNR.

## Limits

The security model and limits of the earlier bench firmware are unchanged: an observer can detect and jam transmissions; stored keys, compromised firmware, restored flash images and physical bypass are out of scope; a genuine packet can be delayed within its freshness window. Radio STOP has no guaranteed delivery time and is not an emergency stop. The external interlock and runtime backstop in PUMP_SAFETY.md are required for any real pump.
