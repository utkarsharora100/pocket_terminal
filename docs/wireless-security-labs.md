# Wireless security labs

Use only instructor-owned equipment and authorized traffic. Thornroot uses real
radio and operating system observations. The audit reports are not proof of an
exploit or an exhaustive vulnerability scanner.

## Wi-Fi

| Attack surface | What to observe | Mitigation |
| --- | --- | --- |
| Passive traffic collection | Radio capture and offline frame counts | Encrypt wireless traffic and use end-to-end TLS |
| Weak or obsolete encryption | Lab AP security and local profile policy | Disable WEP and legacy WPA; use WPA2-AES or WPA3 |
| Rogue AP / impersonation | Same-name AP security differences and changes from a known baseline | Validate AP inventory and enterprise server certificates |
| Management-frame abuse | Deauthentication and disassociation frame counts | Require protected management frames where supported |
| Password guessing and WPS abuse | Review authentication policy; inspect router configuration manually | Long unique passwords, disable WPS, rate limits where supported |
| Enterprise authentication misuse | Review configured authentication policy and certificate validation manually | Validate the authentication server and prefer certificate-based authentication |
| Protocol implementation flaws | Inspect driver and firmware versions | Install supported security updates |
| Interference and availability | Observe connectivity and channel changes; the Pi is not a spectrum analyzer | Investigate interference and improve channel planning |

Try the following exercises on a dedicated spare lab AP:

1. Set its BSSID and channel in Radio > Wi-Fi audit > Lab target.
2. Refresh the ordinary Wi-Fi list if necessary, open Lab AP and save a known-good baseline.
3. Change the channel in the AP's own administrator interface, refresh the
   ordinary Wi-Fi list, and compare. Restore its settings and compare again.
4. Read Local profile. Compare the displayed authentication, protocol, cipher
   and PMF policy with the router's settings. A profile is not proof of the
   negotiated link security.
5. On an idle monitor-capable radio, use the existing Capture and Archive
   workflow for authorized management traffic. Frame counts summarizes the
   latest PCAP. Normal client connections and disconnections can produce these
   frames, so a count alone does not establish a malicious action.

## Bluetooth

| Attack surface | What to observe | Mitigation |
| --- | --- | --- |
| Unauthorized discovery or pairing | Controller visibility, pairability and trust policy | Disable discoverability/pairability when not needed |
| Impersonation and pairing interception | Paired device identity and metadata | Verify peer identity and use authenticated pairing when available |
| Excessive GATT permissions | Declared flags of characteristics on a connected paired lab device | Require appropriate link encryption/authentication and application authorization |
| Unexpected controller activity | Counts of local HCI command, event and data headers | Investigate unusual activity against a known-good local workload |
| Protocol and firmware vulnerabilities | Local controller and device inventory | Update firmware and remove unsupported devices |
| Radio-layer interception, replay and interference | Not measurable comprehensively with the Pi's ordinary Bluetooth controller | Use suitable lab instrumentation, authenticated encryption and current protocol implementations |

Pair and connect an instructor-owned BLE development board using Settings.
Open Radio > BT audit, review Controller and Pairing policy, then select the
board and inspect Device info and GATT flags. Compare its declared permissions
with the firmware configuration. The report does not access characteristic
values or establish whether a device properly enforces those flags.

Use HCI (8s) while the local controller performs normal activity; compare with
an idle sample. btmon observes the local Linux Bluetooth host/controller
interface, not arbitrary nearby over-the-air Bluetooth connections. The audit
retains only counts and does not export HCI payloads or raw logs.

## References

- [NIST SP 800-153: Guidelines for Securing Wireless Local Area Networks](https://csrc.nist.gov/pubs/sp/800/153/final)
- [NIST SP 800-121 Rev. 2: Guide to Bluetooth Security](https://csrc.nist.gov/pubs/sp/800/121/r2/upd1/final)
- [Wireshark WLAN capture setup](https://wiki.wireshark.org/CaptureSetup/WLAN)
- [Wireshark Bluetooth capture setup](https://wiki.wireshark.org/CaptureSetup/Bluetooth)
- [BlueZ Device API](https://bluez.readthedocs.io/en/latest/device-api/)
- [BlueZ GATT API](https://bluez.readthedocs.io/en/latest/gatt-api/)
- [Debian Bullseye btmon manual](https://manpages.debian.org/bullseye/bluez/btmon.1.en.html)
