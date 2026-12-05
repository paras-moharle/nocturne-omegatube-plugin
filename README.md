# Nocturne for OmegaTube

An interface plugin with warm charcoal surfaces, larger rounded video cards, and an opaque sidebar. Requires OmegaTube with plugin SDK 1.0.

## Install or update

1. In OmegaTube, open **Settings → Interface → Add a plugin by its address**.
2. Paste the Nocturne 1.1.0 test build URL and choose **Install**. Reuse the same URL to update. OmegaTube replaces the existing Nocturne installation.

```text
https://raw.githubusercontent.com/paras-moharle/nocturne-omegatube-plugin/tv-test/plugin.zip
```

Published versions will be available under [Releases](https://github.com/paras-moharle/nocturne-omegatube-plugin/releases). Use the direct **plugin.zip** asset URL in the same menu.

Select **Omega** in Interface to switch back, or choose **Remove** to uninstall Nocturne.

Home opens on the video shelves. Select a card to play it. OmegaTube 1.7.1 only enables automatic previews in layouts with a hero backdrop.

## Build and verify

Use Python 3.14 in a virtual environment.

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
./make-zip.sh
python tools/validate_plugin.py --zip plugin.zip
sha256sum -c plugin.zip.sha256
```

Read the [test checklist](docs/TESTING.md), [design notes](docs/DESIGN.md), and [SDK audit](docs/SDK-AUDIT.md). The artwork and configuration are [MIT licensed](LICENSE). OmegaTube and Catppuccin Latte were technical references.
