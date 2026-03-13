"""
PhoneFarming - Live Task: Play Justin Bieber "Yummy" on YouTube
Device: OnePlus 6T (b227c657) | Resolution: 1080x2260

Usage:
    python run_youtube_task.py
    python run_youtube_task.py --query "Arijit Singh Tum Hi Ho"
    python run_youtube_task.py --video-id dQw4w9WgXcQ
"""
import subprocess
import time
import json
import os
import sys
from datetime import datetime

SERIAL = "b227c657"
TASK_ID = f"LIVE-{datetime.now().strftime('%Y%m%d%H%M%S')}"

log_entries = []


def adb_shell(cmd: str, wait: float = 1.0) -> str:
    """Run ADB shell command and return output."""
    full = f'adb -s {SERIAL} shell {cmd}'
    result = subprocess.run(full, shell=True, capture_output=True, text=True, timeout=15)
    output = result.stdout.strip()
    log_entries.append({
        "time": datetime.now().isoformat(),
        "command": cmd,
        "output": output[:200] if output else "",
        "ok": result.returncode == 0,
    })
    if wait > 0:
        time.sleep(wait)
    return output


def screenshot(name: str):
    """Take screenshot and save locally."""
    os.makedirs("task_screenshots", exist_ok=True)
    path = f"task_screenshots/{name}.png"
    subprocess.run(
        f"adb -s {SERIAL} exec-out screencap -p > {path}",
        shell=True, timeout=10,
    )
    print(f"  📸 Screenshot: {path}")
    return path


def verify_playback() -> dict:
    """Check media playback state via dumpsys."""
    raw = adb_shell("dumpsys media_session", 0)
    state = "unknown"
    for line in raw.splitlines():
        if "state=PlaybackState" in line:
            if "state=3" in line:
                state = "PLAYING"
            elif "state=2" in line:
                state = "PAUSED"
            elif "state=1" in line:
                state = "STOPPED"
            break
    return {"state": state, "raw": line.strip() if "PlaybackState" in line else ""}


def main():
    # ── Parse args ──────────────────────────────────
    query = "Justin Bieber Yummy official music video"
    video_id = "8EJ3zbKTWQ8"  # Justin Bieber - Yummy
    task_name = "Play Justin Bieber Yummy on YouTube"

    for i, arg in enumerate(sys.argv[1:], 1):
        if arg == "--query" and i < len(sys.argv):
            query = sys.argv[i + 1]
            video_id = None
            task_name = f"Play '{query}' on YouTube"
        elif arg == "--video-id" and i < len(sys.argv):
            video_id = sys.argv[i + 1]
            query = None
            task_name = f"Play video {video_id} on YouTube"

    print(f"\n{'=' * 55}")
    print(f"  🎬 TASK: {task_name}")
    print(f"  📱 Device: OnePlus 6T ({SERIAL})")
    print(f"  🕐 Started: {datetime.now().strftime('%H:%M:%S')}")
    print(f"{'=' * 55}\n")

    screenshots = []

    # Step 1: Wake screen
    print("[Step 1] Waking up screen...")
    screen = adb_shell("dumpsys power | grep 'Display Power'", 0.5)
    if "OFF" in screen:
        adb_shell("input keyevent KEYCODE_WAKEUP", 1)
        adb_shell("input swipe 540 1800 540 800", 1)
        print("  📱 Screen woken up")
    else:
        print("  📱 Screen already on")

    # Step 2: Home
    print("\n[Step 2] Going to home screen...")
    adb_shell("input keyevent KEYCODE_HOME", 1)

    # Step 3: Kill old YouTube
    print("\n[Step 3] Force-stopping YouTube...")
    adb_shell("am force-stop com.google.android.youtube", 1)

    # Step 4: Open video
    if video_id:
        print(f"\n[Step 4] Opening video directly (ID: {video_id})...")
        url = f"https://www.youtube.com/watch?v={video_id}"
        adb_shell(
            f"am start -a android.intent.action.VIEW "
            f"-d '{url}' com.google.android.youtube",
            5,
        )
    else:
        print(f"\n[Step 4] Searching YouTube for: {query}...")
        search_url = "https://www.youtube.com/results?search_query=" + query.replace(" ", "+")
        adb_shell(
            f"am start -a android.intent.action.VIEW "
            f"-d '{search_url}' com.google.android.youtube",
            5,
        )
        # Tap first result
        print("[Step 4b] Tapping first search result...")
        adb_shell("input tap 540 500", 4)

    screenshots.append(screenshot("video_playing"))

    # Step 5: Verify playback
    print("\n[Step 5] Verifying playback...")
    time.sleep(2)
    pb = verify_playback()
    focus = adb_shell("dumpsys window | grep mCurrentFocus", 0)
    screenshots.append(screenshot("final_state"))

    if pb["state"] == "PLAYING":
        print(f"  ✅ Video is PLAYING! ({pb['raw']})")
        status = "SUCCESS"
    else:
        print(f"  ⚠️  Playback state: {pb['state']}")
        status = "PARTIAL"

    print(f"  🎵 Focus: {focus}")

    # ── Save task log ───────────────────────────────
    task_log = {
        "task_id": TASK_ID,
        "task_name": task_name,
        "device": {
            "serial": SERIAL,
            "model": "OnePlus 6T (ONEPLUS A6010)",
            "android": "11",
            "resolution": "1080x2260",
        },
        "started_at": log_entries[0]["time"],
        "completed_at": datetime.now().isoformat(),
        "status": status,
        "video": {
            "video_id": video_id or "search",
            "search_query": query or "",
            "url": f"https://youtube.com/watch?v={video_id}" if video_id else "",
        },
        "playback": pb,
        "steps_executed": len(log_entries),
        "steps": log_entries,
        "screenshots": screenshots,
    }

    os.makedirs("logs", exist_ok=True)
    log_path = f"logs/task_{TASK_ID}.json"
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(task_log, f, indent=2, ensure_ascii=False)

    print(f"\n{'=' * 55}")
    print(f"  {'✅' if status == 'SUCCESS' else '⚠️'} TASK {status}")
    print(f"  📋 Log: {log_path}")
    print(f"  📸 Screenshots: task_screenshots/")
    print(f"  🕐 Finished: {datetime.now().strftime('%H:%M:%S')}")
    print(f"  📊 Steps: {len(log_entries)}")
    print(f"{'=' * 55}")

    return 0 if status == "SUCCESS" else 1


if __name__ == "__main__":
    sys.exit(main())
