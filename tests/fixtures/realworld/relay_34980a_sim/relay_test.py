"""
Step through the relays of an actuator card in a Keysight 34980A.

For every channel: close the relay, check that it closed, wait, open it again.

Card: 34938A 20-channel 5 A actuator in slot 3 (channels 3001-3020)

Install:
    pip install pyvisa pyvisa-sim

To try it without the instrument, leave SIMULATE set to True. To use the real
34980A, set SIMULATE to False and change ADDRESS to your instrument.
"""

import time

import pyvisa

SIMULATE = True
ADDRESS = "GPIB0::9::INSTR"
CHANNELS = [3001, 3002, 3003, 3004]
HOLD_TIME = 0.2  # seconds each relay stays closed


def connect():
    if SIMULATE:
        rm = pyvisa.ResourceManager("34980a_sim.yaml@sim")
    else:
        rm = pyvisa.ResourceManager()
    switch = rm.open_resource(ADDRESS)
    switch.read_termination = "\n"
    switch.write_termination = "\n"
    return switch


def cycle_relay(switch, channel):
    """Close and reopen one relay. Returns True when both steps are confirmed."""
    switch.write(f"ROUT:CLOS (@{channel})")
    closed = switch.query(f"ROUT:CLOS? (@{channel})").strip() == "1"
    time.sleep(HOLD_TIME)
    switch.write(f"ROUT:OPEN (@{channel})")
    opened = switch.query(f"ROUT:OPEN? (@{channel})").strip() == "1"
    return closed and opened


def main():
    switch = connect()
    print("Instrument:", switch.query("*IDN?").strip())
    print("Slot 3:", switch.query("SYST:CTYP? 3").strip())
    switch.write("*RST")

    failed = []
    for channel in CHANNELS:
        ok = cycle_relay(switch, channel)
        print(f"Relay {channel}: {'PASS' if ok else 'FAIL'}")
        if not ok:
            failed.append(channel)

    if failed:
        print("Relays to check:", failed)
    else:
        print(f"All {len(CHANNELS)} relays passed.")
    switch.close()


if __name__ == "__main__":
    main()
