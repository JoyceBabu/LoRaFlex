"""Bench pump state machine (from the breadboard bench firmware). MicroPython and host."""
from protocol import START, STOP, OFF, WARNING, RUN, LOCAL, ZERO

WARNING_MS = 5000
RUN_LIMIT_MS = 29 * 60 * 1000   # firmware limit; the external backstop trips at or before 30 min
GRANT_MS = 15000


class Pump:
    def __init__(self, outputs, add, diff):
        self.outputs = outputs
        self.add = add
        self.diff = diff
        self.state = LOCAL
        self.token = ZERO
        self.deadline = 0
        self.expires = 0
        self.outputs(False, False)

    def enter(self, state, now):
        self.token = ZERO
        self.state = state
        self.outputs(state == RUN, state == WARNING)
        if state == WARNING:
            self.deadline = self.add(now, WARNING_MS)
        elif state == RUN:
            self.deadline = self.add(now, RUN_LIMIT_MS)

    def tick(self, now, remote):
        if not remote:
            if self.state != LOCAL:
                self.enter(LOCAL, now)
        elif self.state == LOCAL:
            self.enter(OFF, now)
        elif self.state in (WARNING, RUN) and self.diff(now, self.deadline) >= 0:
            self.enter(RUN if self.state == WARNING else OFF, now)

    def grant(self, token, now):
        self.token = token
        self.expires = self.add(now, GRANT_MS)

    def command(self, kind, token, boot_id, now):
        if self.state == LOCAL or token == ZERO:
            return
        if kind == STOP and token[:4] == boot_id:
            self.enter(OFF, now)
        elif (kind == START and self.state == OFF and token == self.token
              and self.diff(self.expires, now) > 0):
            self.enter(WARNING, now)
