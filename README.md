# SOLOMON — the little electronics workshop
An original monochrome programmable control panel for the Raspberry Pi Zero 2 W and Waveshare 2.13-inch V4 touch e-paper display (250 × 122, SSD1680 / GT1151).

The branch keeps Moss Mayhem's working display, touch, PTY and NetworkManager/BlueZ drivers. Its build uses only Solomon's workshop, terminal, radio room, script rack, and service dispatcher. Other inherited applications are not built or started.

## On your Pi

Run as your ordinary desktop/console user, not root. Enable SPI and I2C using Raspberry Pi configuration, then ensure the user has access to gpio, spi and i2c devices. Log back in if group membership changes.

```sh
git fetch origin
git switch solomon
git pull --ff-only origin solomon
git submodule update --init --recursive
sudo apt install build-essential python3 network-manager bluez python3-dbus shellcheck
make -j2
./solomon
```

The hardware build uses the same lgpio library configuration as Moss Mayhem. If lgpio development files are not installed, use the inherited tools/install_lgpio.sh or the existing .deps/lgpio installation (do not install alternative display drivers).

## Workshop
- Terminal opens a real persistent PTY shell. Command opens the on-screen keyboard; Ctrl-C interrupts; Reset restarts the terminal.
- Rack lists saved immutable scripts; press Portal to open the LAN editor. Connect Wi-Fi first. The portal prints the local HTTP URL; enter it on another device on that network.
- Radio room has Wi-Fi and Bluetooth scan, join/pair, saved devices and settings through NetworkManager and BlueZ.
- Only the person at the Pi can approve a new script revision. Tap its name, read the source (scrollable), and press Approve & run. Future taps on the exact approved revision run directly. Use the adjacent ? control to inspect and revoke approval.
- Active shows the current execution; Logs shows the bounded combined stdout/stderr.
- STOP sends termination to the script process group. A script intentionally daemonizing into a new process group may escape this control.

## Bash directives

```bash
#!/bin/bash
#@stage "Reading device"
uname -a
#@stage "Checking storage"
df -h
#@progress 50
#@message "Finishing report"
date
#@progress 100
```

Place directives between complete top-level Bash commands, not inside shell functions, multiline quotes, continuations or heredocs. The compiler substitutes quoted event writes. The script is checked with Bash -n both before and after compilation; ShellCheck findings are shown separately when available. Stage count is never treated as percentage. `#@progress N` marks a declared checkpoint, not measured progress. The status shows a final exit code and logs. The browser's runtime-test button saves an inert candidate; actual test code executes only after an explicit touch on Solomon. Tests can change the Pi just as normal runs can.

## Safety and limitations
This is a **password-free private-LAN editor**. Anyone on that LAN may inspect or replace drafts, so start it only when needed, close it afterward, and never forward port 8766. Payload limits and same-origin checks protect against accidental cross-site requests, not hostile LAN clients. Drafts are tied to source, name and artwork by SHA-256; remote edits create new unapproved revisions. The HTTP server has no remote execution or approval endpoint.

Scripts run without additional privileges; the runner uses Linux no-new-privileges and refuses to start as root. This is not a sandbox: approved shell code can access the current user's files, network and devices and must be trusted. Privileged scripts are not enabled in this version. For ordinary device settings, use NetworkManager/BlueZ permissions rather than launching the whole GUI with sudo.

The Python compiler/runner tests use real Bash and run via `make test`. Hardware checks still need a Pi and the existing panel. The artwork is stored as packed 1-bit LVGL images and regenerated with `python3 tools/solomon_art.py` (Pillow is only needed to regenerate art, not to run the Pi UI).

## Illustrated instrument library

Choose **Artwork** in the portal to browse 103 original illustrations, with category filtering, search, selection preview and live animation preview. Each approved revision carries the chosen art into the rack thumbnail and execution view. The home workshop has four time-of-day scenes. The 14 three-frame sequences respond to actual execution stages and completion/failure/cancellation; they do not loop on the e-paper display. Custom one-bit Label, Console and Sign fonts are compiled into the UI.

The asset sheets live in `design/collection-preview.png`, `design/home-variants.png`, and `design/font-preview.png`. They are review sheets, not runtime dependencies.

## Measured runtime progress

Solomon now shows a percentage only when a script or supported tool supplies it. The Bash API `solomon_progress completed total` reports completed units, including inside loops and functions. Both arguments must be nonnegative decimal integers, with a positive total and completed no greater than total. The runner calculates the integer percentage from these counters. Progress events travel on a separate descriptor, so they still work when regular stdout is redirected.

```bash
#!/bin/bash
set -e
#@stage "Hashing readable files"
mapfile -d '' -t files < <(find /etc -maxdepth 1 -type f -readable -print0)
total=${#files[@]}
done_count=0
if (( total == 0 )); then
    echo "No readable files found."
    exit 0
fi
solomon_progress 0 "$total"
for file in "${files[@]}"; do
    sha256sum -- "$file"
    ((++done_count))
    solomon_progress "$done_count" "$total"
done
#@stage "Finished hashing"
```

This measures the proportion of files hashed, not elapsed time or bytes. For a byte-based task, supply processed and total bytes instead. `solomon_indeterminate` clears progress when the next operation's total is unknown. `#@progress 50` is still supported but labelled "Checkpoint 50%" because it cannot establish real work completion. Uninstrumented commands display "Progress unknown", and a successful script exit is the only automatic 100% completion.

The `solomon_apt` helper invokes apt-get with its native APT::Status-Fd reporting enabled (e.g. `solomon_apt download PACKAGE`). Download/install percentages are scoped to their APT phase, not the full script. APT can estimate downloads when sizes are unknown, especially during updates. Solomon still runs scripts without root privileges, so `solomon_apt update` and `sudo apt update` cannot update system package lists in this release. The helper does not bypass that protection.
