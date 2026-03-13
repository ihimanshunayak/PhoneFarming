"""
Real device integration test for PhoneFarming.
Tests all core modules against the connected OnePlus 6T.
"""
import sys
import os
import traceback

os.chdir(os.path.dirname(os.path.abspath(__file__)))
SERIAL = "b227c657"
passed = 0
failed = 0
results = []

def test(name, fn):
    global passed, failed
    try:
        result = fn()
        passed += 1
        results.append(f"  \u2705 {name}: {result}")
        print(f"  \u2705 {name}: {result}")
    except Exception as e:
        failed += 1
        results.append(f"  \u274c {name}: {e}")
        print(f"  \u274c {name}: {e}")
        traceback.print_exc()

# 1. CORE
print("\n=== 1. CORE CONFIG & EXCEPTIONS ===")

def t_config():
    from src.core.config import load_config
    cfg = load_config()
    return f"Config loaded, ADB host={cfg.adb_host}, port={cfg.adb_port}"

def t_exceptions():
    from src.core.exceptions import (
        PhoneFarmError, AdbError, DeviceNotFoundError,
        TaskQueueError, MatchNotFoundError, OcrError
    )
    return "All exception classes imported"

test("Config", t_config)
test("Exceptions", t_exceptions)

# 2. ADB CLIENT
print("\n=== 2. ADB CLIENT ===")

def t_list_devices():
    from src.adb.adb_client import AdbClient
    c = AdbClient()
    devs = c.list_devices()
    return f"{len(devs)} device(s): {[d.serial for d in devs]}"

def t_shell_cmd():
    from src.adb.adb_client import AdbClient
    c = AdbClient(serial=SERIAL)
    r = c.shell("echo hello", check=True)
    return f"shell echo -> '{r.output.strip()}'"

def t_getprop():
    from src.adb.adb_client import AdbClient
    c = AdbClient(serial=SERIAL)
    r = c.shell("getprop ro.product.model", check=True)
    return f"Model: {r.output.strip()}"

test("List devices", t_list_devices)
test("Shell command", t_shell_cmd)
test("Getprop model", t_getprop)

# 3. APP MANAGER
print("\n=== 3. APP MANAGER ===")

def t_app_current():
    from src.adb.adb_client import AdbClient
    from src.adb.app_manager import AppManager
    c = AdbClient(serial=SERIAL)
    am = AppManager(c)
    app = am.get_current_app()
    return f"Current app: {app}"

def t_battery_info():
    from src.adb.adb_client import AdbClient
    from src.adb.app_manager import AppManager
    c = AdbClient(serial=SERIAL)
    am = AppManager(c)
    info = am.get_battery_info()
    return f"Battery: level={info.get('level','?')}%, status={info.get('status','?')}"

def t_screen_on():
    from src.adb.adb_client import AdbClient
    from src.adb.app_manager import AppManager
    c = AdbClient(serial=SERIAL)
    am = AppManager(c)
    on = am.is_screen_on()
    return f"Screen on: {on}"

def t_device_props():
    from src.adb.adb_client import AdbClient
    from src.adb.app_manager import AppManager
    c = AdbClient(serial=SERIAL)
    am = AppManager(c)
    props = am.get_all_properties()
    return f"Brand={props.brand}, Model={props.model}, Android={props.android_version}"

test("Current app", t_app_current)
test("Battery info", t_battery_info)
test("Screen on check", t_screen_on)
test("Device properties", t_device_props)

# 4. SCREENSHOT
print("\n=== 4. SCREENSHOT ===")

def t_screenshot():
    from src.adb.adb_client import AdbClient
    from src.adb.screenshot import Screenshot
    c = AdbClient(serial=SERIAL)
    ss = Screenshot(c)
    data = ss.capture_bytes()
    is_png = data[:4] == b'\x89PNG'
    return f"Screenshot captured: {len(data)} bytes, PNG={is_png}"

test("Screenshot capture", t_screenshot)

# 5. DEVICE MANAGER
print("\n=== 5. DEVICE MANAGER ===")

def t_discovery():
    from src.device_manager.discovery import DeviceDiscovery
    disc = DeviceDiscovery()
    devs = disc.scan()
    return f"{len(devs)} device(s), online={disc.get_online_serials()}"

def t_health_check():
    from src.device_manager.health_check import HealthChecker
    hc = HealthChecker()
    report = hc.check(SERIAL)
    return report.summary

test("Device discovery", t_discovery)
test("Health check", t_health_check)

# 6. INPUT CONTROLLER
print("\n=== 6. INPUT CONTROLLER ===")

def t_input_import():
    from src.adb.input_controller import InputController
    from src.adb.adb_client import AdbClient
    c = AdbClient(serial=SERIAL)
    ic = InputController(c)
    return f"InputController created for {SERIAL}"

test("Input controller import", t_input_import)

# 7. FILE MANAGER
print("\n=== 7. FILE MANAGER ===")

def t_file_manager():
    from src.adb.file_manager import FileManager
    from src.adb.adb_client import AdbClient
    c = AdbClient(serial=SERIAL)
    fm = FileManager(c)
    return f"FileManager created for {SERIAL}"

test("File manager import", t_file_manager)

# 8. VISION MODULES
print("\n=== 8. VISION MODULES ===")

def t_template_matcher():
    from src.vision.template_matcher import TemplateMatcher
    return "TemplateMatcher imported"

def t_ocr_engine():
    from src.vision.ocr_engine import OcrEngine
    return "OcrEngine imported"

def t_image_preproc():
    from src.vision.image_preprocessor import ImagePreprocessor
    return "ImagePreprocessor imported"

def t_screen_analyzer():
    from src.vision.screen_analyzer import ScreenAnalyzer
    return "ScreenAnalyzer imported"

def t_color_detector():
    from src.vision.color_detector import ColorDetector
    return "ColorDetector imported"

test("Template matcher", t_template_matcher)
test("OCR engine", t_ocr_engine)
test("Image preprocessor", t_image_preproc)
test("Screen analyzer", t_screen_analyzer)
test("Color detector", t_color_detector)

# 9. AUTOMATION
print("\n=== 9. AUTOMATION ===")

def t_ui_actions():
    from src.automation.ui_actions import UIActions
    return "UIActions imported"

def t_app_navigator():
    from src.automation.app_navigator import AppNavigator
    return "AppNavigator imported"

def t_task_script():
    from src.automation.task_script import TaskScript, StepType, StepResult
    return "TaskScript, StepType, StepResult imported"

def t_human_behavior():
    from src.automation.human_behavior import HumanBehavior
    hb = HumanBehavior()
    delay = hb.wait(0.01, 0.02)
    return f"HumanBehavior wait={delay:.3f}s"

test("UI actions", t_ui_actions)
test("App navigator", t_app_navigator)
test("Task script", t_task_script)
test("Human behavior", t_human_behavior)

# 10. TASK QUEUE
print("\n=== 10. TASK QUEUE ===")

def t_task_models():
    from src.queue.task_models import Task, TaskPriority, TaskStatus
    t = Task(name="test-task", priority=TaskPriority.NORMAL)
    return f"Task created: id={t.task_id}, status={t.status.value}, name={t.name}"

def t_task_queue():
    from src.queue.task_queue import InMemoryTaskQueue
    from src.queue.task_models import Task, TaskPriority
    q = InMemoryTaskQueue()
    t1 = Task(name="high-prio", priority=TaskPriority.HIGH)
    t2 = Task(name="low-prio", priority=TaskPriority.LOW)
    q.enqueue(t1)
    q.enqueue(t2)
    popped = q.dequeue()
    return f"Popped={popped.name} (HIGH first)"

def t_scheduler():
    from src.queue.scheduler import TaskScheduler
    return "TaskScheduler imported"

test("Task models", t_task_models)
test("Task queue", t_task_queue)
test("Scheduler", t_scheduler)

# 11. WORKER
print("\n=== 11. WORKER ===")

def t_device_worker():
    from src.worker.device_worker import DeviceWorker
    return "DeviceWorker imported"

def t_worker_pool():
    from src.worker.worker_pool import WorkerPool
    return "WorkerPool imported"

def t_task_reporter():
    from src.worker.task_reporter import TaskReporter
    return "TaskReporter imported"

test("Device worker", t_device_worker)
test("Worker pool", t_worker_pool)
test("Task reporter", t_task_reporter)

# 12. NETWORK / AUTH
print("\n=== 12. NETWORK / AUTH ===")

def t_auth():
    from src.network.auth import JWTManager, APIKeyManager
    return "JWTManager & APIKeyManager imported"

def t_middleware():
    from src.network.middleware import AuthMiddleware
    return "AuthMiddleware imported"

def t_master_client():
    from src.network.master_client import MasterClient
    return "MasterClient imported"

test("Auth (JWT/APIKey)", t_auth)
test("Middleware", t_middleware)
test("Master client", t_master_client)

# 13. MONITORING
print("\n=== 13. MONITORING ===")

def t_log_setup():
    from src.monitoring.log_setup import setup_logging
    return "setup_logging imported"

def t_metrics():
    from src.monitoring.metrics import MetricsCollector
    return "MetricsCollector imported"

def t_alerts():
    from src.monitoring.alerts import AlertManager
    return "AlertManager imported"

test("Log setup", t_log_setup)
test("Metrics", t_metrics)
test("Alerts", t_alerts)

# 14. API (FastAPI)
print("\n=== 14. API (FastAPI) ===")

def t_api_app():
    from src.api.app import create_app
    app = create_app()
    return f"FastAPI app created: {app.title}"

test("FastAPI app create", t_api_app)

# SUMMARY
print("\n" + "=" * 50)
print(f"  TOTAL: {passed + failed} | PASSED: {passed} | FAILED: {failed}")
print("=" * 50)
if failed:
    print("\n  FAILED TESTS:")
    for r in results:
        if "\u274c" in r:
            print(r)
else:
    print("\n  ALL TESTS PASSED! Phone farm is ready!")
