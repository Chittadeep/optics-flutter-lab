"""Install one build of the lab app, open it with UiAutomator2 and save what Appium sees.

Usage: python dump_tree.py <debug|release>
Writes results/<build>/page_source.xml, screenshot.png, contexts.txt and vm_service.txt.
"""
import subprocess
import sys
import time
from pathlib import Path

from appium import webdriver
from appium.options.android import UiAutomator2Options

LAB = Path(__file__).resolve().parent.parent
PACKAGE = "dev.opticslab.flutter_lab"


def adb(*args: str) -> str:
    return subprocess.run(["adb", *args], capture_output=True, text=True, check=False).stdout


def main(build: str) -> None:
    apk = LAB / "app/build/app/outputs/flutter-apk" / f"app-{build}.apk"
    out = LAB / "results" / build
    out.mkdir(parents=True, exist_ok=True)

    adb("uninstall", PACKAGE)
    adb("install", "-r", str(apk))
    adb("logcat", "-c")

    options = UiAutomator2Options()
    options.load_capabilities({
        "platformName": "Android",
        "appium:automationName": "UiAutomator2",
        "appium:deviceName": "emulator-5554",
        "appium:appPackage": PACKAGE,
        "appium:appActivity": ".MainActivity",
        "appium:noReset": True,
    })
    driver = webdriver.Remote("http://127.0.0.1:4723", options=options)
    try:
        time.sleep(4)  # let the first frame and the semantics tree settle
        (out / "page_source.xml").write_text(driver.page_source)
        driver.get_screenshot_as_file(str(out / "screenshot.png"))
        (out / "contexts.txt").write_text("\n".join(driver.contexts) + "\n")
    finally:
        driver.quit()

    log = adb("logcat", "-d")
    vm_lines = [line for line in log.splitlines() if "Dart VM service" in line or "Observatory" in line]
    (out / "vm_service.txt").write_text("\n".join(vm_lines) + "\n" if vm_lines else "no Dart VM service line in logcat\n")
    print(f"{build}: saved to {out}")


if __name__ == "__main__":
    main(sys.argv[1])
