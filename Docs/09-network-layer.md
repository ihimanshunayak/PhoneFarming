# Network Layer

Devices can be connected via:

USB
WiFi ADB
Remote device bridges

## Connection Types

adb over usb
adb over tcp


Network Layer — ADB connections & proxies
Connection modes

USB (direct) — high reliability for local rigs.

ADB over TCP (wireless debugging) — Android 11+ improved wireless pairing; useful for remote devices on same LAN.

Remote device proxies (when devices are in remote locations): use secure tunnels, VPN, or specialized providers.

Proxy / IP management (note: only for legitimate testing)

If you must test with different network identities, use legitimate proxy providers or simulated networks in lab. Avoid any use that violates provider/platform ToS.

Practical notes

Avoid mixing many adb over tcp and USB on same host — causes enumeration complexity. STF docs mention such issues.