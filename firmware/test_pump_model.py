import unittest
from pump_model import Pump

class SafetyContract(unittest.TestCase):
    def setUp(self):
        self.p = Pump()
    def start(self, t=0):
        self.p.mode(True)
        return self.p.command('START', t, authenticated=True, fresh=True)
    def test_boot_inhibit(self):
        self.assertFalse(self.p.relay)
        self.assertFalse(self.p.command('START', 0, True, True))
    def test_warning_and_stop(self):
        self.assertTrue(self.start())
        self.p.tick(4.99); self.assertFalse(self.p.relay); self.assertTrue(self.p.buzzer)
        self.p.tick(5); self.assertTrue(self.p.relay); self.assertFalse(self.p.buzzer)
        self.assertTrue(self.p.command('STOP',5,True,True)); self.assertFalse(self.p.relay)
    def test_stop_during_warning(self):
        self.start(); self.p.command('STOP',1,True,True); self.p.tick(6); self.assertFalse(self.p.relay)
    def test_local_during_warning(self):
        self.start(); self.p.mode(False); self.p.mode(True); self.p.tick(6); self.assertFalse(self.p.relay)
    def test_local_during_run_no_restart(self):
        self.start(); self.p.tick(5); self.assertTrue(self.p.relay)
        self.p.mode(False); self.assertFalse(self.p.relay)
        self.assertFalse(self.p.command('START',6,True,True))
        self.p.mode(True); self.p.tick(9); self.assertFalse(self.p.relay)
        self.assertTrue(self.p.command('START',10,True,True))
        self.p.tick(14); self.assertFalse(self.p.relay)
    def test_timeout_and_duplicate_start(self):
        self.start(); self.p.tick(5)
        self.assertFalse(self.p.command('START',100,True,True))
        self.p.tick(1804.99); self.assertTrue(self.p.relay)
        self.p.tick(1805); self.assertFalse(self.p.relay)
    def test_forged_and_stale(self):
        self.p.mode(True)
        self.assertFalse(self.p.command('START',0,False,True))
        self.assertFalse(self.p.command('START',0,True,False))
        self.assertFalse(self.p.relay)
    def test_reboot_no_restart(self):
        self.start(); self.p.tick(5)
        self.p=Pump(); self.p.mode(True); self.p.tick(100); self.assertFalse(self.p.relay)

if __name__=='__main__': unittest.main(verbosity=2)
