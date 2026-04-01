#!/bin/bash
# PhoneFarming — Emulator Entrypoint Script (T077)
#
# Starts the Android emulator, waits for boot, and enables ADB TCP.

set -e

echo "============================================"
echo "  PhoneFarming Android Emulator"
echo "  Device: ${EMULATOR_DEVICE:-Samsung Galaxy S10}"
echo "  GPU Mode: ${GPU_MODE:-swiftshader_indirect}"
echo "============================================"

# Start the base image entrypoint (emulator + Appium)
/docker-android/mixins/scripts/start.sh &

echo "[*] Waiting for emulator to boot..."
TIMEOUT=120
ELAPSED=0

while [ $ELAPSED -lt $TIMEOUT ]; do
    BOOT_COMPLETED=$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || echo "")
    if [ "$BOOT_COMPLETED" = "1" ]; then
        echo "[✓] Emulator booted successfully!"
        break
    fi
    sleep 5
    ELAPSED=$((ELAPSED + 5))
    echo "    Waiting... ($ELAPSED/$TIMEOUT seconds)"
done

if [ "$BOOT_COMPLETED" != "1" ]; then
    echo "[✗] Emulator failed to boot within $TIMEOUT seconds"
    exit 1
fi

# Enable ADB over TCP on port 5555
echo "[*] Enabling ADB over TCP on port 5555..."
adb tcpip 5555 || true

# Disable animations for faster UI automation
echo "[*] Disabling animations..."
adb shell settings put global window_animation_scale 0.0 || true
adb shell settings put global transition_animation_scale 0.0 || true
adb shell settings put global animator_duration_scale 0.0 || true

# Keep screen on
adb shell settings put global stay_on_while_plugged_in 3 || true

echo "[✓] Emulator ready for PhoneFarming!"
echo "    ADB: port 5555"
echo "    VNC: port 6080"

# Keep the container running
wait
