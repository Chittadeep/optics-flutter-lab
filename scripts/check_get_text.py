"""Ask the Flutter Integration driver directly for a Text widget's text, outside Optics."""
from appium import webdriver
from appium.options.android import UiAutomator2Options
from appium.webdriver.common.appiumby import AppiumBy

options = UiAutomator2Options()
options.load_capabilities({
    "platformName": "Android", "appium:automationName": "FlutterIntegration", "appium:deviceName": "emulator-5554",
    "appium:appPackage": "dev.opticslab.flutter_lab", "appium:appActivity": ".MainActivity", "appium:noReset": True,
})
driver = webdriver.Remote("http://127.0.0.1:4724", options=options)
try:
    for by, value in [(AppiumBy.FLUTTER_INTEGRATION_KEY, "status_text"), (AppiumBy.FLUTTER_INTEGRATION_TEXT, "Continue")]:
        el = driver.find_element(by, value)
        for name, read in [(".text", lambda: el.text), ("attr text", lambda: el.get_attribute("text")),
                           ("attr content-desc", lambda: el.get_attribute("content-desc")),
                           ("attr label", lambda: el.get_attribute("label"))]:
            try:
                print(value, name, repr(read()))
            except Exception as e:
                print(value, name, "ERROR", type(e).__name__, str(e).splitlines()[0][:150])
finally:
    driver.quit()
