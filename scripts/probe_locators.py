"""Run Optics' current locators against the lab app and record which source and strategy finds each one.

Usage: python probe_locators.py [--strict]
Writes results/locators[-strict].json and results/screen_rows.json. No OCR engine is configured,
so only the UI-tree lookups can find an element: that is what this probe measures.
"""
import json
import sys
from pathlib import Path

from optics_framework.optics import Optics

LAB = Path(__file__).resolve().parent.parent
STRICT = "--strict" in sys.argv

CONFIG = {
    "driver_sources": [{"appium": {"enabled": True, "url": "http://127.0.0.1:4723", "capabilities": {
        "platformName": "Android",
        "automationName": "UiAutomator2",
        "deviceName": "emulator-5554",
        "appPackage": "dev.opticslab.flutter_lab",
        "appActivity": ".MainActivity",
    }}}],
    "elements_sources": [
        {"appium_find_element": {"enabled": True}},
        {"appium_page_source": {"enabled": True}},
        {"appium_screenshot": {"enabled": True}},
    ],
    "strict_element_match": STRICT,
    "execution_output_path": str(LAB / "results" / "optics_output"),
}

# (widget, locator) pairs; the widget names match the comments in app/lib/main.dart.
LOCATORS = [
    ("W1 key only", "Continue"),
    ("W1 key only", "key_only_button"),
    ("W1 key only", "id:key_only_button"),
    ("W1 key only", "//*[@content-desc='Continue']"),
    ("W2 semantics id", "Pay now"),
    ("W2 semantics id", "sem_id_button"),
    ("W2 semantics id", "id:sem_id_button"),
    ("W3 merged label", "Sign in"),
    ("W3 merged label", "Tap to continue"),
    ("W3 merged label", "Sign in Tap to continue"),
    ("W4 text field", "Email address"),
    ("W4 text field", "you@example.com"),
    ("W4 text field", "email_field"),
    ("W4 text field", "android.widget.EditText"),
    ("W5 gesture area", "Tap area"),
    ("W6 tooltip", "Settings"),
    ("W7 switch", "Notifications"),
    ("W7 switch", "android.widget.Switch"),
    ("W8 lazy list", "Item 3"),
    ("W8 lazy list", "Item 40"),
]

# (locator, status the app shows after a press on the right widget)
PRESSES = [
    ("Continue", "Pressed: Continue"),
    ("id:sem_id_button", "Pressed: Pay now"),
    ("Sign in", "Pressed: Sign in"),
    ("Tap area", "Pressed: Tap area"),
    ("Settings", "Pressed: Settings"),
    ("Item 3", "Pressed: Item 3"),
]


def describe(result) -> dict:
    strategy = result.strategy
    value = result.value
    found = {"strategy": type(strategy).__name__, "source": type(strategy.element_source).__name__}
    if hasattr(value, "get_attribute"):
        found["node"] = {a: value.get_attribute(a) for a in ("class", "resource-id", "content-desc")}
    else:
        found["point"] = list(value)
    return found


def lookup(manager, locator: str) -> dict:
    try:
        return {"found": True, **describe(next(manager.locate(locator)))}
    except Exception as e:  # the miss itself is the result
        return {"found": False, "error": f"{type(e).__name__}: {str(e).splitlines()[0][:200]}"}


def status(manager) -> str:
    xml, _ = manager.capture_pagesource()
    marker = 'content-desc="Pressed: '
    start = xml.find(marker)
    return xml[start + len('content-desc="'):xml.find('"', start + len(marker))] if start >= 0 else "?"


def main() -> None:
    optics = Optics()
    optics.setup(config=CONFIG)
    try:
        optics.launch_app()
        manager = optics.action_keyword.strategy_manager
        results = [{"widget": w, "locator": loc, **lookup(manager, loc)} for w, loc in LOCATORS]
        presses = []
        for locator, expected in PRESSES:
            try:
                optics.press_element(locator)
                shown = status(manager)
                presses.append({"locator": locator, "expected": expected, "shown": shown, "ok": shown == expected})
            except Exception as e:
                presses.append({"locator": locator, "expected": expected, "error": str(e).splitlines()[0][:200]})
        suffix = "-strict" if STRICT else ""
        (LAB / "results" / f"locators{suffix}.json").write_text(json.dumps({"lookups": results, "presses": presses}, indent=2))
        if not STRICT:
            rows = optics.get_interactive_elements(compact=True)
            (LAB / "results" / "screen_rows.json").write_text(json.dumps(rows, indent=2, default=str))
    finally:
        optics.quit()


if __name__ == "__main__":
    main()
