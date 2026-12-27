# Archive troubleshooting

## Helper `.app` targets must set `SKIP_INSTALL`

An app that bundles a second executable as an `.app` (an MCP server, an XPC-ish
helper, a login item) will produce two bundles in `Products/Applications` unless
the helper opts out. Xcode then can't tell which one is the product, and the
export dies with two errors that name nothing useful:

```
IDEDistributionMethodManager ... Error = "Unknown Distribution Error"
error: exportArchive exportOptionsPlist error for key "method"
       expected one {} but found app-store-connect
```

That `expected one {}` is the tell: the set of valid distribution methods is
**empty**, because no primary app was identified. It is not a problem with your
`method` value.

Diagnose it straight from the archive — a healthy one has `ApplicationProperties`,
a broken one doesn't:

```
plutil -p build/MyApp.xcarchive/Info.plist | head -20
ls        build/MyApp.xcarchive/Products/Applications/
```

Fix it on the helper target, in every configuration:

```
SKIP_INSTALL = YES;
```

The helper still ships — it's copied *inside* the main app by a build phase.
`SKIP_INSTALL` only stops the redundant standalone copy from being installed
into the archive root.

## Multiplatform targets need one archive per destination

A target whose `SUPPORTED_PLATFORMS` covers both `macosx` and `iphoneos` does not
produce a universal upload. Archive and upload once per destination:

```
-destination 'generic/platform=macOS'
-destination 'generic/platform=iOS'
```

Both go to the same App Store Connect app record, land on separate per-platform
trains, and share a build number. Same for a project with distinct macOS and iOS
schemes — two archives, two uploads, one version.

## Pin the version Xcode uploads

In `ExportOptions.plist`, keep Xcode from rewriting the numbers you just
carefully derived:

```xml
<key>method</key><string>app-store-connect</string>
<key>destination</key><string>upload</string>
<key>signingStyle</key><string>automatic</string>
<key>manageAppVersionAndBuildNumber</key><false/>
```

Without `manageAppVersionAndBuildNumber = false`, Xcode may silently bump the
build number during export, and the number you verified against the API is not
the number that gets uploaded.

## A release build failing on correct code means a stale checkout

If a release build fails on a type error that makes no sense — the API you're
calling matches the version in `Package.resolved`, and the code reads correctly —
compare what's resolved against what's actually checked out. SwiftPM keeps
package sources in DerivedData, and they can lag a dependency bump, so the
compiler is type-checking against a version the manifest no longer pins:

```
find ~/Library/Developer/Xcode/DerivedData/MyApp-*/SourcePackages/checkouts \
     -name "*.swift" -path "*TheDependency*"
```

Clearing DerivedData for the project resolves it. Worth ruling out early: this
looks exactly like a real breaking-change bug, and you can burn a long time
"fixing" source that was never wrong.
