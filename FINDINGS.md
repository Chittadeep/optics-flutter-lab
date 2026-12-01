# Flutter lab: what Optics sees today (Android)

Setup: Flutter 3.47.7, Android 16 emulator (Pixel_8_API_36), Appium 4.0.2 + UiAutomator2 10.4.1,
Optics `main` at d6276acf. App: `app/lib/main.dart` (widgets W1–W8). No OCR engine, so only tree lookups count.
Scripts: `scripts/dump_tree.py <debug|release>`, `scripts/probe_locators.py [--strict]`. Raw output in `results/`.

## Release vs debug
- The UiAutomator2 page source of the debug and release builds is identical apart from `window-id`.
- Only the debug build starts the Dart VM service (logcat: "The Dart VM service is listening on ...").
- Appium contexts in both: `NATIVE_APP` only.
- So on Android, a debug build adds nothing to the accessibility tree; Keys and the widget tree are reachable only through the VM service.

## How Flutter signals show up in the tree
| Signal | In the tree? | Where |
|---|---|---|
| `ValueKey` | No | — |
| `Semantics(identifier:)` | Yes | bare `resource-id` (no `package:id/`), on a separate wrapper `View` with the same bounds, not on the button |
| Visible text | Yes | `content-desc`; `text` is empty on every node |
| Merged child texts | Yes | one `content-desc`: `"Sign in\nTap to continue"` |
| Tooltip | Yes | `tooltip-text` (plus `content-desc`) |
| TextField `labelText` | Yes | `hint`; `content-desc` empty |
| TextField `hintText` | No | — |
| GestureDetector without button semantics | Yes | clickable `android.view.View` |
| Lazy list | Only built items | Item 0–8 of 100 |

## Optics locators (default / strict_element_match)
| Locator | Default | Strict |
|---|---|---|
| `Continue`, `Pay now`, `Tap area`, `Settings`, `Notifications`, `Item 3` | found (AppiumFindElement, accessibility id) | same |
| `key_only_button`, `id:key_only_button` | miss | miss |
| `sem_id_button` | found (AppiumPageSource text search on resource-id) | same |
| `id:sem_id_button` | found (AppiumFindElement XPath) — the wrapper node; press lands on Pay now | same |
| `Sign in`, `Tap to continue`, `Sign in Tap to continue` | found (AppiumPageSource fuzzy) | **miss**; press `Sign in` fails |
| `Email address` (field label in `hint`) | miss | miss |
| `email_field`, `you@example.com` | miss | miss |
| `android.widget.EditText`, `android.widget.Switch` | found | same |
| `Item 40` (not built) | **wrong element: Item 0** (AppiumPageSource fuzzy) | miss |

Presses (default): Continue, id:sem_id_button, Sign in, Tap area, Settings, Item 3 all hit the right widget.

## Screen rows (`get_interactive_elements(compact=True)`)
19 rows; tap/toggle/input/scroll actions classified correctly. Locators are content-desc XPaths.
The text field row has an empty label (its loc uses `@hint`). The `sem_id_button` identifier is not used in any row's loc.

## Side note
`Optics.setup` with `execution_output_path` pointing at a missing folder crashed in
`utils.save_interactable_elements` (FileNotFoundError) on `get_interactive_elements`.

## PR #979 on Android (2026-12-01)

Setup: #979 at 712d1aecb30fbd7c645550326018b4912c507c44 (worktree `optics-pr979`, venv `.venv-979`).
Appium 3.9.1 + flutter-integration driver 2.0.3 on :4724 (in `appium3/`; the driver refuses Appium 4).
App built with `appium_flutter_server` 0.0.33 (`integration_test/appium_test.dart`); needed compileSdk 37
because permission_handler_android 14.1.1 requires it. Scripts: `scripts/probe_979.py`, `check_get_text.py`,
`check_assert_timing.py`. Raw output in `results/pr979/`.

### Debug server build, automationName FlutterIntegration
- Lookups ~0.2 s via `AppiumFindElement`/`FlutterStrategy`: `key=` (incl. the key-only button, merged button,
  text field, gesture area, switch, list item), `text=`, `text-containing=`, `semantics=Pay now`, `type=` with index.
- Presses all hit the right widget: keys, `text=Tap to continue` (child of the merged button), `type=ElevatedButton` index 1 and 2,
  plain `Continue` in the same session, and a fallback list `[flutter:key=no_such_key, Pay now]`.
- Enter Text into `flutter:key=email_field` works.
- Assert Presence: present key passes in 0.75 s; missing key fails after its timeout (E0201).
- Malformed `flutter:bogus=x` → E0205 at once.
- **Get Text fails** on `flutter:key=status_text`: "The element has no text" (X0201). The driver returns the text via
  `element.text` ('Pressed: none'), but `get_attribute("text")`/`("value")` return None, and
  `Appium.get_text_element` (`engines/drivers/appium.py:1872`) reads only those attributes.
- `flutter:semantics=Settings` (an IconButton tooltip) misses; #979 has no tooltip finder. Plain `Settings` finds it.
- A missing widget costs ~5 s per lookup: the driver's `appium:flutterElementWaitTimeout` (default 5000 ms).
  So `[flutter:key=no_such_key, Pay now]` took 6.2 s.
- `flutter:key=item_40` (not built) misses; plain `Item 40` still matches Item 0 through `AppiumPageSource` fuzzy text.

### Release server build
- Appium session fails after 217 s: "Flutter server is not started".
- On the device the server test starts, then fails: `MissingPluginException ... dev.fluttercommunity.plus/package_info`
  in `appium_flutter_server` `initializeTest` (runner.dart:30). Same with R8 minify and resource shrinking off.
  So in this setup the Flutter Integration path needs a debug build on Android.

### Native session (UiAutomator2, Appium 4, plain release build)
- `flutter:` lookups miss at once with the hint "flutter: locators need an Appium session with automationName FlutterIntegration".
- Press Element `[flutter:key=key_only_button, Continue]` and `[flutter:semantics=Settings, Settings]` fall back in ~1.1 s.
- **Assert Presence `[flutter:key=key_only_button, Continue]` waits the full timeout first**: 10.4 s with timeout 10,
  vs 0.23 s for `[Continue]` or `[Continue, flutter:...]`. Assert Presence of a flutter: locator alone reports a
  generic "not on the screen" without the hint (the one-commit fix proposed against #979's branch addresses the hint).
- Get Text `flutter:key=status_text` → E0201 with the hint (expected).

## Not covered yet
iOS (XCUITest and FlutterIntegration), appium-flutter-driver (#964), OCR fallback, Clear Element Text.
