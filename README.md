# Nocturne for OmegaTube

Nocturne is a native OmegaTube interface plugin in midnight graphite. It pairs an immersive artwork-led Home with restrained silver-blue remote focus, an overlay navigation rail, and smoked surfaces for Settings, Account and dialogs.

**Version 1.0.0 · SDK 1.0.** The package passes the OmegaTube 1.7.1 installer and parser against the pinned upstream source. Samsung QN95B rendering and remote behavior still require an on-TV check.

## Install the TV test build

In OmegaTube, open **Settings › Interface › Add a plugin by its address**. Enter the URL below and confirm **Install** when OmegaTube asks you to approve the plugin. The ZIP is hosted on the `tv-test` branch for physical-device testing before release.

```text
https://raw.githubusercontent.com/paras-moharle/nocturne-omegatube-plugin/tv-test/plugin.zip
```

To switch back, select **Omega** under **Settings › Interface**. Use **Remove** on Nocturne to uninstall it. See the [QN95B test checklist](docs/TESTING.md#first-qn95b-pass).

## Install a local build on a Samsung TV

You need OmegaTube installed with **Settings › Interface › Add a plugin by its address** and the TV and computer on the same private network.

1. In a terminal, verify `plugin.zip`, copy it into an otherwise empty serving directory, and start a server on your computer's private LAN IP. Find the address beside the connected Wi-Fi or Ethernet interface in the command output. Enter the IP without its CIDR suffix.

   ```bash
   sha256sum -c plugin.zip.sha256
   nocturne_share=$(mktemp -d)
   cp plugin.zip "$nocturne_share/"
   ip -4 -brief address
   read -r -p 'Computer LAN IP (for example 192.168.1.42): ' nocturne_lan_ip
   printf 'Enter this address on the TV: http://%s:8765/plugin.zip\n' "$nocturne_lan_ip"
   python3 -m http.server 8765 --bind "$nocturne_lan_ip" --directory "$nocturne_share"
   ```

2. In OmegaTube on the TV, open **Settings › Interface › Add a plugin by its address**. Enter the printed URL, using the computer's IP. The TV cannot reach the computer through `localhost` or `127.0.0.1`.
3. Confirm **Install** at OmegaTube's “not validated” warning. OmegaTube selects Nocturne after a successful install. Go to Home and test D-pad focus. A signed-in account supplies recommendations for the complete Home test. To see muted video, enable **Home video preview** under **Settings › Interface**.
4. Press **Ctrl+C** on the computer to stop the temporary server after installation. If you want to switch back, select **Omega** under **Settings › Interface**. Use **Remove** on Nocturne to uninstall it.

If the download fails, check that both devices are on the same network segment, that the address is your computer's private IPv4 address, and that the TV can reach TCP port 8765. Some guest networks block peer-to-peer access. Check OmegaTube's version first if the menu item is missing.

## Install from a release

Once v1.0.0 is published, use the [v1.0.0 ZIP](https://github.com/paras-moharle/nocturne-omegatube-plugin/releases/download/v1.0.0/plugin.zip) in the same OmegaTube menu. To update, install the new version's asset URL. OmegaTube uses the same plugin id to replace the previous version.

## Rebuild and verify

Using Python 3.14 and the pinned Pillow version:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python tools/generate_assets.py
python tools/validate_plugin.py
python -m unittest discover -s tests -v
./make-zip.sh
python tools/validate_plugin.py --zip plugin.zip
sha256sum -c plugin.zip.sha256
```

The ZIP contains the six root JSON files, referenced images and the MIT license notice. The validator implements the deliberately narrower Nocturne profile and checks its chosen geometry and contrast. For the host compatibility check and the remaining TV verification, see [TESTING.md](docs/TESTING.md). See [DESIGN.md](docs/DESIGN.md) for surface and screen details and [SDK-AUDIT.md](docs/SDK-AUDIT.md) for the complete upstream configuration inventory and differences from the documentation.

## GitHub release preparation

The manifest's homepage points to the [Nocturne repository](https://github.com/paras-moharle/nocturne-omegatube-plugin). Keep the plugin id stable so OmegaTube can replace existing installations. The update field is omitted pending a release endpoint.

1. Confirm the `main` workflow passed and complete physical TV testing. The branch workflow validates the sources and produces the ZIP and checksum as an Actions artifact.
2. When ready to publish, push a tag matching `plugin.json` to start the release job.

   ```bash
   git tag -a v1.0.0 -m 'Nocturne 1.0.0'
   git push origin refs/tags/v1.0.0
   ```

3. Wait for **Verify and package Nocturne**. The tag job attaches `plugin.zip` and `plugin.zip.sha256` to a release without replacing an existing release. Copy the resulting asset URL for the TV.

## Credits

Nocturne configuration and graphics are original and MIT-licensed. [OmegaTube](https://github.com/IIyn/omegatube) and [Catppuccin Latte for OmegaTube](https://github.com/IIyn/catppuccin-latte-omegatube-plugin) were the technical references. Nocturne is an independent plugin and is not listed as official or validated by OmegaTube.
