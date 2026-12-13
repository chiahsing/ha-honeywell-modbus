"""Raw register snapshots, addressed straight from references/spec.md.

The addresses are spelled out here on purpose rather than taken from the
library, so a wrong address in the library fails the tests.
"""

DEHUMIDIFIER_UNIT_ID = 2
PURIFIER_UNIT_ID = 1

DEHUMIDIFIER_RAW = {
    "holding": {
        0x00: 1,  # power on
        0x15: 62,  # humidity
        0x16: 55,  # target humidity
        0x17: 0xFFFD,  # humidity offset: -3
        0x18: 5,  # hysteresis
        0x1E: 0,  # auto off
        0x20: 2,  # power-on state: restore
        0x22: 1,  # beep
        0x23: 0,  # mode: dehumidify
        0x24: 1,  # output relay 1
        0x25: 1,  # output relay 2
        0x26: 0,  # output relay 3
        0x28: 10,  # filter limit: 10 x 100 h
        0x29: 3,  # filter: 3 x 100 h
        0x31: 2,  # RS485 address
        0x32: 0,  # 9600 baud
        0x33: 0,  # no parity
    }
}

PURIFIER_RAW = {
    "holding": {
        0x00: 1,  # power on
        0x01: 652,  # CO2
        0x02: 1000,  # CO2 set point
        0x03: 0xFFCC,  # CO2 offset: -52
        0x04: 50,  # CO2 hysteresis
        0x05: 1200,  # CO2 alarm
        0x06: 12,  # PM2.5
        0x07: 10,  # PM2.5 set point
        0x08: 5,  # PM2.5 offset
        0x09: 3,  # PM2.5 hysteresis
        0x0A: 30,  # PM2.5 alarm
        0x1E: 0,  # auto off
        0x1F: 0,  # standby mode
        0x20: 1,  # start-up page: last
        0x21: 1,  # backlight minutes
        0x22: 0,  # beep off
        0x23: 0,  # relay 4: PM2.5 high speed
        0x24: 0,  # relay 1: CO2 low
        0x25: 0,  # relay 2: CO2 high
        0x26: 1,  # relay 3: PM2.5 low
        0x27: 0,  # relay 4
        0x28: 1000,  # CO2 filter alarm hours
        0x29: 120,  # CO2 relay hours
        0x2B: 900,  # PM2.5 filter alarm hours
        0x2C: 345,  # PM2.5 relay hours
        0x2E: 2,  # display: PM2.5 and set point
        0x31: 1,  # device id
        0x32: 1,  # 19200 baud
        0x33: 1,  # even parity
    }
}
