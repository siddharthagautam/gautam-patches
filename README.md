# Gautam Patches

Community-maintained patches for Android apps, built for [Morphe](https://github.com/MorpheApp).

## Add this source to Morphe

https://morphe.software/add-source?github=siddharthagautam/gautam-patches

[Vaporgram setup, Prism settings and device tests](docs/vaporgram.md)

## Available patches

<!-- PATCHES_START EXPANDED -->
> **[v1.0.0-dev.2](https://github.com/siddharthagautam/gautam-patches/releases/tag/v1.0.0-dev.2)**&nbsp;&nbsp;•&nbsp;&nbsp;`dev`&nbsp;&nbsp;•&nbsp;&nbsp;3 patches total
<details open>
<summary>📦 QR Scanner&nbsp;&nbsp;•&nbsp;&nbsp;1 patch</summary>
<br>

**🎯 Supported versions:**

| 1.0 |
| :---: |

| 💊&nbsp;Patch | 📜&nbsp;Description | ⚙️&nbsp;Options |
|----------|----------------|-----------|
| [Hide banner ads](#hide-banner-ads) | Hides and collapses banner ads on the home and scan-result screens. |  |

</details>

<details open>
<summary>📦 Snapchat&nbsp;&nbsp;•&nbsp;&nbsp;2 patches</summary>
<br>

**🎯 Supported versions:**

| 14.35.1.0 |
| :---: |

| 💊&nbsp;Patch | 📜&nbsp;Description | ⚙️&nbsp;Options |
|----------|----------------|-----------|
| [Hide the Quick Cut Lens+ offer](#hide-the-quick-cut-lens-offer) | Hide the Get Lens+ button on the Quick Cut editor screen. |  |
| [OLED black native backgrounds](#oled-black-native-backgrounds) | Use pure black for three native dark-theme background values in Snapchat 14.35.1.0. |  |

</details>

<!-- PATCHES_END -->

## Building locally

1. Set up JDK 21, Android SDK Platform 37 and Build Tools 36.0.0.
2. Run `./gradlew buildAndroid`.
3. Find the generated bundle at `patches/build/libs/patches-*.mpp`.
4. Apply it to the original supported APK using Morphe Desktop.

Do not redistribute third-party APKs. This repository distributes patch code and patch bundles only.

## License

Gautam Patches is licensed under the [GNU General Public License v3.0](LICENSE).
