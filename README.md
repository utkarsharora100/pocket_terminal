# Thornroot

Thornroot is a dedicated security-learning system built on the Raspberry Pi Zero 2 W and Waveshare 2.13-inch V4 e-paper touchscreen. It inherits the original Pocket Terminal hardware and the LVGL keyboard, display, and partial-refresh implementation from Moss Mayhem, not its consumer apps.

## Current features

- **Radio:** wireless adapter selection, monitor-mode controls, passive survey statistics, bounded PCAP capture, offline packet inspection, Wi-Fi security baselines and Bluetooth audits.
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

## Radio workbench

The six screens use actual installed tools, not simulated output. The radio launcher shares Moss Mayhem’s original borderless illustrated tiles, Patrick Hand font, monochrome palette, and animated woodland sprite. Its new icons are original SVG line art (radio sprout, firefly jar, leaf journal, seed toolbox, leaf shield and Bluetooth beetle); regenerate the compiled icons with `python3 tools/generate_radio_icons.py` on a development PC with Pillow and Inkscape. Neither tool is a runtime requirement.

- Adapter → Interfaces / Pick adapter: choose an actual wireless interface. Monitor ON/OFF invokes `airmon-ng` on the selected idle radio after explicit confirmation. Refresh the adapter list after enabling monitor mode, and select the resulting monitor interface.
- Capture → Configure: choose an interface, enter your authorized lab AP's BSSID and channel, choose 15, 30, or 60 seconds, and choose Survey CSV (Airodump-ng) or PCAP (tcpdump). Review the settings, then Start and confirm. Status shows approximate remaining time, capture size or AP statistics; Stop requests early termination.
- Archive: list up to ten captures, view the storage path, inspect the latest PCAP using tcpdump or TShark, or delete the latest capture after confirmation. Export via the terminal or SCP. Survey results retain selected AP statistics only.
- Tools: inspect interfaces, supported modes, drivers, Airmon-ng status/conflicts, and Nexmon firmware when the installed tool accepts the read-only queries.
- Wi-Fi audit: inspect the configured lab AP from the existing NetworkManager cache; save and compare its baseline; inspect non-secret local profile security policies; count management frames in the latest archived PCAP.
- BT audit: inspect the local controller, pairing/trust state and selected paired device; inspect declared GATT permissions on connected paired devices; take an eight-second local HCI event-count sample with btmon. This is not over-the-air Bluetooth sniffing.

See [Wireless security labs](docs/wireless-security-labs.md) for attack categories, practical audit exercises, interpretation and mitigations.

Capture writes local files under `~/.local/share/thornroot/captures`. Sessions have an exclusive lock, a hard duration limit, a 20,000-frame cap for PCAP, a per-file 16 MiB limit, and free-space checks. The PCAP snap length is 256 bytes. The tool never runs `airmon-ng check kill` or starts a capture by itself. It rejects radio changes on a PHY shared with an active connection or a global IP address. After capture, monitor OFF restores managed mode when supported by the driver; network reconnection depends on your OS configuration.

Aircrack-ng, tcpdump and TShark are installed by setup. Privileged operations use the existing OS authorization (`sudo -n`); Thornroot does not alter sudoers, add capabilities, or run the whole GUI as root. If noninteractive authorization is denied, the GUI reports it. Nexmon itself is not installed or patched by setup: confirm your existing firmware works with `iw dev` and actual authorized captures. The Radio tests run without hardware and cannot establish that the Pi's particular Broadcom firmware supports monitor mode.
