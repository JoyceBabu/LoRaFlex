"""Antenna data for the transmit-power cap. Edit for the antenna actually fitted.

The cap keeps e.r.p. within 10 mW (G.S.R. 347(E)): conducted dBm <= 10 - gain(dBd) + feed loss.
Use the manufacturer's gain for the fitted antenna (dBd = dBi - 2.15). 0 dBd and no feed loss
give a 10 dBm cap; an antenna with positive gain needs a lower cap.
"""
# BAT Wireless BW433JWX108-7KJ (datasheet https://datasheet.lcsc.com/datasheet/pdf/a31eb25bd562599e63ee1b58f66a36a6.pdf): -3.03 dBi measured at 433 MHz = -5.18 dBd.
ANTENNA_GAIN_DBD = -5.18
FEED_LOSS_DB = 0.0
