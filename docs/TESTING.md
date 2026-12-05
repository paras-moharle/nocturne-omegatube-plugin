# Verification

Nocturne targets OmegaTube SDK 1.0. The desktop harness compiles the original installer and parser from OmegaTube 1.7.1 at `f71845e8c8e63416900cfc0684ebc3ea4b526f27`. It checks staging, checksums, extraction, activation, replacement and removal through a local transport seam. The Python tests cover package structure, reproducibility, contrast, image masks and focus geometry.

```bash
git clone https://github.com/IIyn/omegatube.git /tmp/nocturne-omegatube-host
git -C /tmp/nocturne-omegatube-host checkout --detach f71845e8c8e63416900cfc0684ebc3ea4b526f27
dotnet run --project tools/host-check -p:OmegaTubeRoot=/tmp/nocturne-omegatube-host -- \
  "$PWD/plugin.zip" /tmp/nocturne-omegatube-host
```

## On-device checklist

The 1.1.0 layout is awaiting on-device verification. Install or update from the [README](../README.md).

1. Open Home and check that three large cards fit across the first shelf. Check long titles, rounded corners and clear focus.
2. Open the sidebar over bright thumbnails and scroll through its entries. Check that artwork stays behind the drawer and that the focused label is legible.
3. Open Search, History, Subscriptions, Settings and Account. Check navigation in both directions.
4. Play a video by selecting its card. Return to the feed and check that focus returns to the correct item.
5. Restart OmegaTube and verify the plugin stays selected. Use **Omega** under **Settings → Interface** to restore the original interface.
