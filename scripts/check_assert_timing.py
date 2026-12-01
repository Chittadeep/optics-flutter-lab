"""Native UiAutomator2 session on PR #979: how long Assert Presence takes when a flutter: locator comes first."""
import time
from pathlib import Path
from optics_framework.optics import Optics

out = Path(__file__).resolve().parent.parent / "results" / "pr979" / "timing_output"
out.mkdir(parents=True, exist_ok=True)
optics = Optics()
optics.setup(config={
    "driver_sources": [{"appium": {"enabled": True, "url": "http://127.0.0.1:4723", "capabilities": {
        "platformName": "Android", "automationName": "UiAutomator2", "deviceName": "emulator-5554",
        "appPackage": "dev.opticslab.flutter_lab", "appActivity": ".MainActivity"}}}],
    "elements_sources": [{"appium_find_element": {"enabled": True}}, {"appium_page_source": {"enabled": True}},
                         {"appium_screenshot": {"enabled": True}}],
    "execution_output_path": str(out),
})
try:
    optics.launch_app()
    time.sleep(3)
    for elements, timeout in [(["flutter:key=key_only_button", "Continue"], "10"), (["Continue"], "10"),
                              (["Continue", "flutter:key=key_only_button"], "10")]:
        start = time.monotonic()
        result = optics.assert_presence(elements, timeout=timeout)
        print(elements, "timeout", timeout, "->", result, round(time.monotonic() - start, 2), "s")
finally:
    optics.quit()
