# Development

## Layout

```
custom_components/honeywell_modbus/
├── brand/             Integration icon, taken from the honeywell entry in HA brands
├── device/            Device library: depends on modbus_connection only, never on HA
│   ├── const.py       Enums and the value ranges the spec allows
│   ├── controller.py  Shared base: polling, writing, the running state
│   ├── h46d1215.py    Humidity controller register map
│   └── h46d1217u.py   Purifier controller register map
├── connection.py      Config entry → ModbusSerialParams (serial port or socket://)
├── config_flow.py     Connection type → link settings → model + unit id; reconfigure swaps the link
├── coordinator.py     Polls every 15 s; reads back right after a write
├── entity.py          Shared entity base
└── humidifier / fan / sensor / binary_sensor / number / select / switch / button
tests/
├── device/            Library unit tests (modbus_connection's mock unit)
├── config/            Config of the dev HA instance tests/scripts/develop runs
├── ha/                HA integration tests (pytest-homeassistant-custom-component)
├── requirements_dev.txt  Packages tests/scripts/setup installs into .venv
├── scripts/           setup (.venv), develop (dev HA instance), simulate (simulated bus)
└── simulator/         RTU over TCP simulator (behaves per the spec) and the end-to-end
                       tests run against it: a real socket + tmodbus + HA's shared connection
```

- All register logic lives in the integration. A local serial port and a network bridge
  differ only in the link settings (`/dev/ttyUSB0` or `socket://bridge:8899`); the same RTU
  frames go over the wire either way.
- Each poll sends only 2 read requests per controller (nearby registers are read together).
- Entity unique ids are based on the config entry id, so reconfiguring the link keeps them.

## Tests and lint

```bash
tests/scripts/setup            # Create .venv with HA, the test harness, the Modbus backends and ruff
.venv/bin/python -m pytest     # All tests (about 3 s, no hardware needed)
.venv/bin/ruff check . && .venv/bin/ruff format --check .
```

## Run HA locally against the simulator

```bash
tests/scripts/simulate         # Simulated bus on 127.0.0.1:8899: slave 1 = purifier, slave 2 = dehumidifier
tests/scripts/develop          # http://localhost:8123
```

In HA, add the "Honeywell Modbus Controllers" integration → "Network bridge passing RTU
through" → host `127.0.0.1`, port `8899` → pick the model and unit id. Add each controller once.

To exercise the local serial path, `tests/scripts/simulate --serial` also opens `/tmp/ttyHONEYWELL`
through socat; pick "Local RS485 serial port" and enter `/tmp/ttyHONEYWELL` as the device.

The simulator drifts humidity, PM2.5 and CO2 according to the relays, and run times advance
60 times faster than real time (`--time-scale`). `python -m tests.simulator --help` lists
every option.

## Releasing

Bump `version` in `custom_components/honeywell_modbus/manifest.json`, then publish a
GitHub release tagged `v<version>` (for example `v0.1.0`). HACS installs the latest
release; without one it falls back to the default branch.
