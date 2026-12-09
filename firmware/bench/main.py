"""Breadboard pump/switch bench controller with adaptive transmit power. Outputs are active
high, suitable for LED loads. Ported from the Dec 2026 bench firmware to protocol 1.0."""
import os
import struct
from time import ticks_ms, ticks_diff, ticks_add, sleep_ms
from machine import Pin, WDT
from esp32 import NVS
from cryptolib import aes
from protocol import (Link, Foreign, version_report, QUERY, START, STOP, REPORT,
                      OFF, WARNING, RUN, LOCAL, ZERO, NO_SNR, MAJOR, MINOR)
from airtime import DutyCycle, Monotonic
from radio_tx import Transmitter
from sx1278 import SX1278
from pump_control import Pump

carrier = globals().get("carrier")  # Injected by the universal PCB startup file.
monitor = globals().get("monitor_signal", False)
VERSION_REPORT_MS = 60000


def paired_link(is_pump):
    with open("/pump-pair.key", "rb") as f:
        key = f.read()
    if carrier:
        key = carrier.link_key(key)
    store = NVS("pump_pair")
    boot = store.get_i32("boot") + 1
    if not 0 < boot < 0x7fffffff:
        raise ValueError("Re-pair both boards")
    store.set_i32("boot", boot)
    store.commit()  # Reserve a unique range before sending even one frame.
    return Link(key, boot, is_pump, aes)


def make_radio(is_pump):
    sck, mosi, miso, cs = carrier.spi_pins if carrier else (
        (19, 18, 20, 1) if is_pump else (4, 6, 10, 5))
    return SX1278(sck, mosi, miso, cs)


def snr_q(radio):
    return NO_SNR if radio.snr is None else int(radio.snr * 4)


def rssi(radio):
    return 0 if radio.rssi is None else int(radio.rssi)


class PowerLog:
    """Print transmit level changes (always) and link figures (monitor_signal)."""
    def __init__(self, tx, who):
        self.tx, self.who, self.level = tx, who, None

    def __call__(self, note=""):
        level = self.tx.power.level
        if level != self.level:
            print("%s TX level %d dBm (cap %d)%s" % (self.who, level, self.tx.power.max, note))
            self.level = level


def pump_main():
    relay = Pin(carrier.run if carrier else 23, Pin.OUT, value=0)
    buzzer = Pin(carrier.warn if carrier else 16, Pin.OUT, value=0)
    selector = Pin(carrier.selector if carrier else 17, Pin.IN, Pin.PULL_UP)
    # Capture even a short break in the selector contact between loop samples.
    opened = bytearray(1)

    def inhibit(pin):
        opened[0] = 1
        relay.off()
        buzzer.off()

    def outputs(run, warn):
        relay.value(run and not opened[0] and not selector.value())
        buzzer.value(warn and not opened[0] and not selector.value())

    try:
        selector.irq(trigger=Pin.IRQ_RISING, handler=inhibit)
        pump = Pump(outputs, ticks_add, ticks_diff)
        link = paired_link(True)
        boot_id = struct.pack(">I", link.boot)
        radio = make_radio(True)
        clock = Monotonic(ticks_ms, ticks_diff)
        tx = Transmitter(radio, clock.ms, DutyCycle())
        log = PowerLog(tx, "Pump")
        log()
        last_report = None
        dog = WDT(timeout=5000)
        while True:
            now = ticks_ms()
            if opened[0]:
                opened[0] = 0
                pump.tick(now, False)
            pump.tick(now, not selector.value())
            packet = radio.poll()
            msg = link.open(packet) if packet else None
            if isinstance(msg, Foreign):
                if not msg.is_report and (last_report is None
                                          or clock.ms() - last_report >= VERSION_REPORT_MS):
                    print("Ignored protocol %d.%d frame; sending version report" % (msg.major, msg.minor))
                    if tx.send(version_report()):
                        last_report = clock.ms()
            elif msg and msg.kind in (QUERY, START, STOP):
                # The switch reports how it heard our last reply, or that it went missing.
                if msg.missed:
                    tx.power.no_ack(tx.now_s())
                else:
                    tx.power.acked(tx.now_s(), msg.snr)
                now = ticks_ms()
                pump.tick(now, not selector.value() and not opened[0])
                if msg.kind != QUERY:
                    pump.command(msg.kind, msg.token, boot_id, now)
                # The authenticated report ID doubles as the next grant.
                grant, reply = link.frame(REPORT, pump.state, reply=msg.ident,
                                          rssi=rssi(radio), snr_q=snr_q(radio))
                if tx.send(reply, safety=msg.kind == STOP):
                    if pump.state != LOCAL:
                        pump.grant(grant, now)
                else:
                    print("Reply withheld: duty-cycle budget")
                if monitor:
                    print("S -> P: RSSI %d dBm, SNR %s dB; reply at %d dBm"
                          % (rssi(radio), radio.snr, tx.power.for_message("STOP" if msg.kind == STOP else "")))
                log()
            dog.feed()
            sleep_ms(5)
    finally:
        relay.off()
        buzzer.off()


class Button:
    def __init__(self, read):
        self.read = read
        # A button held at startup must be released and pressed again.
        self.raw = self.stable = self.read()
        self.changed = ticks_ms()

    def press(self, now):
        raw = self.read()
        if raw != self.raw:
            self.raw, self.changed = raw, now
        if raw != self.stable and ticks_diff(now, self.changed) >= 35:
            self.stable = raw
            return raw == 0
        return False


def switch_main():
    link = paired_link(False)
    radio = make_radio(False)
    clock = Monotonic(ticks_ms, ticks_diff)
    tx = Transmitter(radio, clock.ms, DutyCycle())
    log = PowerLog(tx, "Switch")
    log()
    if carrier:
        panel = carrier.panel(radio.spi)
        on, off = Button(panel.on), Button(panel.off)
        indicators = panel.indicators
    else:
        green = Pin(3, Pin.OUT, value=0)
        red = Pin(0, Pin.OUT, value=0)
        on = Button(Pin(1, Pin.IN, Pin.PULL_UP).value)
        off = Button(Pin(21, Pin.IN, Pin.PULL_UP).value)

        def indicators(g, r):
            green.value(g)
            red.value(r)
    dog = WDT(timeout=5000)
    state, token = None, ZERO
    last_report = ticks_ms()
    next_query = last_report
    waiting = None
    expires = last_report
    sent_kind = None
    stop_until = None
    pending_start = None
    phase = False
    next_blink = last_report
    missed = 0
    heard_rssi, heard_snr = 0, NO_SNR
    foreign_note = None
    while True:
        now = ticks_ms()
        if ticks_diff(now, next_blink) >= 0:
            phase = not phase
            next_blink = ticks_add(now, 300)
        packet = radio.poll()
        msg = link.open(packet) if packet else None
        if waiting is not None and ticks_diff(now, expires) >= 0:
            # No confirmed reply: raise power for the next attempt.
            missed = min(missed + 1, 255)
            tx.power.no_ack(tx.now_s())
            log(" after %d unanswered" % missed)
            if monitor:
                print("No confirmed reply")
            waiting = None
            state = None
            pending_start = None
            next_query = now
        if isinstance(msg, Foreign):
            if foreign_note is None or ticks_diff(now, foreign_note) >= 10000:
                foreign_note = now
                print("Peer runs incompatible protocol %d.%d (this unit %d.%d); update both units"
                      % (msg.major, msg.minor, MAJOR, MINOR))
            state = None
        elif msg:
            if (msg.kind == REPORT and msg.reply == waiting
                    and msg.state in (OFF, WARNING, RUN, LOCAL)):
                heard_rssi, heard_snr = rssi(radio), snr_q(radio)
                tx.power.acked(tx.now_s(), msg.snr)
                missed = 0
                log()
                if monitor:
                    print("P -> S: RSSI %d dBm, SNR %s dB | pump heard us: RSSI %d dBm, SNR %s dB | TX %d dBm"
                          % (heard_rssi, radio.snr, msg.rssi, msg.snr, tx.power.level))
                waiting = None
                state, token, last_report = msg.state, msg.ident, now
                next_query = ticks_add(now, 2000 if state == WARNING else 6000)
                if state in (OFF, LOCAL) and sent_kind == STOP:
                    stop_until = None
        if ticks_diff(now, last_report) >= 10000:
            state = None
            pending_start = None

        start_pressed = on.press(now)
        stop_pressed = off.press(now)
        if stop_pressed:
            pending_start = None
            stop_until = ticks_add(now, 10000)
            waiting = None
        elif start_pressed and off.raw and off.stable and state == OFF and stop_until is None:
            pending_start = token

        if stop_until is not None and ticks_diff(now, stop_until) >= 0:
            stop_until = None
            state = None
        if waiting is None and not radio.transmitting:
            command = None
            if stop_until is not None:
                # Get a fresh pump boot ID if last STOP reported a timeout.
                command = QUERY if token == ZERO else STOP
            elif pending_start:
                pressed_token = pending_start
                pending_start = None
                if state == OFF and pressed_token == token and off.raw and off.stable:
                    command = START
            elif ticks_diff(now, next_query) >= 0:
                command = QUERY
            if command is not None:
                ident, frame = link.frame(command, token=token, rssi=heard_rssi,
                                          snr_q=heard_snr, missed=missed)
                if tx.send(frame, safety=stop_until is not None):
                    waiting, sent_kind = ident, command
                    expires = ticks_add(now, 2000)
                    if command == STOP:
                        token = ZERO
                    if command != QUERY:
                        state = None
                else:
                    # Duty-cycle budget exhausted. START is never retried automatically.
                    print("Transmission withheld: duty-cycle budget")
                    next_query = ticks_add(now, 5000)
                    if command == START:
                        state = None

        # Both solid = override; both blinking = stale / waiting for confirmation.
        indicators(state in (RUN, LOCAL) or (state in (WARNING, None) and phase),
                   state in (OFF, LOCAL) or (state is None and phase))
        dog.feed()
        sleep_ms(5)


board = os.uname().machine
if carrier:
    if carrier.is_pump:
        pump_main()
    else:
        switch_main()
elif "ESP32-C6" in board:
    pump_main()
elif "ESP32-C3" in board:
    switch_main()
else:
    raise ValueError("Unsupported board: " + board)
