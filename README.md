# Switch 2 Pro Bridge

[![Controller protocol tests](https://github.com/maxbruk/switch2pro-bridge/actions/workflows/protocol.yml/badge.svg?branch=main)](https://github.com/maxbruk/switch2pro-bridge/actions/workflows/protocol.yml) · [Download the latest release](https://github.com/maxbruk/switch2pro-bridge/releases/latest) · [Run a motion replay](#try-it-without-a-controller)

Use a Nintendo Switch 2 Pro Controller on Windows 10 or 11 x64 over USB-C or Bluetooth LE. Choose Xbox 360 output for XInput games, DualShock 4 for supported motion controls, or stream motion to an emulator over local UDP.

![A synthetic 64-byte USB report becomes a 100-byte DSU packet. The last 24 bytes contain six motion values.](docs/motion.svg)

## Connect a controller

1. Download the Windows x64 ZIP from [Releases](https://github.com/maxbruk/switch2pro-bridge/releases/latest), extract it and launch `Switch2ProBridge.exe`. The package includes the app and its driver installer.
2. Virtual Xbox and DualShock output require ViGEmBus. If the app reports it missing, use **Install Driver** or the included `drivers/ViGEmBusSetup_x64.msi`.
3. For USB, plug in a data-capable USB-C cable. For Bluetooth, hold the controller’s Sync button until the lights cycle, then choose **Connect Controller**.
4. Confirm stick, button and motion input in the live visualizer before starting a game.

| Goal | Choose | Check |
| --- | --- | --- |
| Standard Windows gamepad controls | Xbox 360 | Map GL and GR and choose physical or letter-based button layout |
| Gyro aiming in compatible games | DualShock 4 | Confirm the game accepts motion from a DS4 |
| Motion in a DSU client | Enable the DSU server | Point the client at `127.0.0.1` on UDP port `26760` |

The GUI also displays battery, connection latency and six motion axes. Use the rumble test to check feedback separately from the game. Release builds can lag behind [the source version](pyproject.toml).

## Try it without a controller

From the repository root, run the [motion replay](examples/motion.py) with [uv](https://docs.astral.sh/uv/). It uses the Python standard library, a synthetic report and a real UDP socket on an ephemeral loopback port. It needs no driver or physical controller.

```powershell
uv run --no-project --python 3.12 python -m examples.motion
```

```text
USB 64 bytes -> DSU 100 bytes | CRC32 OK
Acceleration Z 1.00 g | Gyroscope X 90.0 deg/s
```

The example decodes a centered pair of sticks, a pressed A button and a known tilt rate. It waits for subscription, sends one sample, verifies the response checksum and checks the motion values.

## Inside the bridge

| Stage | Implementation |
| --- | --- |
| Read reports | [USB](usb_connector.py) handles the leading report ID. [BLE](ble_connector.py) receives the payload directly. |
| Decode input | [Report parser](report_parser.py) unpacks two 12-bit sticks, radial deadzones, button flags and the 18-byte IMU block. |
| Send controls | [Controller manager](app_core.py) dispatches to [XInput](virtual_xinput.py) or [DualShock 4](virtual_ds4.py) and routes rumble back to the controller. |
| Stream motion | [DSU server](dsu_server.py) tracks subscribers, encodes six motion values and computes a CRC32 checksum for each packet. |
| Draw the input state | [GUI](gui.py) samples the latest controller state separately from the input thread. |

## Develop on Windows

```powershell
git clone https://github.com/maxbruk/switch2pro-bridge.git
cd switch2pro-bridge
$env:VGAMEPAD_SKIP_VIGEMBUS_INSTALL = "true"
uv sync --frozen --python 3.12
uv run python main.py
```

Use `uv run python main.py --cli` for headless mode, `uv run pytest -rs` for the full suite and `uv run python build_standalone.py` to package a Windows build into `dist/`. The source setup above leaves driver installation to the user. Some tests depend on Windows and the installed driver.

The app and packager use the checked-in icon. To regenerate the icon files separately, run `uv run --script generate_icon.py`. Only this optional artwork step needs Pillow.

[Windows CI](.github/workflows/protocol.yml) runs the replay, [parser tests](tests/test_report_parser.py), [UDP tests](tests/test_dsu_server.py) and [independent packet decoder](tests/test_dsu_oracle.py) without the driver. The [motion suite](tests/test_e2e_motion.py) follows synthetic reports through the output paths. Real pairing and motor feedback still require hardware.

## Project notes

Max Bruk built this project using AI-generated code. The report fixtures, packet decoder and loopback tests document how to check its behavior.

Independent interoperability project. Nintendo, Microsoft and Sony have no affiliation with this project. Product names identify compatible hardware and software.

[Max Bruk](https://github.com/maxbruk) · [MIT license](LICENSE)
