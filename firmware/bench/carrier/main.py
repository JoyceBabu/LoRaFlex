"""Startup for the socketed universal carrier; install on both endpoints."""
from carrier_board import Carrier
from carrier_assignment import PUMP_ID, SWITCH_ID
carrier = Carrier(PUMP_ID, SWITCH_ID)
with open("/controller.py") as f:
    exec(f.read(), globals())
