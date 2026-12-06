"""Host-only reference state machine for pump safety contract.
Not real firmware, not a hardware interlock or an authenticated transport.
Events must arrive in chronological order. Application must use a monotonic
clock and immediately deassert the physical relay on any error/reset.
"""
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
        self.deadline = now + 5
        return True

    def tick(self, now):
        if not self.remote_permitted:
            self.stop()
        elif self.state == 'WARNING' and now >= self.deadline:
            self.state = 'RUNNING'
            self.run_deadline = now + 1800
        elif self.state == 'RUNNING' and now >= self.run_deadline:
            self.stop()
