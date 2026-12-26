# Verify an iOS flow on a named simulator

Define what must be visible and usable. For example, “Opening order 42
from a link shows its details and a reachable Edit button, even when
order 17 was previously selected.” Decide what should happen if the user
is signed out, the item is missing or the link is malformed.

## Establish the build

Use a dedicated test simulator and synthetic data. Keep the same device
ID through build, install, launch, link dispatch and capture. Avoid
`booted` when multiple devices are running. Do not erase or uninstall
from a shared device to manufacture a clean state.

```bash
xcodebuild -version
xcrun simctl list devices available
xcrun simctl help ui
```

Set UDID, WORKSPACE and SCHEME to the chosen values. Use the project's
actual build configuration and container. For a project-only build use
-project with the xcodeproj instead of -workspace.

```bash
set -eu
: "${UDID:?}" "${WORKSPACE:?}" "${SCHEME:?}"
evidence=$(mktemp -d)
xcrun simctl bootstatus "$UDID" -b
xcodebuild -workspace "$WORKSPACE" -scheme "$SCHEME" \
  -configuration Debug -destination "platform=iOS Simulator,id=$UDID" \
  -derivedDataPath "$evidence/build" build
```

Select the application product from that build. Check the application
target rather than a test host, extension or previous DerivedData output.
Set APP to its absolute .app path in the same shell.

```bash
: "${APP:?}"
bundle=$(plutil -extract CFBundleIdentifier raw -o - "$APP/Info.plist")
xcrun simctl install "$UDID" "$APP"
installed=$(xcrun simctl get_app_container "$UDID" "$bundle" app)
executable=$(plutil -extract CFBundleExecutable raw -o - "$APP/Info.plist")
cmp "$APP/$executable" "$installed/$executable"
xcrun simctl ui "$UDID" content_size
xcrun simctl ui "$UDID" appearance
```

Record the revision, runtime, device type, bundle identifier, language,
region, permissions and seed version. For first-run claims use a fresh
test device or a controlled fixture reset that covers keychain, database,
app groups and any sync account. A process restart preserves stored data.

## Exercise the state transitions

Seed distinct test records 17 and 42 using the app's documented test
fixture. Keep external services on isolated test endpoints. Use a URL
registered by this build. The following example assumes a custom scheme.

| Starting condition | Action | Evidence to collect |
|---|---|---|
| Fresh test state | Launch normally | Correct onboarding or empty screen with a usable first action |
| Order 17 persisted, process stopped | Open the link for 42 directly | The requested record survives restoration and async data loading |
| Order 17 visible in a running app | Open the same link | One transition to 42, no duplicate stack entry after a repeat |
| Order 42 visible | Relaunch without a link | The app follows its documented restoration policy |
| Invalid or inaccessible record | Open the invalid link | Safe fallback, with no stale private details presented as the target |

For the cold-link case start with the seeded app running, then terminate
it. Stop if termination fails and establish the actual process state.
Do not launch normally between termination and URL dispatch.

```bash
xcrun simctl terminate "$UDID" "$bundle"
xcrun simctl openurl "$UDID" 'example-orders://order/42'
```

A successful dispatch confirms only that the request was accepted.
Observe the destination after restoration finishes. Use a stable
accessibility identifier that encodes the actual fixture record.
In an existing XCUITest, after driving the route in that test, check both
the destination and the control. Adapt identifiers to the app. Expose
the ready marker only after restoration and route resolution finish
for this request. Reset it when a new request starts.

```swift
let ready = app.otherElements["route-settled"]
guard ready.waitForExistence(timeout: 5) else {
    XCTFail("Route never settled")
    return
}
let detail = app.staticTexts["order-42-title"]
XCTAssertTrue(detail.waitForExistence(timeout: 5))
XCTAssertEqual(detail.label, "Order 42")
let edit = app.buttons["edit-order"]
XCTAssertTrue(edit.waitForExistence(timeout: 5))
XCTAssertTrue(edit.isHittable)
edit.tap()
XCTAssertTrue(app.textFields["order-42-name"].waitForExistence(timeout: 5))
```

Run a negative control with record 17. A test checking only a generic
“Details” title can pass on the wrong object. Keep system URL prompts
and authentication screens visible in any failure report.

## Capture layout evidence

After confirming the destination, capture the standard layout. Read the
original category before changing it. Use a subshell to restore it on exit.
The interactive pause is for a manual review. In CI replace it with a
specific UI assertion and capture the attachment inside the test.

```bash
(
  set -eu
  original=$(xcrun simctl ui "$UDID" content_size)
  case "$original" in ""|unknown|unsupported) exit 1 ;; esac
  trap 'xcrun simctl ui "$UDID" content_size "$original"' EXIT
  xcrun simctl ui "$UDID" content_size large
  test "$(xcrun simctl ui "$UDID" content_size)" = large
  read -r -p "Confirm the standard layout, then press Return. " answer
  xcrun simctl io "$UDID" screenshot "$evidence/standard.png"
  xcrun simctl ui "$UDID" content_size accessibility-extra-large
  test "$(xcrun simctl ui "$UDID" content_size)" = accessibility-extra-large
  read -r -p "Confirm the new size and destination, then press Return. " answer
  xcrun simctl io "$UDID" screenshot "$evidence/large.png"
)
```

Verify the original setting after the run. Inspect both images at the
smallest supported width. Check wrapping, safe areas, keyboard obstruction
and whether the action is reachable by scrolling. Report passed, failed
and blocked cases separately. Keep captures local and redact sensitive
data before sharing. A simulator result does not establish physical
device performance, universal-link association or push delivery.

References: Xcode's installed `xcrun simctl help` and
[Apple's element wait API](https://developer.apple.com/documentation/xcuiautomation/xcuielement/waitforexistence(timeout:)).
