# Thornroot

Thornroot is a dedicated security-learning system built on the Raspberry Pi Zero 2 W and Waveshare 2.13-inch V4 e-paper touchscreen. It inherits the original Pocket Terminal hardware and the LVGL keyboard, display, and partial-refresh implementation from Moss Mayhem, not its consumer apps.

## Current features

- **Radio:** read-only wireless interface, monitor-mode capability and driver inspection; detects the installed Nexmon utility. This is not yet a packet capture engine.
- **Devices:** enumerate Wi-Fi, Bluetooth, USB, I2C and SPI devices.
- **Terminal:** interactive local shell with touchscreen keyboard.
- **Settings:** Wi-Fi and Bluetooth configuration, local appearance preferences, diagnostics.

The AI, account portal, browser, music and productivity features are removed, along with their runtime dependencies. The launcher has four entries. There are no account credentials, PC backend, or remote login service.

## Install on the Pi

Use a separate checkout from Moss to keep the two projects and settings independent.

```sh
git clone --recurse-submodules -b thornroot-v1 https://github.com/utkarsharora100/pocket_terminal.git thornroot
cd thornroot
./setup.sh
```

Run setup as the normal user; it invokes sudo for missing distribution packages only. Enable SPI and I2C with Raspberry Pi configuration tools if needed. Setup builds the application, but does not patch wireless firmware or install an arbitrary kernel. Use `./setup.sh --no-launch` to install and compile without opening the UI, and `./thornroot` to start later.

The state directory defaults to `~/.local/share/thornroot`, separate from Moss. `THORNROOT_STATE` changes it. Existing OS packages are not uninstalled.

## Verify

```sh
make -j2 test
python3 services/main.py radio interfaces
python3 services/main.py radio capabilities
python3 services/main.py radio driver
```

The tests cover the four-app navigation, keyboard geometry, network controls, service execution, PTY, and e-paper refresh protocols. Real capture and monitor-mode transitions require validation on the target hardware. Nexmon support depends on the specific chipset revision, firmware and kernel. Capture should be performed only on networks in an authorized lab, never automatically on nearby networks.

## Planned next module

An explicit, locally controlled packet capture interface with validated monitor-mode support, bounded capture storage, frame statistics and PCAP export. No firmware modifications or capture run during startup.
