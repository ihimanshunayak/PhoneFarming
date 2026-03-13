Device Control Layer — ADB & Device Providers
Purpose

Device control layer abstracts low-level commands to devices: shell, input events, file transfer, screenshot, device info.

Interfaces

ADB (primary): adb shell, input tap, screencap, adb push/pull. (Android official docs)

ADB over TCP (wireless debugging): supported on Android 11+ (or via initial USB pairing).

Device providers: local USB (host), ADB servers (adb-butler, provider processes used by device farm stacks).

Common commands / snippets
# list devices
adb devices

# tap
adb -s <serial> shell input tap 500 1200

# screenshot
adb -s <serial> exec-out screencap -p > screen.png

# push apk
adb -s <serial> install -r app.apk
Device providers & helper tools

minicap / minitouch (used by STF for fast screen stream & multitouch).

scrcpy (screen mirroring + control, high-performance).

Practical tips

Use serial as canonical execution key.

For many devices on one host, be aware of USB endpoint limits and power; prefer powered hubs and multiple host controllers. (USB spec practical limits)

References: Android ADB docs; OpenSTF provider docs.



# Device Control Layer

## Overview

The device control layer is responsible for communicating with Android devices.

The primary communication interface is Android Debug Bridge (ADB).

## Responsibilities

- detect connected devices
- send shell commands
- transfer files
- capture screenshots
- simulate user input

## Core Commands

adb devices
adb shell
adb push
adb pull

## Input Simulation

tap

adb shell input tap X Y

swipe

adb shell input swipe X1 Y1 X2 Y2

text input

adb shell input text "hello"

## Screenshot

adb exec-out screencap -p > screen.png