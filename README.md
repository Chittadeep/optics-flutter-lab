# Optics Flutter lab

A small Flutter app and the scripts that test how [Optics](https://github.com/mozarkai/optics-framework) finds its widgets on Android. Each widget exposes one Flutter signal. The scripts record what Appium sees, then which Optics locators find each widget.

These results come from it:

- [Comment on #886](https://github.com/mozarkai/optics-framework/issues/886#issuecomment-7319061563): what the accessibility tree carries in debug and release builds, and how today's locators handle it.
- [Comment on #979](https://github.com/mozarkai/optics-framework/pull/979#issuecomment-7320586628): `flutter:` locators through the Flutter Integration driver.

[FINDINGS.md](FINDINGS.md) has every result. The raw output is in [results/](results/).

## The app

`app/lib/main.dart` has one widget for each case. A status line at the top shows the last widget you pressed (`Pressed: Continue`), so a script can check that a press reached the right widget.

| Widget | Case | Key |
|---|---|---|
| W1 | A button with only a `ValueKey` | `key_only_button` |
| W2 | A button inside `Semantics(identifier: 'sem_id_button')` | — |
| W3 | A button whose two child texts merge into one label | `merged_button` |
| W4 | A `TextField` with `labelText` and `hintText` | `email_field` |
| W5 | A `GestureDetector` with no button semantics | `gesture_area` |
| W6 | An `IconButton` with only a tooltip | — |
| W7 | A `SwitchListTile` | `notify_switch` |
| W8 | A 100-item `ListView.builder` | `item_<n>` |

`app/integration_test/appium_test.dart` starts the same app with `appium_flutter_server`, for the Flutter Integration driver.

## What you need

- Flutter 3.47.7 and the Android SDK, with an emulator. The tests used Android 16 (API 36) on `emulator-5554`.
- Python 3.12 or newer.
- For the accessibility-tree tests: Appium 4.0.2 and the UiAutomator2 driver on port 4723.
- For the `flutter:` tests (PR #979): Appium 3.9.1 and the `flutter-integration` driver 2.0.3 on port 4724. The driver does not install on Appium 4.

`app/android/app/build.gradle.kts` sets `compileSdk = 37`, because `appium_flutter_server` 0.0.33 pulls in `permission_handler_android` 14.1.1, which needs it.

## Set up

Run these steps from the repository root.

```sh
# Optics main, and PR #979 in a worktree, each with its own environment
git clone https://github.com/mozarkai/optics-framework
git -C optics-framework fetch origin pull/979/head:pr-979
git -C optics-framework worktree add ../optics-pr979 pr-979
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -e './optics-framework[appium]'
uv venv --python 3.12 .venv-979 && uv pip install --python .venv-979/bin/python -e './optics-pr979[appium]'

# Appium 3.9.1 with the Flutter Integration driver, kept apart from a global Appium 4
mkdir appium3 && cd appium3 && npm init -y && npm install appium@3.9.1
APPIUM_HOME=$PWD/home npx appium driver install --source npm appium-flutter-integration-driver@2.0.3
cd ..
```

Start both servers. They need `JAVA_HOME`.

```sh
export JAVA_HOME=$(/usr/libexec/java_home)
appium --address 127.0.0.1 --port 4723                                                  # Appium 4, UiAutomator2
(cd appium3 && APPIUM_HOME=$PWD/home npx appium --address 127.0.0.1 --port 4724)        # Appium 3, FlutterIntegration
```

## Build

```sh
cd app
flutter build apk --debug && flutter build apk --release   # used by dump_tree.py and probe_locators.py
mkdir -p ../builds
cp build/app/outputs/flutter-apk/app-release.apk ../builds/plain-release.apk
flutter build apk --debug -t integration_test/appium_test.dart
cp build/app/outputs/flutter-apk/app-debug.apk ../builds/server-debug.apk
flutter build apk --release -t integration_test/appium_test.dart
cp build/app/outputs/flutter-apk/app-release.apk ../builds/server-release.apk
cd ..
```

The last pair of commands overwrites the debug and release APKs that `dump_tree.py` reads. Build the plain APKs again before you run `dump_tree.py` or `probe_locators.py`.

## Run

| Script | Interpreter | Server | What it does |
|---|---|---|---|
| `scripts/dump_tree.py debug\|release` | `.venv` | :4723 | Installs the plain build and saves its page source, contexts and whether the Dart VM service runs |
| `scripts/probe_locators.py [--strict]` | `.venv` | :4723 | Tries Optics' current locators on each widget; saves which source and strategy found each one, and checks some presses |
| `scripts/probe_979.py flutter-debug\|flutter-release\|native` | `.venv-979` | :4724 or :4723 | Runs PR #979's `flutter:` locators, presses, Enter Text, Get Text and Assert Presence, with timings |
| `scripts/check_get_text.py` | `.venv-979` | :4724 | Asks the Flutter Integration driver directly for a widget's text |
| `scripts/check_assert_timing.py` | `.venv-979` | :4723 | Times Assert Presence when a `flutter:` value comes before a text value in a native session |

Each script writes to `results/`.

## License

Apache-2.0, like Optics.
