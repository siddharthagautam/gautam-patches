# Snapchat development — post-v1.1.0
Updated: 2026-12-30

## 14.37.0.56 support required before v1.2.0 (2026-12-30)

- [x] Owner requested 14.37.0.56 alongside 14.35.1.0. Added an experimental 335872 target. Preserve v1.1.0 and keep PR #16 in draft until release checks pass.
- [x] Verified local APKM SHA-256 `d864c33c322026ff0e34666724d6abb18e61aa54816323c8b0099d25bc58bd71`. Base and 30 splits matched Snap's pinned signing certificate and package/version code. Config splits omit the version name. Only accept an empty name on a split paired with a matching base. Use `python -B tools/snapchat_candidate.py original.apkm`.
- [x] Mapped 309 Direct Share shortcuts, three share targets in their XML, Quick Cut offer 0x7f133927 and both full merge layouts. Support six original manifest controls, OLED, accent, Quick Cut and experimental fixed-slot feed reduction. Added opt-in promoted notification and full-screen intent permission removal for the new build. The latter may affect incoming calls on the lock screen. Neither changes paid features.
- [x] Added Forest and Dark plum backgrounds plus Rose, Aqua and Lime accents. Compiled tools/VerifyPalette.kt with Palette.kt. Verified all 42 pairs in both orders on both full merge profiles, including rejection of modified unrelated bytes and alpha. Device-specific split selection may change the fingerprint and stop resource patches. Never force a mismatch.
- [x] Morphe Desktop 1.16.0 with a temporary local compatibility adapter for its older Kotlin DSL and XML API applied feed alone and all 12 together. Both passed payload and bytecode comparisons against the unpatched normalized merge. 92,724 classes, 377,276 implemented methods, one intended method with two inserted instructions, no other compared instruction differences. This does not validate all DEX metadata or actual ad coverage.
- [x] Verify full merges with `tools/snapchat_verify_output.py` using `--merge-1437 normalized` or `raw`, the selected patch flags, and `--resigned` only when applicable. Append `14.37.0.56` to the VerifyFeedAds.java command. The unsigned combined output passed 4 KiB alignment only. Realigned an emulator copy with zipalign -P 16 before temporary signing, verified v1/v2/v3 signatures, alignment and expected resources. No signed output, original input or keys in Git.
- [x] 56 Python tests passed. GitHub Actions buildAndroid passed for ef3821f (run 52887331488). Device checks now distinguish original 335872 from installed 2147483647 and report unreadable exit history as unknown. Created Gautam_Test_37, Android 17 API 37.2 with ARM64 translation. Confirmed boot and airplane mode with Wi-Fi off. Only a fresh offline emulator install was authorized. tools/snapchat_emulator.py checks the named AVD and ignores connected phones and refuses existing installs and default network routes before installation.
- [ ] Verify actual Manager and current Desktop builds without the adapter. Check split filtering, resource preservation, standalone selections, and 14.35 regressions. Verify offline launch on the dedicated emulator. A launch alone cannot establish account safety or logged-in functionality. No physical phone installation, data clearing, authentication or private messages.

## Baseline / guardrails
- Stable release remains **v1.1.0**; do not merge to `main`, tag or publish a stable release without explicit owner approval.
- Scope new patch code to `patches/src/main/kotlin/app/gautam/patches/snapchat/`. Preserve all 11 Vaporgram patches, QR Scanner patch, and their extension code unchanged.
- Do not bypass Snapchat authentication, paid lenses/entitlements, account security, device-integrity checks or server-side restrictions. UI-only hiding of promotional elements is a candidate; it does **not** grant paid features.
- Snapchat warns unauthorized modified clients may lead to login/account lock. Avoid testing on a valuable personal account.

## Verified repository findings
- [x] Two baseline Snapchat patches: OLED black native backgrounds, and Hide the Quick Cut Lens+ offer.
- [x] The original two declare **Snapchat 14.35.1.0 / versionCode 332472**, standalone APK, and a signing certificate fingerprint.
- [x] OLED patch checks the exact `resources.arsc` SHA-256 and three byte offsets, then changes those native dark values to black; it is **not safe to assume compatibility with newer builds**.
- [x] Quick Cut patch targets `res/PL2.xml` and `@string/quick_cut_get_lens_plus`, and fails closed if layout differs.
- [x] README identifies 11 Vaporgram + 1 QR Scanner + 2 Snapchat patches; no existing TODO.md found on main.
- [x] Repository v1.1.0 release exists and latest main GitHub Actions release run succeeded. This does not establish Snapchat runtime compatibility.

## Verification checklist
- [x] Located the previously provided standalone Snapchat APK **14.35.1.0 (332472)**. Package/version, signer and exact resource bytes verified; do not distribute APK.
- [x] Applied dev.1 in Morphe Desktop 2.6.3 on the original APK in six unsigned configurations. All patch applications succeeded; five strict output checks passed, Quick Cut alone failed due to resource rebuilding. See follow-up below; See subsequent Manager results below.
- [x] Owner's local ADB diagnostic confirmed API 37 and installed package versions. Preserve the existing installation and data. Use a separate standalone input for patch-only testing. See Windows follow-up.
- [ ] Test both existing features visually and for crash-free startup, camera, chat, editing and app reopen in a controlled setup.
- [ ] Investigate additional **presentation-only** changes: local promotional banners/upsell buttons, OLED theme consistency, visual clutter and optional UI toggles. Only implement where specific resources and safety are verified; do not suppress consent, security, reporting or critical controls.
- [ ] For any advertising change, distinguish locally decorative placements from dynamic/server-delivered ads; do not promise all ads can be removed.
- [x] Added preflight and strict output verification tests (17 fixture tests passed); 12 non-Snapchat metadata records unchanged through dev.2, full bundle built.
- [ ] Reconfirm supported versions after any Snapchat update; never broaden `Compatibility` without APK-level tests.
- [x] Owner approved v1.2.0 conditional on passing the release gate.

## ChapChap reference review (2026-12-27)
- [x] Reviewed [published patch metadata](https://github.com/AP-Dro1d/ChapChap/blob/main/patches-list.json), [README](https://github.com/AP-Dro1d/ChapChap/blob/main/README.md), [release v1.1.1](https://github.com/AP-Dro1d/ChapChap/releases/tag/v1.1.1), and [author's test report](https://github.com/AP-Dro1d/ChapChap/blob/main/TEST_REPORT.md).
- ChapChap v1.1.1 advertises 206 patches / 76 options; targets APKM bundles for 14.37.0.56 and 14.33.1.0. Neither is Gautam's verified standalone 14.35.1.0 target. Reported tests are upstream evidence only, not our device results.
- GPL-3.0 upstream; prefer independent implementation of ideas, and preserve copyright notices and license obligations if reusing code. Do not combine bundles without reviewing target and dependency conflicts.

### Candidate backlog
- [ ] P1: Optional, narrowly scoped hiding of local promotional placements in Stories, Spotlight and Chat; verify ordinary content, error states and purchase/consent controls remain accessible. Do not interfere with required server checks.
- [ ] P1: Verify the implemented OLED and accent choices visually in both themes and check editor controls.
- [ ] P1: Create a lightweight original settings panel with independently selectable tweaks and clear status/version information; provide a reset/disable-all option.
- [ ] P2: Optional local clutter controls, text sizing and launch appearance; preserve reporting, account/security and essential navigation controls.
- [ ] P2: Local message-composer conveniences (drafts, character count, quick replies requiring manual send); avoid silent retention of ephemeral content.
- [ ] P2: Local quiet hours for optional patch reminders, redacted diagnostics, settings backup/import and crash-loop safe mode; never include credentials or message content in diagnostic exports.
- [ ] P2: Optional screen shield to prevent accidental capture of one's own display, preserving existing sender-facing screenshot/read signaling.
- [ ] Verify each candidate's dependencies, supported APK, and on-device behavior before adding it to a release.

### Outside current approved scope
ChapChap advertises ghost read receipts, screenshot detection/notification suppression, presence changes, signature spoofing, security-check modifications, paid feature unlocking, and automation. Read/screenshot signals are visible to conversation participants and changing them is not a cosmetic toggle; do not port these as part of the current UI-only effort. Do not bypass authentication, account security, paid entitlements or server restrictions. No claim that ChapChap features work on Gautam's target. Do not use a personal account to test unauthorized modifications.

## Follow-up: private chat behavior and verification (2026-12-27)
- Owner requested invisible reads, suppression of screenshot notifications, and hiding typing indicators, with no account or device ban.
- [x] Checked [Snapchat's third-party app policy](https://help.snapchat.com/hc/en-gb/articles/7012343686932-Can-I-use-third-party-apps-or-plug-ins-with-Snapchat) and [account lock guidance](https://help.snapchat.com/hc/en-us/articles/7012315286164-My-Snapchat-account-is-locked). No verified no-ban modification exists; unauthorized tweaks can trigger locks, and associated devices may also be banned.
- [x] Official [Chat Preview notifications](https://help.snapchat.com/hc/en-gb/articles/48712730905748-How-do-Notifications-with-Chat-Preview-work) do not mark a message as opened when the preview is read. This is a limited alternative, not an invisible full-chat read. Drafting locally outside the conversation is a possible typing-privacy convenience without altering outgoing indicators.
- [ ] No implementation of sender-facing receipt, screenshot or typing-signal suppression under the no-ban / no-security-bypass constraints. No signature spoofing, integrity-check bypass, or detection evasion.
- [x] Added read-only `tools/snapchat_preflight.py`. It verifies package/version using Android build-tools, original signer, exact resource-table hash and expected color offsets, and required layout entry. It does not install, patch, or alter APKs. Run on the ADB host: `python3 tools/snapchat_preflight.py /path/to/original.apk` (requires aapt/aapt2 and apksigner; explicit paths supported).
- [x] Added `tools/test_snapchat_preflight.py`. Local fixture tests: 11 passed (`python3 -m unittest discover -s tools -p 'test_snapchat_preflight.py' -v`).
- [x] Original APK preflight evidence obtained directly using aapt2 and an APK signature verifier; Morphe Desktop patching also tested. The owner subsequently verified combined patching in Manager on dev.4. Runtime testing remains open. Fixture and APK-level tests do not establish runtime or account safety.
- [ ] Obtain an authorized device test environment. No stable publication until release gate passes.

## Snapchat appearance implementation (2026-12-27)
- [x] Existing OLED patch now offers selectable OLED black (unchanged default), Graphite, Midnight blue and Deep slate presets through the same Morphe option API already used in this repository. The same three offsets, expected original bytes, exact resource SHA-256, original signer and target version are retained. Added explicit bounds checking; no resource writes until all checks pass.
- [x] Existing Quick Cut offer patch now requires exactly one matching dedicated promotional container rather than selecting the first match. Zero or multiple matches fail closed before layout edits.
- [x] Both revisions passed the GitHub Actions Verify project compiles step (no release published): [OLED CI](https://github.com/siddharthagautam/gautam-patches/actions/runs/52135213379), [Quick Cut CI](https://github.com/siddharthagautam/gautam-patches/actions/runs/52135234799).
- [x] Verified each of the four preset outputs on the original APK: only the three specified RGB values changed, alpha preserved. Visual contrast, light/dark transitions and Quick Cut controls remain untested on device.
- [ ] Investigate additional local ad/promotion placements and safe local draft conveniences after real APK inspection. No receipt/typing/capture notification suppression or ban-evasion implementation.
- Do not manually modify release metadata / tags; generate patch list when a verified release is approved.

## Morphe catalog and release approval (2026-12-27)
- [x] Owner provided screenshots showing Gautam correctly listed in Morphe's public catalog for Snapchat (2 patches, 14.35.1.0) and Vaporgram (11 patches, 9.0.7-major).
- [x] Owner approved release after the development update. Record approval for the current scope, but do not claim runtime verification that has not occurred.
- [x] Published [v1.2.0-dev.1](https://github.com/siddharthagautam/gautam-patches/releases/tag/v1.2.0-dev.1) via [PR #15](https://github.com/siddharthagautam/gautam-patches/pull/15) and [successful release CI](https://github.com/siddharthagautam/gautam-patches/actions/runs/52135725436). `main` remains at v1.1.0.
- [x] Verified generated dev patch list: 14 total; both Snapchat patches retain 14.35.1.0 (332472), OLED shows all four choices, and all 12 non-Snapchat metadata entries are identical to stable v1.1.0. APK patching subsequently tested as documented below; device tests pending.

## On-device test checklist
The stable PR [#16](https://github.com/siddharthagautam/gautam-patches/pull/16) is held as a draft to avoid accidental release while the device is unavailable. Approval covers dev.7 subject to successful testing, including the accent feature.

1. On the ADB host, confirm the authorized device is available (`adb devices -l`). Do not post serials or private account data in public issues.
2. Use a legitimately obtained **standalone original Snapchat 14.35.1.0 (332472) APK**. Run `python3 tools/snapchat_preflight.py /path/to/original.apk` with Android SDK build-tools installed. Stop if package, version, signer or resource hash differs.
3. In Morphe Manager, enable pre-release patches for Gautam and select **v1.2.0-dev.7** and select all ten Snapchat patches to reproduce the phone test; patch only, do not install yet. Quick Cut standalone preservation passes in dev.7. Do not use dev.3. Do not uninstall or overwrite an existing personal installation if that risks data loss; do not bypass signing or integrity restrictions.
4. Patch copies with each feature independently and both together. Verify patch logs show success; inspect output resources for expected edits only. Test OLED black (default), Graphite, Midnight blue, and Deep slate separately; alpha must stay opaque and light mode unaffected.
5. On a controlled device/setup with no valuable account at risk, verify startup, theme switching, camera UI, Quick Cut entry/exit and editor controls. Confirm Lens+ offer is hidden only on its dedicated screen; no entitlement or security behavior is changed. If required login or security checks fail, stop.
6. Record device OS version, manager version, input APK SHA-256, patch bundle version, selected options, patch log summary, pass/fail, and sanitized screenshots if useful. Never include private messages, credentials, or tokens. Compare against the original app where practicable. Keep the stable version until all required checks pass.

## Release gate
- [x] Both Snapchat changes passed compilation and prerelease CI.
- [x] Eleven dev.7 Desktop APK comparisons passed on 14.35.1.0 (332472).
- [x] Manager patching and signing passed with nine patches on dev.6.
- [ ] Verify the dev.7 Manager report with the experimental feed patch selected.
- [ ] Controlled launch and runtime UI smoke tests documented; do not risk an existing account or installation.
- [x] Non-Snapchat source code and generated metadata verified unchanged; full bundle compiled. Runtime regression tests remain pending.
- [x] Owner requested stable promotion of dev.7 on 2026-12-30. Approval recorded. Device checks still pending.

## Actual APK verification and Quick Cut regression — 2026-12-27
- Original verified: standalone APK 14.35.1.0 code 332472, SHA-256 `4a37f9247cefb7347797f2e841438fc103da9cc952a605aca4701bd1888c7d61`. Signer verification succeeded; certificate matches patch compatibility. Resource table SHA-256 matches the expected fingerprint in OLED patch. No APK uploaded or installed.
- Morphe Desktop 2.6.3; aapt2 2.19-12006047. All six dev.1 applications succeeded, no force flag: four independently selected colors, Quick Cut only, and both patches with OLED black. Strict output comparison passed the four colors and combined output.
- Quick Cut alone failed strict preservation: resource-table length changed from 63,154,396 to 63,563,620; 18,053 resource names changed despite all 38,873 IDs remaining. Original and output manifest semantics were equal, but no device regression can be ruled out.
- [v1.2.0-dev.2](https://github.com/siddharthagautam/gautam-patches/releases/tag/v1.2.0-dev.2) compiled and published, asset SHA-256 `b64a8be6cf228986cadb5528256531dfad92d7041beeeffe9d5b2f5722305e91` verified. Quick Cut-only strict comparison still fails; do not promote this candidate.
- Revised Quick Cut patch now targets the exact binary XML hash, inserting a hidden wrapper without regenerating resource IDs or strings; a locally constructed prototype passed normalized XML tree comparison. [Candidate CI](https://github.com/siddharthagautam/gautam-patches/actions/runs/52169496906) initially compiled but failed the release push due to a concurrent TODO update. See subsequent results below.
- Added `tools/snapchat_verify_output.py` and six fixture tests: all 17 Snapchat fixture tests pass. Run `python3 -m unittest discover -s tools -p 'test_snapchat*.py'`, then `python3 tools/snapchat_verify_output.py original.apk patched.apk --quick-cut --aapt /path/to/aapt2` (add `--color Graphite` or other exact preset when applicable).
- Investigated additional 252 promotion-related resource strings and static layouts: only known Quick Cut offer and a Bitmoji selector/CTA layout appeared as directly matching static candidates; Bitmoji target was not isolated enough to hide without risking legitimate navigation. Feed ad placements remain unverified; no speculative patches added.
- Main and stable remain untouched; PR #16 stays draft until strict real-APK and controlled phone tests pass.

### Subsequent candidate results
- dev.3 CI succeeded after retry, but Morphe Desktop failed on Quick Cut raw resource access before making edits (`Package com.snapchat.android not found`). Do not use dev.3. Public patcher API resolves res/ resource paths only through decoded resource packages; a raw resource patch does not populate them. The prototype succeeded but the actual bundle did not.
- Restored guarded XML implementation, [v1.2.0-dev.4](https://github.com/siddharthagautam/gautam-patches/releases/tag/v1.2.0-dev.4), [successful CI](https://github.com/siddharthagautam/gautam-patches/actions/runs/52169955563), asset SHA-256 `031b537e159ae949c7aaf4fa455074edd82c8c55d21067ed40ed43553e5df220`. Actual Morphe Desktop patch and strict verification passed combined both patches with OLED black. Quick Cut-only application succeeded but strict resource table check still fails. No stable promotion. All 12 other-app metadata records remain identical to stable and 14 total patches present.
- Owner confirmed wireless ADB connected on their local computer; the hosted workspace has no local network access or ADB device transport. Requested a patch-only Morphe Manager test for dev.4 with both patches enabled; do not install over personal Snapchat. Owner supplied screenshot evidence below; Manager patch-only gate passed for both patches together. Runtime tests and standalone Quick Cut regression remain release blockers.

## Phone verification — 2026-12-27
- Owner provided two Morphe Manager patching-report screenshots. Snapchat standalone 14.35.1.0, input 211.45 MB, Gautam 1.2.0-dev.4, 2 patches selected, Android 17 (API 37), Samsung arm64-v8a, Manager 2.13.0, patcher 2.9.2, JVM 3072 MB.
- Both `Hide the Quick Cut Lens+ offer` and `OLED black native backgrounds` succeeded; output signing succeeded and Manager reported **Patching succeeded**. Output 173.67 MB, 2 s, peak memory 586 MB. Log shows 21 non-arm64 library files stripped, consistent with Manager's architecture selection. The specific OLED option is not visible in the screenshots; combined OLED black was requested and independently verified in Desktop.
- No installation, launch, account sign-in, screenshot notification behavior or visual feature behavior is evidenced by this patch report. No claim of runtime safety or no-ban guarantee. Standalone Quick Cut resource-table regression remains open. Stable v1.1.0 unchanged; PR #16 remains draft.

## Feature audit from the owner's checklist

| Feature | Status for Snapchat 14.35.1.0 |
| --- | --- |
| Remove Stories ads | Experimental fixed-slot patch; runtime coverage unverified. |
| Remove Spotlight ads | Experimental fixed-slot feed patch; runtime coverage unverified. |
| Remove Chat ads | Open. Keep ad choices and sponsorship disclosures accessible. |
| AMOLED theme | Partial. Three native dark backgrounds, with OLED black and three alternatives. |
| Custom accents | Optional Sky, Mint, Lavender and Peach for enabled native accent buttons. Choose in Morphe before patching. Other controls may use separate styles. |
| In-app patch settings | Open. Current settings are in Morphe. |
| Hide unnecessary UI | Partial. Quick Cut Lens+ offer and Android Direct Share suggestions. |
| Persistent drafts | Open. Limit future work to user-authored drafts with explicit retention and deletion controls. |
| Quick replies | Open. Require manual send. |
| Custom refresh rate | Open. No display mode requested by this bundle. |
| Invisible reads, screenshot alert suppression, hidden typing | Absent. No verified way to meet the owner's no-ban and security constraints. |
| Unlock Snapchat+ or paid lenses | Excluded under the original entitlement restriction. |

- Checked 4,433 packaged XML resources for direct references to 17 Stories, Spotlight and sponsored Chat strings. No matches. The commercial playback and progress controls found in compiled layouts do not establish a safe ad removal point.
- Accent evidence: enabled button selector uses attribute `0x7f040284` in four theme entries. Disabled button and black foreground attributes are separate. The four new colors have computed contrast ratios of at least 10.59:1 against that foreground. Verify actual rendering in light and dark themes, disabled controls, and other consumers of the shared attribute.

### [v1.2.0-dev.5](https://github.com/siddharthagautam/gautam-patches/releases/tag/v1.2.0-dev.5) — optional button accents

- [x] [Release CI passed](https://github.com/siddharthagautam/gautam-patches/actions/runs/52171214367). Verified bundle SHA-256 `b9a1e1ab2de08689d84312c280f07af497a6195a2ff71ec354a97d4389de7002`. 15 entries, 3 Snapchat, all 12 other entries unchanged from dev.4.
- [x] 21 Python tests passed. Seven unsigned Morphe Desktop APK comparisons passed on 14.35.1.0. Sky, Mint, Lavender and Peach separately, Deep slate alone, Mint with Midnight blue and Quick Cut, and OLED black with Quick Cut and default yellow. Example verification flags for all three are `--accent Mint --color "Midnight blue" --quick-cut`.
- [ ] The dev.6 phone test includes the dev.5 accent patch. Inspect actual button appearance on a controlled device. Quick Cut standalone preservation subsequently passed in dev.7. Stable release held.

### [v1.2.0-dev.6](https://github.com/siddharthagautam/gautam-patches/releases/tag/v1.2.0-dev.6) — six new optional controls

[Release CI](https://github.com/siddharthagautam/gautam-patches/actions/runs/52172013817) succeeded. Bundle SHA-256 `aa8f105afaa3022c41f7b3d803a01e41edcd92719f6a1dcec89a925435223d24`. The catalog contains 9 Snapchat patches and all 12 non-Snapchat entries match stable v1.1.0. All six new controls default off.

| Optional patch | Manifest effect | Trade-off to verify |
| --- | --- | --- |
| Remove advertising ID permissions | Google Play and Android AdServices advertising ID permissions removed | Other identifiers and feed ads may remain |
| Remove AdServices attribution permission | Android attribution permission removed | Ads can still appear |
| Remove address book permissions | Removes both read declarations, profile and write | Contact discovery and sync may stop working |
| Remove background location permission | Preserves foreground permission declarations | Background Snap Map updates may be limited |
| Remove media location permission | Removes shared media location metadata permission | Does not scrub geotags from files |
| Hide Snapchat Direct Share suggestions | Removes 302 share-target metadata references and one legacy chooser entry, retaining ordinary share intent filters | Cached suggestions may remain |

- [x] 27 fixture tests passed. Use `tools/snapchat_verify_output.py` with repeatable `--privacy` flags for `ad-id`, `attribution`, `contacts`, `background-location`, `media-location`, and `direct-share`.
- [x] Strict Morphe Desktop comparisons passed on original 14.35.1.0 for all nine together, each new control paired with OLED black, all six with OLED black, and default selection.
- [ ] Each new control alone and the six together without a palette change passed exact manifest comparisons but failed strict resource-table preservation. All seven rebuilt tables matched the known dev.4 standalone Quick Cut rebuild byte-for-byte. Keep stable on hold.
- [ ] Runtime behavior remains unverified. Use a controlled setup to check launch, permission denial handling, regular Android sharing, contact discovery, location sharing, and photo imports. No phone installation or account tests performed here.

### dev.6 phone patching and ARM64 comparison

- [x] Owner's Manager 2.13.0 log on Android 17 / API 37, patcher 2.9.2, confirms all nine Snapchat patches succeeded on standalone 14.35.1.0 (211,453,943 bytes). Signing succeeded in 122 ms. Total time 1.935 s, signed size 173,674,587 bytes. Color choices were not logged.
- [x] Desktop reproduction with all nine patches, default colors and `--striplibs=arm64-v8a --unsigned` matched the phone's archive counts (11,578 reused, 3 rebuilt, 21 stripped). Only 21 non-ARM64 libraries were removed relative to the verified all-architecture desktop output. All 11,581 retained payloads matched byte for byte between desktop builds. The signed phone APK was not independently inspected.
- [ ] Runtime checks remain open. Standalone resource preservation subsequently passed in dev.7 (see below). Keep stable on hold.


## [v1.2.0-dev.7](https://github.com/siddharthagautam/gautam-patches/releases/tag/v1.2.0-dev.7) — standalone preservation and experimental feed ad reduction

- [x] [CI passed](https://github.com/siddharthagautam/gautam-patches/actions/runs/52173329222). Bundle SHA-256 `440cd03a4cf0930b645bc7abf53ca602937f11d63611ad3e2cfe3c01fbe17c07`. Ten Snapchat patches. All 12 other records are unchanged versus stable v1.1.0.
- [x] Fixed broad table rewriting in standalone Quick Cut and each of the six manifest controls. A hidden dependency finalizes after all patches: when the table hash equals the original, change one opaque color value's type from Android RGB8 (0x1d) to ARGB8 (0x1c), keeping all four identical color bytes. This makes Morphe carry the table through its raw-resource output path. If a palette patch has already modified the table, no encoding change is needed. The original table is preserved apart from precisely this one type byte; the aapt2 resource dump of the actual Quick Cut output is identical to the original. This workaround is specific to the verified APK/patcher behavior and should be revisited if upstream fixes its table encoder.
- [x] Added optional **Reduce fixed-slot feed ads**. ChapChap's [ad-gate implementation](https://github.com/AP-Dro1d/ChapChap/blob/main/patches/src/main/kotlin/fr/josselinonduty/snapchat/ads/DisableAdsPatch.kt) provided a search lead; independent APK inspection located two calls in the fixed-slot insertion method marked `FixedSlotAdInsertionDataSourceV2` and `SPOTLIGHT_FEED`. The Gautam patch keeps shared gate evaluation and changes only these two local consumer results to false, selecting the existing no-ad branch. No upstream hooks, telemetry blocking, native Chat request callback or server-response modifications are included. Exact class, method, signature, anchors, call indices and result registers are guarded. Other placements may remain. No guarantee of Stories, Spotlight or Chat removal in actual use.
- [x] 29 fixture tests passed. Eleven actual Morphe Desktop APK comparisons passed: Quick Cut alone, six manifest patches individually, all six without palette, all nine prior patches, feed ads alone, all ten combined. The last two also passed DEX comparison with `tools/VerifyFeedAds.java` (93,821 classes, 378,842 implemented methods, exactly one intended method changed by two instructions, no other differences in the compared instruction sequences and operands). Branch destinations checked in the modified method. Baseline profiles and DEX packing may change as expected; the verifier is not an exhaustive comparison of all DEX metadata or runtime behavior. Run the Python verifier with `--feed-ads` together with the relevant resource flags, then `java -Xmx3g -cp morphe-desktop.jar tools/VerifyFeedAds.java original.apk patched.apk`.
- [ ] Remaining: dev.7 Morphe Manager patch-only test, launch and actual Stories/Spotlight feed behavior, Chat ad investigation (native request callback found, no change implemented), UI/accessibility smoke tests, and final release review. No account security or entitlement bypass, no phone install. Main remains unchanged.

## Stable release review — 2026-12-30

All 29 fixture tests passed again at b1e445a. Only documentation and verification tools changed since the dev.7 tag. Keep PR #16 in draft until the dev.7 phone report and runtime results are documented. Record launch/reopen, camera, chat, Quick Cut, theme rendering and feed scrolling. Record ad observations separately. Chat ad removal is outside this candidate.


### Windows verification follow-up (2026-12-30)

- [x] At f8dc4ab, all ten distinct Snapchat entries share the standalone 14.35.1.0 (332472) target and certificate. Only OLED and Quick Cut are enabled by default. All 11 Vaporgram and one QR Scanner records match v1.1.0 exactly. No source changes outside Snapchat under patches/ or extensions/ since stable.
- [x] Reconfirmed dev.7 release CI success (52173329222). Compiled VerifyFeedAds.java with the available Morphe Desktop 1.16.0 JAR. Local Gradle could not resolve services.gradle.org for the uncached 9.9.3 distribution. No fresh APK or DEX comparison was run.
- [x] 38 Python tests passed, including all 16 palette pairs, archive checks and mocked device reports. Run `python -B -m unittest discover -s tools`. For signed Manager output stripped to ARM64, add `--arm64-only --resigned` to the output verifier with the actual selection flags. Only use these options when applicable. Verify the output signature separately. Feed changes still require VerifyFeedAds.java.
- [x] Owner ran the local diagnostic on the SM-S948 series phone (API 37). Installed Snapchat 14.37.0.56 (2147483647) and Morphe Manager 2.13.0 (39983018) each had 16 retained exits with zero reported crashes, native crashes or ANRs. Exit records may span builds. These results cannot establish dev.7 stability or identify the installed patch set.
- [x] Narrowed queries to the two exact packages. Added regression coverage for a mismatched version code and missing Manager. All 40 fixture tests passed.
- [ ] Installed Snapchat differs from the supported standalone original 14.35.1.0 (332472). Do not patch the installed build or downgrade it. Use a separately verified original for a dev.7 Manager patch-only run with all ten selected. Record selected colors and signing result without installing.
- [ ] Controlled runtime verification remains open for launch/reopen, camera, Quick Cut, OLED and accents. Record Stories and Spotlight separately. No private conversations, install, uninstall or data reset authorized. Keep PR #16 in draft and v1.1.0 stable until verification passes.
