# Honeywell Modbus (Home Assistant custom integration)

Controls two Honeywell controllers through Home Assistant's new Modbus architecture
(`modbus-connection` + `homeassistant.components.modbus.async_get_unit`):

| Model | Role | Main HA entity |
|---|---|---|
| H46D1215/U | Humidity controller → whole-house dehumidifier | `humidifier` (dehumidify) |
| H46D1217U | PM2.5 & CO2 controller → air purifier | `fan` (on/off) |

The register maps follow the Modbus tables in the controllers' installation manuals.

## Connecting to the bus

- Reach the RS485 bus through a local serial port (such as a USB adapter, `/dev/ttyUSB0`)
  or a transparent network bridge that passes RTU frames through over TCP. Modbus TCP
  gateways that translate the protocol are not supported (most can be set to transparent
  mode and then work as a bridge).
- Add one config entry per controller. Both controllers on one bus share a single
  connection through HA's modbus integration, which also suits the many transparent bridges
  that accept only one TCP client at a time.
- Reconfigure moves a controller to another link (say, from a serial port to a network
  bridge) and keeps its entities.

## Entities

| H46D1215/U | H46D1217U |
|---|---|
| humidifier: on/off, target humidity 30–80 (steps of 5), current humidity, action (drying/idle/off) | fan: on/off |
| sensor: humidity, filter run time | sensor: CO2, PM2.5, fan speed (off/idle/low/high), CO2/PM2.5 relay run time |
| binary_sensor: running | binary_sensor: running |
| button: reset filter run time | number: PM2.5 set point 5–60, CO2 set point 400–1200 (steps of 10) |
| | button: reset both run times |

Configuration category (panel settings you rarely touch):

| H46D1215/U | H46D1217U |
|---|---|
| number: auto-off timer 0–19 h, humidity offset ±9, hysteresis 0–10, filter time limit 500–5000 h (steps of 100 h) | number: auto-off timer; CO2 offset ±70 / hysteresis 10–100 / alarm 600–1999; PM2.5 offset ±50 / hysteresis 3–10 / alarm 5–30; backlight 0–60 min; two filter alarm hours 1–1999 |
| select: dehumidify/humidify mode, state after power-up | select: action below set points, relay 4 function, page after power-on, screen display |
| switch: touch sound | switch: touch sound |

Diagnostic category: both controllers expose their RS485 address, baud rate and parity
(read-only: changing them from HA would cut the link, so change them on the panel).

## Installation

Requires Home Assistant 2026.10 or later (it uses
`homeassistant.components.modbus.async_get_unit`); tested on 2026.10.4.

Install through HACS as a custom repository:

1. In HACS, open the ⋮ menu → **Custom repositories**.
2. Add `https://github.com/chiahsing/ha-honeywell-modbus` with the type **Integration**.
3. Find **Honeywell Modbus Controllers** in HACS, download it, and restart Home Assistant.
4. Go to **Settings → Devices & services → Add integration** and pick
   **Honeywell Modbus Controllers**. Add each controller once.

HACS then offers new releases as updates.

Development notes are in [tests/README.md](tests/README.md).
