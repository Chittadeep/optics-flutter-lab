"""Run PR #979 (flutter: locators) against the lab app.

Usage: python probe_979.py <flutter-debug|flutter-release|native>
  flutter-debug   builds/server-debug.apk,   Appium 3.9.1 :4724, automationName FlutterIntegration
  flutter-release builds/server-release.apk, Appium 3.9.1 :4724, automationName FlutterIntegration
  native          builds/plain-release.apk,  Appium 4.0.2 :4723, automationName UiAutomator2
Writes results/pr979/<mode>.json. Run it with the .venv-979 interpreter.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

from optics_framework.optics import Optics

LAB = Path(__file__).resolve().parent.parent
PACKAGE = "dev.opticslab.flutter_lab"
MODE = sys.argv[1]
APK, URL, AUTOMATION = {
    "flutter-debug": ("server-debug.apk", "http://127.0.0.1:4724", "FlutterIntegration"),
    "flutter-release": ("server-release.apk", "http://127.0.0.1:4724", "FlutterIntegration"),
    "native": ("plain-release.apk", "http://127.0.0.1:4723", "UiAutomator2"),
}[MODE]
OUT = LAB / "results" / "pr979"


def config() -> dict:
    return {
        "driver_sources": [{"appium": {"enabled": True, "url": URL, "capabilities": {
            "platformName": "Android",
            "automationName": AUTOMATION,
            "deviceName": "emulator-5554",
            "appPackage": PACKAGE,
            "appActivity": ".MainActivity",
        }}}],
        "elements_sources": [
            {"appium_find_element": {"enabled": True}},
            {"appium_page_source": {"enabled": True}},
            {"appium_screenshot": {"enabled": True}},
        ],
        "execution_output_path": str(OUT / f"{MODE}_output"),
    }


def first_line(e: Exception) -> str:
    return f"{type(e).__name__}: {str(e).splitlines()[0][:240]}" if str(e) else type(e).__name__


def timed(fn):
    start = time.monotonic()
    try:
        value, error = fn(), None
    except Exception as e:  # the failure is the result
        value, error = None, first_line(e)
    return value, error, round(time.monotonic() - start, 2)


class Probe:
    def __init__(self, optics: Optics):
        self.optics = optics
        self.manager = optics.action_keyword.strategy_manager
        self.rows: list[dict] = []

    def page_source(self) -> str:
        return self.manager.capture_pagesource()[0]

    def status(self) -> str:
        xml = self.page_source()
        start = xml.find('content-desc="Pressed: ')
        return xml[start + len('content-desc="'):xml.find('"', start + len('content-desc="'))] if start >= 0 else "?"

    def record(self, kind: str, target, **fields) -> None:
        row = {"kind": kind, "target": target, **fields}
        self.rows.append(row)
        print(json.dumps(row, default=str))

    def lookup(self, locator: str, index: int = 0) -> None:
        def go():
            result = next(self.manager.locate(locator, index=index))
            return {"strategy": type(result.strategy).__name__,
                    "source": type(result.strategy.element_source).__name__,
                    "value_type": type(result.value).__name__}
        value, error, secs = timed(go)
        self.record("lookup", locator, index=index, found=error is None, secs=secs, **(value or {}), error=error)

    def press(self, element, expected: str, index: int = 0) -> None:
        _, error, secs = timed(lambda: self.optics.press_element(element, index=str(index)))
        shown = self.status()
        self.record("press", element, index=index, expected=expected, shown=shown,
                    ok=error is None and shown == expected, secs=secs, error=error)

    def presence(self, elements, timeout: str = "5") -> None:
        value, error, secs = timed(lambda: self.optics.assert_presence(elements, timeout=timeout))
        self.record("assert_presence", elements, timeout=timeout, result=value, secs=secs, error=error)

    def enter_text(self, element, text: str) -> None:
        _, error, secs = timed(lambda: self.optics.enter_text(element, text))
        self.record("enter_text", element, text=text, in_tree=f'text="{text}"' in self.page_source(),
                    secs=secs, error=error)

    def get_text(self, element) -> None:
        value, error, secs = timed(lambda: self.optics.get_text(element))
        self.record("get_text", element, value=value, secs=secs, error=error)


def flutter_suite(p: Probe) -> None:
    # Lookups: each Flutter finder on the lab widgets, then the edge cases.
    for locator, index in [
        ("flutter:key=key_only_button", 0),   # W1: the signal the accessibility tree never has
        ("flutter:key=merged_button", 0),     # W3
        ("flutter:key=email_field", 0),       # W4
        ("flutter:key=gesture_area", 0),      # W5
        ("flutter:key=notify_switch", 0),     # W7
        ("flutter:text=Continue", 0),
        ("flutter:text=Sign in", 0),          # one child text of the merged button
        ("flutter:text-containing=Tap to", 0),
        ("flutter:semantics=Pay now", 0),
        ("flutter:semantics=Settings", 0),    # W6 tooltip
        ("flutter:type=ElevatedButton", 2),
        ("flutter:type=SwitchListTile", 0),
        ("flutter:key=item_40", 0),           # W8: not built yet
        ("flutter:key=no_such_key", 0),
        ("flutter:bogus=x", 0),               # malformed
        ("Item 40", 0),                       # plain text in the same session (fuzzy matched Item 0 on main)
        ("id:sem_id_button", 0),              # native lookup in the same session
    ]:
        p.lookup(locator, index)

    # Presses, each checked against the status line.
    p.press("flutter:key=key_only_button", "Pressed: Continue")
    p.press("flutter:key=merged_button", "Pressed: Sign in")
    p.press("flutter:text=Tap to continue", "Pressed: Sign in")
    p.press("flutter:semantics=Settings", "Pressed: Settings")
    p.press("flutter:key=gesture_area", "Pressed: Tap area")
    p.press("flutter:key=item_3", "Pressed: Item 3")
    p.press("flutter:type=ElevatedButton", "Pressed: Pay now", index=1)
    p.press("flutter:type=ElevatedButton", "Pressed: Sign in", index=2)
    p.press("Continue", "Pressed: Continue")  # plain text, native path, same session

    # One element with a missing Flutter key first and plain text after it.
    p.press(["flutter:key=no_such_key", "Pay now"], "Pressed: Pay now")
    p.press(["flutter:key=key_only_button", "Pay now"], "Pressed: Continue")

    p.presence("flutter:key=key_only_button")
    p.presence("flutter:key=no_such_key")
    p.enter_text("flutter:key=email_field", "ada@example.com")
    p.get_text("flutter:key=status_text")


def native_suite(p: Probe) -> None:
    p.lookup("flutter:key=key_only_button")
    p.lookup("flutter:bogus=x")
    p.press(["flutter:key=key_only_button", "Continue"], "Pressed: Continue")
    p.press(["flutter:semantics=Settings", "Settings"], "Pressed: Settings")
    p.presence("flutter:key=key_only_button")
    p.presence(["flutter:key=key_only_button", "Continue"])
    p.get_text("flutter:key=status_text")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{MODE}_output").mkdir(exist_ok=True)
    subprocess.run(["adb", "uninstall", PACKAGE], capture_output=True, check=False)
    subprocess.run(["adb", "install", "-r", str(LAB / "builds" / APK)], capture_output=True, check=True)
    optics = Optics()
    started, error, secs = timed(lambda: (optics.setup(config=config()), optics.launch_app()))
    report = {"mode": MODE, "apk": APK, "appium": URL, "automationName": AUTOMATION,
              "session": {"ok": error is None, "secs": secs, "error": error}, "rows": []}
    try:
        if error is None:
            time.sleep(3)  # first frame
            probe = Probe(optics)
            (flutter_suite if MODE.startswith("flutter") else native_suite)(probe)
            report["rows"] = probe.rows
    finally:
        (OUT / f"{MODE}.json").write_text(json.dumps(report, indent=2, default=str))
        try:
            optics.quit()
        except Exception:
            pass


if __name__ == "__main__":
    main()
