"""Host-only reference state machine for pump safety contract.
Not real firmware, not a hardware interlock or an authenticated transport.
Events must arrive in chronological order. Application must use a monotonic
clock and immediately deassert the physical relay on any error/reset.

Tick semantics: `relay` and `buzzer` reflect the state as of the last call to
tick() or command(). A deadline that has passed takes effect only at the next
tick(), so in this model the relay can remain asserted between the deadline
and that tick. Deployed firmware must evaluate deadlines on the output path
and bound how long scheduling can delay deassertion. The model represents a
single logical remote-run output, not the START pulse, PERMIT and contactor
feedback of the intended starter interface.
"""
WARNING_S = 5
RUN_LIMIT_S = 1800
# A warning that is evaluated this late has no reliable meaning for people near
# the pump, so the start is cancelled instead of starting the pump late.
LATE_START_TOLERANCE_S = 1


class Pump:
    def __init__(self):
        self.remote_permitted = False
        self.state = 'OFF'
        self.deadline = None
        self.run_deadline = None

    @property
    def relay(self):
        return self.remote_permitted and self.state == 'RUNNING'

    @property
    def buzzer(self):
        return self.remote_permitted and self.state == 'WARNING'

    def stop(self):
        self.state = 'OFF'
        self.deadline = self.run_deadline = None

    def mode(self, remote_permitted):
        # Either mode transition cancels pending/running remote commands.
        if self.remote_permitted != remote_permitted:
            self.stop()
        self.remote_permitted = remote_permitted
        if not remote_permitted:
            self.stop()

    def command(self, action, now, authenticated=False, fresh=False):
        if not (authenticated and fresh):
            return False
        if action == 'STOP':
            self.stop()
            return True
        if action != 'START' or not self.remote_permitted or self.state != 'OFF':
            return False
        self.state = 'WARNING'
        self.deadline = now + WARNING_S
        return True

    def tick(self, now):
        if not self.remote_permitted:
            self.stop()
        elif self.state == 'WARNING' and now >= self.deadline:
            if now - self.deadline > LATE_START_TOLERANCE_S:
                self.stop()
                return
            self.state = 'RUNNING'
            self.run_deadline = now + RUN_LIMIT_S
        elif self.state == 'RUNNING' and now >= self.run_deadline:
            self.stop()
