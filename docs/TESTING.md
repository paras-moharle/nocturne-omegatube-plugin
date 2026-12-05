# Verification

The compatibility target is OmegaTube 1.7.1 at `f71845e8c8e63416900cfc0684ebc3ea4b526f27` using SDK 1.0. This report covers the local Nocturne 1.0.0 package.

| Category | Status | Evidence |
|---|---|---|
| Manifest and implemented SDK | PASS | Strict Python schema and actual host parser. French locale fell back to English. The parser produced zero warnings on the shipped package. |
| JSON schema, types and ranges | PASS | Validator covers all shipped properties and rejects unknown keys, wrong types, duplicate keys, incompatible versions and out-of-range values. The host has a wider profile, documented in the SDK audit. |
| Color references and text contrast | PASS | Checked token resolution, hero composited over white, rail and page colors, panel/pill centers over white, card focus, and native white-on-accent and duration badges. Hero 11.13:1, focused card 9.47:1, primary text on accent 4.82:1, LIVE 4.57:1 and duration on pure white artwork 12.02:1. The static contrast calculations do not sample a running television. |
| Asset references, PNGs, masks and nine-patch markers | PASS | All 23 PNGs decode as static RGBA. Installer resolved image paths. Validator checks dimensions, alpha, 16:9 mask, transparent outline center, and all four marker edges. A deliberately opaque patch corner was rejected. |
| Card reference and layout geometry | PASS | Verified pinned host's builtin inheritance rules, actual card spec heights, and 1920×1080 position/overlap model. Featured 364×204 → 387.7×217.3, later shelf 342×236 → 360.8×249.0, Home flat grid 407×336 → 427.4×352.8. |
| Archive structure, limits and unsafe paths | PASS | 30 entries, 53,455 bytes in the ZIP and 49,921 bytes after extraction. The archive contains six JSON files, 23 referenced PNGs and `LICENSE.txt`. Tests rejected traversal-like names, absolute paths, duplicate names, symlinks and extras. |
| Asset and package reproducibility | PASS | Generated art compared byte-for-byte with the shipped assets. Two independently written archives matched byte-for-byte and the generated checksum matched locally. |
| Actual host installer and configuration | PASS | .NET 10.0.404 desktop check linked unmodified `PluginStore`, `PluginPackage`, `Json`, `Theme` and spec classes. The check staged the ZIP, rejected the wrong hash, installed, applied, verified configuration, replaced, removed and fell back to Omega. Native network and NUI calls are test seams. No hosted network or actual view tree was exercised. |
| Automated cases | PASS | Fifteen Python regression cases plus the source-linked host integration executable. |
| GitHub Actions | See workflow runs | Branch verification runs the package and host checks and uploads the ZIP and checksum. Release publishing requires a matching tag. |
| Native Samsung TV rendering and device performance | NOT TESTED | No Tizen renderer or QN95B was available to run this package. Nine-patch handling, gradient banding, native video focus transitions, overscan and frame-time still require device observation. |
| Live install transport, remote behavior and all UI screens | NOT TESTED | The harness uses a local ZIP fixture at the native download boundary. It verifies package logic without the TV's HTTP/network stack, NUI, player, sign-in or YouTube. |
| Layout preview and visual comparison | NOT TESTED | Previews were skipped at the user's request. |

## Reproduce the source-linked check

Use an unmodified OmegaTube checkout at the pinned commit and the .NET 10 SDK. The executable compiles those original source files by path. It uses an ephemeral install directory and leaves the upstream repositories untouched.

```bash
git clone https://github.com/IIyn/omegatube.git /tmp/nocturne-omegatube-host
git -C /tmp/nocturne-omegatube-host checkout --detach f71845e8c8e63416900cfc0684ebc3ea4b526f27
dotnet run --project tools/host-check -p:OmegaTubeRoot=/tmp/nocturne-omegatube-host -- \
  "$PWD/plugin.zip" /tmp/nocturne-omegatube-host
```

The upstream test directory currently contains native ELF and memfd tests, unrelated to loading this data package. Upstream describes a future desktop preview but ships no usable visual preview tool in this revision. The desktop executable above checks real C# loader behavior and has no Tizen runtime. This was the strongest local verification available.

## First QN95B pass

Use the TV test build or local installation steps from [README.md](../README.md). Record the displayed OmegaTube version and TV firmware. Use native Back/Exit for every screen and restore Omega if testing is interrupted.

1. Install, open Home, quit and relaunch. Verify Nocturne remains selected.
2. Choose both a snowy or otherwise bright thumbnail and a dark thumbnail. Check two-line hero titles, duration, watched progress, centered focus, and the transition to later shelves and back.
3. Let an eligible item start a muted preview. Move away promptly, then return. Check restart, transition and responsiveness.
4. Expand the rail and inspect the icon and label contrast from normal viewing distance. Move down to account/settings and back with the remote.
5. Search using the TV keyboard. Try a long title, rapid movement through the results row, and a native grid in History/Subscriptions. Open a channel and playlist.
6. Check Settings at rest and focus, Account, a destructive confirmation with Cancel selected by default, and the player with a bright scene and a dim scene. Verify progress, back behavior and controls.
7. Remove and reinstall Nocturne from the same address. Compare long scrolling and repeated screen switches in Omega before considering any on-device performance claim.
