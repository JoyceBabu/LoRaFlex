"""Adaptive SX1278 transmit power: reference controller, host-testable and MicroPython-compatible.

Not deployed firmware. Each unit runs one controller per peer for its own transmissions
(requests from the remote, ACKs and status from the pump end), because a link can be
asymmetric. The controller only chooses a level; the transport keeps its own bounded
retries, timeouts, airtime budget and link-loss policy. Power does not change airtime,
so escalation never adds transmissions.

Policy:
- Start at the configured default level, and again after every reboot.
- Transmissions that receive no valid authenticated ACK raise the level linearly in dB so
  that it reaches the legal cap RAMP_S after the first unanswered one, whatever the retry
  spacing; never above the cap. A responder that receives a repeat of a request it has
  already acknowledged treats that as a lost ACK.
- STOP (and any other safety-critical message) is always sent at the cap: delivery is
  not delayed by escalation.
- Step down towards the default, never below it:
  * when the peer reports, in its authenticated ACK, the SNR at which it received this
    unit's packet and the margin above the demodulation floor is comfortably large; or
  * otherwise by probing one step down after the level has held for a while. A probe
    that fails restores the previous level and doubles the hold time (bounded), so a
    marginal link does not keep losing packets to probes.
- Times are monotonic seconds supplied by the caller; deployed code must compute
  intervals wrap-safely (time.ticks_diff).
"""

# SX1278 PA_BOOST output (RegPaConfig PaSelect=1, OutputPower = Pout - 2): 2 to 17 dBm.
# The +20 dBm mode (RegPaDac 0x87) is deliberately not supported.
PA_BOOST_MIN_DBM = 2
PA_BOOST_MAX_DBM = 17

# India, G.S.R. 347(E) of 9 May 2022, 433.05-434.79 MHz: 10 mW e.r.p. (relative to a half-wave
# dipole), duty cycle <= 10 %, EN 300 220, equipment type approval required (rule 5).
ERP_LIMIT_DBM = 10.0
# Default start level: the PA_BOOST minimum, so the controller has the widest range to adapt over
# and uses no more power, current or channel than the link needs.
DEFAULT_DBM = PA_BOOST_MIN_DBM

RAMP_S = 30             # first unanswered transmission to the cap
STEP_DOWN_DB = 1
HOLD_S = 600            # time at a raised level before probing down without SNR reports
HOLD_MAX_S = 6 * 3600   # bound for the probe back-off
SETTLE_S = 60           # minimum time between SNR-driven steps down
SNR_KEEP_DB = 10        # margin above the demodulation floor to keep after stepping down

# SX1276/7/8 datasheet: minimum demodulation SNR by spreading factor.
SNR_FLOOR_DB = {6: -5.0, 7: -7.5, 8: -10.0, 9: -12.5, 10: -15.0, 11: -17.5, 12: -20.0}

SAFETY_CRITICAL = ('STOP',)


def legal_max_dbm(antenna_gain_dbd, feed_loss_db, erp_limit_dbm=ERP_LIMIT_DBM):
    """Highest whole-dBm conducted level that keeps ERP within the limit, clamped to PA_BOOST.

    antenna_gain_dbd is the antenna's gain over a half-wave dipole (dBi - 2.15); use the
    manufacturer's figure for the antenna actually fitted, never an optimistic guess.
    feed_loss_db is cable and connector loss between J2 and the antenna (0 if unknown).
    """
    limit = erp_limit_dbm - antenna_gain_dbd + feed_loss_db
    level = int(limit // 1)
    if level < PA_BOOST_MIN_DBM:
        raise ValueError('antenna gain too high: even the minimum PA_BOOST level exceeds the ERP limit')
    return min(level, PA_BOOST_MAX_DBM)


def pa_config(dbm):
    """RegPaConfig (0x09) value for a PA_BOOST level; RegPaDac (0x4D) stays 0x84."""
    if not PA_BOOST_MIN_DBM <= dbm <= PA_BOOST_MAX_DBM or dbm != int(dbm):
        raise ValueError('PA_BOOST level out of range')
    return 0x80 | (int(dbm) - PA_BOOST_MIN_DBM)


class TxPower:
    def __init__(self, max_dbm, default_dbm=DEFAULT_DBM, spreading_factor=9):
        if not PA_BOOST_MIN_DBM <= default_dbm <= max_dbm <= PA_BOOST_MAX_DBM:
            raise ValueError('need PA_BOOST minimum <= default <= max <= PA_BOOST maximum')
        if spreading_factor not in SNR_FLOOR_DB:
            raise ValueError('unsupported spreading factor')
        self.default = int(default_dbm)
        self.max = int(max_dbm)
        self.floor_snr = SNR_FLOOR_DB[spreading_factor]
        self.level = self.default
        self.changed_at = None      # when the level last changed (None: not yet used)
        self.hold_s = HOLD_S
        self.probe_from = None      # level to restore if the current probe fails
        self.fail_since = None      # first unanswered transmission of the current failure run
        self.fail_from = None       # level at which that run began

    def for_message(self, kind):
        """Level to transmit this message at."""
        return self.max if kind in SAFETY_CRITICAL else self.level

    def _set(self, level, now):
        self.level = max(self.default, min(self.max, level))
        self.changed_at = now

    def no_ack(self, now):
        """A transmission at the current level got no valid ACK (or, at a responder, the
        peer repeated an already acknowledged request). Returns the level for the next try.

        Escalation is timed, not counted: the level climbs linearly in dB from where the
        failures began and reaches the cap RAMP_S after the first unanswered transmission,
        however often the transport retries. The first retry goes out at the same level."""
        if self.probe_from is not None:
            # The probe failed: go back to the level that worked and probe less often.
            restore = self.probe_from
            self.probe_from = None
            self.hold_s = min(self.hold_s * 2, HOLD_MAX_S)
            self._set(restore, now)
            return self.level
        if self.fail_since is None:
            self.fail_since, self.fail_from = now, self.level
            return self.level
        elapsed = now - self.fail_since
        span = self.max - self.fail_from
        target = self.max if elapsed >= RAMP_S else self.fail_from + int(span * elapsed // RAMP_S)
        if target > self.level:
            self._set(target, now)
        return self.level

    def acked(self, now, peer_snr_db=None):
        """A transmission at the current level was acknowledged. peer_snr_db is the SNR the
        peer measured for this unit's packet, if its authenticated ACK reports it."""
        self.fail_since = None
        if self.changed_at is None:
            self.changed_at = now
        if self.probe_from is not None:
            self.probe_from = None      # the probe held: keep the lower level
            self.hold_s = HOLD_S
        if self.level <= self.default:
            return self.level
        since = now - self.changed_at
        if peer_snr_db is not None:
            margin = peer_snr_db - self.floor_snr
            if margin - STEP_DOWN_DB >= SNR_KEEP_DB and since >= SETTLE_S:
                self._set(self.level - STEP_DOWN_DB, now)
        elif since >= self.hold_s:
            self.probe_from = self.level
            self._set(self.level - STEP_DOWN_DB, now)
        return self.level

    def reset(self):
        """Back to the default level, e.g. after a radio reset or reconfiguration."""
        self.level = self.default
        self.changed_at = None
        self.hold_s = HOLD_S
        self.probe_from = None
        self.fail_since = None
        self.fail_from = None
