"""
Scan voltages and temperatures with a Keysight DAQ970A and log them to CSV.

Hardware this is written for:
    - DAQ970A (or DAQ973A) data acquisition system
    - DAQM901A 20-channel multiplexer card in slot 1
    - channels 101-103: DC voltage, channels 104-105: type K thermocouples

SIMULATE = True runs against daq970a_sim.yaml (PyVISA-sim), so you can try the
script without the instrument. Set it to False when the DAQ970A is connected.
"""

import csv
import time
from datetime import datetime

import pyvisa

SIMULATE = True
VISA_ADDRESS = "TCPIP0::192.168.1.50::inst0::INSTR"

VOLTAGE_CHANNELS = [101, 102, 103]
THERMOCOUPLE_CHANNELS = [104, 105]
NUMBER_OF_SCANS = 3
SECONDS_BETWEEN_SCANS = 1
OUTPUT_FILE = "scan_log.csv"


def channel_list(channels):
    """[101, 102] -> '(@101,102)', the way SCPI wants it."""
    return "(@" + ",".join(str(channel) for channel in channels) + ")"


def open_instrument():
    if SIMULATE:
        rm = pyvisa.ResourceManager("daq970a_sim.yaml@sim")
    else:
        rm = pyvisa.ResourceManager()
    daq = rm.open_resource(VISA_ADDRESS, read_termination="\n", write_termination="\n")
    daq.timeout = 20000
    return rm, daq


def configure(daq):
    daq.write("*CLS")
    daq.write("*RST")
    daq.write("CONF:VOLT:DC AUTO," + channel_list(VOLTAGE_CHANNELS))
    daq.write("CONF:TEMP:TC K," + channel_list(THERMOCOUPLE_CHANNELS))
    daq.write("ROUT:SCAN " + channel_list(VOLTAGE_CHANNELS + THERMOCOUPLE_CHANNELS))


def read_scan(daq):
    """Run one scan and return the readings in channel order."""
    reply = daq.query("READ?")
    return [float(value) for value in reply.split(",")]


def main():
    rm, daq = open_instrument()
    try:
        print("Connected to:", daq.query("*IDN?").strip())
        configure(daq)

        channels = VOLTAGE_CHANNELS + THERMOCOUPLE_CHANNELS
        with open(OUTPUT_FILE, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["time"] + [f"ch{channel}" for channel in channels])
            for scan in range(1, NUMBER_OF_SCANS + 1):
                readings = read_scan(daq)
                writer.writerow([datetime.now().isoformat(timespec="seconds")] + readings)
                print(f"Scan {scan}: " + ", ".join(f"{value:.4f}" for value in readings))
                if scan < NUMBER_OF_SCANS:
                    time.sleep(SECONDS_BETWEEN_SCANS)

        print("Instrument error queue:", daq.query("SYST:ERR?").strip())
        print(f"Saved {NUMBER_OF_SCANS} scans to {OUTPUT_FILE}")
    finally:
        daq.close()
        rm.close()


if __name__ == "__main__":
    main()
