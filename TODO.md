# Snapchat development — post-v1.1.0
Updated: 2026-12-27

## Baseline / guardrails
- Stable release remains **v1.1.0**; do not merge to `main`, tag or publish a stable release without explicit owner approval.
- Scope new patch code to `patches/src/main/kotlin/app/gautam/patches/snapchat/`. Preserve all 11 Vaporgram patches, QR Scanner patch, and their extension code unchanged.
- Do not bypass Snapchat authentication, paid lenses/entitlements, account security, device-integrity checks or server-side restrictions. UI-only hiding of promotional elements is a candidate; it does **not** grant paid features.
- Snapchat warns unauthorized modified clients may lead to login/account lock. Avoid testing on a valuable personal account.

## Verified repository findings
- [x] Two existing Snapchat patches: OLED black native backgrounds, and Hide the Quick Cut Lens+ offer.
- [x] Both declare **Snapchat 14.35.1.0 / versionCode 332472**, standalone APK, and a signing certificate fingerprint.
- [x] OLED patch checks the exact `resources.arsc` SHA-256 and three byte offsets, then changes those native dark values to black; it is **not safe to assume compatibility with newer builds**.
- [x] Quick Cut patch targets `res/PL2.xml` and `@string/quick_cut_get_lens_plus`, and fails closed if layout differs.
- [x] README identifies 11 Vaporgram + 1 QR Scanner + 2 Snapchat patches; no existing TODO.md found on main.
- [x] Repository v1.1.0 release exists and latest main GitHub Actions release run succeeded. This does not establish Snapchat runtime compatibility.

## Pending verification
- [ ] Obtain legitimately sourced, matching Snapchat APK **14.35.1.0 (332472)** and record hashes, cert fingerprint and APK/split format. Do not distribute APK.
- [ ] Run the patch suite on a test copy in Morphe and inspect applied resources; capture exact patcher/manager versions and logs.
- [ ] Confirm the device is connected with `adb devices -l`; capture Android version, installed Snapchat package version, and safe backup/recovery plan. The ChatGPT execution environment currently has **no ADB binary or direct phone connection**, so on-device testing has **not** occurred.
- [ ] Test both existing features visually and for crash-free startup, camera, chat, editing and app reopen in a controlled setup.
- [ ] Investigate additional **presentation-only** changes: local promotional banners/upsell buttons, OLED theme consistency, visual clutter and optional UI toggles. Only implement where specific resources and safety are verified; do not suppress consent, security, reporting or critical controls.
- [ ] For any advertising change, distinguish locally decorative placements from dynamic/server-delivered ads; do not promise all ads can be removed.
- [ ] Add unit/resource-level safety tests and fail-closed checks for new features; verify no regressions to Vaporgram and QR Scanner by comparing patch metadata and building all targets.
- [ ] Reconfirm supported versions after any Snapchat update; never broaden `Compatibility` without APK-level tests.
- [ ] Obtain explicit approval **before** merging to `main` or publishing stable.

## Release gate
- [ ] Build/CI passes on review branch.
- [ ] Test APK patching passes with exact supported version.
- [ ] Device smoke tests documented.
- [ ] All non-Snapchat patches unchanged and verified.
- [ ] User explicitly approves stable release.
