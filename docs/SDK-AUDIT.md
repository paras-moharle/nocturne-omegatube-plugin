# OmegaTube SDK audit

Nocturne targets the implemented SDK 1.0 in OmegaTube 1.7.1. The audit pins the host to [f71845e8c8e63416900cfc0684ebc3ea4b526f27](https://github.com/IIyn/omegatube/tree/f71845e8c8e63416900cfc0684ebc3ea4b526f27) and the reference theme to [0a833217206f84f0fe65f35685deaa35794ab713](https://github.com/IIyn/catppuccin-latte-omegatube-plugin/tree/0a833217206f84f0fe65f35685deaa35794ab713). Both working trees remained untouched. The [complete SDK document](https://github.com/IIyn/omegatube/blob/f71845e8c8e63416900cfc0684ebc3ea4b526f27/docs/plugins.md) includes proposals alongside shipped behavior. The tables below follow the loader and renderers.

## Manifest, assets, and package lifecycle

| Setting | Parser and runtime behavior |
|---|---|
| `id` | Required, up to 100 characters, two to seven dot-separated segments. First segment is lowercase alphanumeric, later ones also accept underscore and hyphen. Host reserves `omega`. The id names the install directory and replacement target. |
| `name`, `author`, `description` | Name is required after localization and trimming. Author and description default empty. String limits are 40, 40, and 300 characters, clipped with an ellipsis. Plain values are literal. An `@key` resolves by exact app language, then `en`, then the key itself. `strings.json` holds language → object → string. OmegaTube UI labels stay native. |
| `version` | Required. Host accepts one to four numeric components with 1–6 digits each and an optional single hyphen or plus suffix of 1–20 ASCII letters, digits, dots, or hyphens. Nocturne narrows this to three numeric components and requires a matching release tag. |
| `sdk` | Required `major.minor` with 1–3 digits each. Host major equals 1 and supported minor is 0 at this pin. Incompatible versions cannot be installed or loaded. |
| `homepage`, `update` | Optional HTTPS strings, fewer than 500 characters, with no space, newline, or double quote. An installed non-official plugin gets a manual Update action if URL is set. Official updates use the index's versioned URL and verified SHA-256. Nocturne sets the repository homepage and omits the update URL pending a release endpoint. |
| `preview` | Optional relative package JPG/JPEG/PNG/WebP resolved and stored in `PluginInfo.Preview`. Settings at this pin does not consume it. The index preparation tool can copy an author preview into the site's assets. Nocturne has no preview field. |
| Images | Asset path must resolve inside the package and exist. Bare built-in resource names match lowercase letters, digits, underscore and dot, 1–64 characters, when allowed. Manifest preview and rail icon overrides require package files. Image paths are capped at 200 characters. `null` or `false` disables an image only at call sites marked optional. |
| ZIP and JSON | 20 MiB download and extracted limits, 1,000 ZIP entries, up to six folder levels, 200-character paths, per-segment limit 64. A root manifest wins. Otherwise the extractor can choose a single top folder containing a manifest. It skips file paths rejected by the path and extension rules and records a warning. It retains JSON, PNG, JPG, JPEG, WebP, JS, TXT and MD. JSON per file is capped at 1 MiB, with a 128-level recursion guard. |
| Activation | Stage download, optionally verify an expected hash, run manifest/spec parsing, prompt if unofficial, then move the directory into place and record the source/hash. Startup and unreadable plugin checks revert to Omega. Download uses HTTPS or HTTP to a permitted numeric private IPv4 address. |
| Validation | Bad manifest or incompatible SDK rejects installation. Optional files with bad JSON or recognized fields of the wrong type fall back and can warn. Out-of-range numerical fields clamp and warn. Unknown keys are ignored. The Nocturne verifier rejects unknown runtime keys and extraneous files to catch misspellings before install. |

[Manifest, JSON reads and typed validators](https://github.com/IIyn/omegatube/blob/f71845e8c8e63416900cfc0684ebc3ea4b526f27/app/OmegaTube/Plugins/PluginPackage.cs#L25-L324) · [Extractor, installation and official index](https://github.com/IIyn/omegatube/blob/f71845e8c8e63416900cfc0684ebc3ea4b526f27/app/OmegaTube/Plugins/PluginStore.cs) · [Native download](https://github.com/IIyn/omegatube/blob/f71845e8c8e63416900cfc0684ebc3ea4b526f27/core/src/core.cpp#L1081-L1121)

## Theme tokens

All colors accept `#RRGGBB` or `#RRGGBBAA`. The parser also resolves token references when reading `theme.colors`, in its own fixed token iteration order, from the current theme at that moment. A forward reference can therefore read a built-in default. Nocturne uses hex literals for the palette and references finalized tokens from other specs. Integer geometry clamps, then rounds. Float geometry clamps without rounding.

| Tokens | Built-in defaults in listed order | Use |
|---|---|---|
| `background`, `pageTint` | `#000000`, `#0F121C` | General background, page behind later hero shelves |
| `surface`, `surfaceHigh`, `surfaceFocused` | `#262626`, `#3A3A3A`, `#3A3A3A` | Native fills, alternate elevated surface and focus |
| `cardInfo`, `cardInfoFocused`, `cardTextFocused` | `#1F1F1F`, `#E3E3E3`, `#2A2A2A` | Classic card bar at rest/focus, focused title |
| `accent` | `#E52D27` | Progress, focus, selected native controls, LIVE backgrounds, section headings, and player accent |
| `text`, `textDim`, `textMuted` | `#F1F1F1`, `#AAAAAA`, `#6F6F6F` | Primary type, supporting text, secondary hints |
| `scrim` | black at 65% opacity | Modal dimming |
| `panel`, `panelLine` | `#181818`, `#2C2C2C` | Native panels and separators |
| `success` | `#2BA640` | Positive status |
| `glassButton`, `glassPanel`, `glassHigh` | RGBA floats `(.24,.24,.24,.6)`, `(.10,.11,.14,.34)`, `(1,1,1,.16)` | Fallback and translucent native primitive fills |
| `icon`, `iconDim`, `iconFocused`, `textFocusedDim` | white, 67% gray, 16% gray, 33% gray | Default icon tint, receding icon, focused icon, focused supporting text |

| Fields | Defaults and accepted range | Uses |
|---|---|---|
| `type.title`, `type.body`, `type.small` | 34 / 24 / 19. Ranges 16–80 / 14–60 / 12–48. | Base sizes with native screen-specific offsets. Hero title has its own size. No font family setting. |
| `radius.card`, `radius.panel` | 14 / 20, each 0–60 | Classic thumbnail joins and native rounded panels where used. Custom raster corners use their own geometry. |
| `surfaces.panel`, `panelLit`, `pill`, `pillLit` | Each omitted by default. Each is an object with `image`. If `panel` is provided, all three companions must resolve or the set is disabled. | Panel switches Settings, Account and eligible dialogs to glass. Settings toggles rest/lit aspects and the overlay rail uses `pillLit`. Buttons use `pill` / `pillLit` where the native widget supports image surfaces. |

The loader resolves image files and hands them to NUI through `ImageView.ResourceUrl`. It has no private nine-patch raster parser. Nocturne follows the native `.9.png` convention used by host assets and Latte. Each raster has a transparent one-pixel frame with opaque black stretch marks on top/left and content-padding marks on bottom/right. Nocturne verifies one contiguous interval per border and transparent corners. These checks cover marker structure. Native raster decoding requires device testing.

[Theme defaults and tokens](https://github.com/IIyn/omegatube/blob/f71845e8c8e63416900cfc0684ebc3ea4b526f27/app/OmegaTube/Ui/ThemeSpec.cs) · [Surface rendering](https://github.com/IIyn/omegatube/blob/f71845e8c8e63416900cfc0684ebc3ea4b526f27/app/OmegaTube/Ui/Widgets.cs#L130-L165)

## Card styles

Names allow 1–32 ASCII letters, digits, hyphens or underscores. Up to 16 looks including the three built-ins. The loader starts from native `classic`, `glass`, or `featured`. Replacing a built-in name starts from that built-in by default. New names start from classic unless `base` names another built-in. The loader never inherits another plugin-defined look, even one above it in the file. Unknown `base` values silently fall back to classic.

| Fields | Default, limit, and use |
|---|---|
| `info` | `box` for classic, `overlay` for glass, `none` for featured. Box adds two native title lines and metadata beneath the image. Overlay puts one focused title line over the picture, with native marquee for long text and metadata below. None has no title of its own. Duration/LIVE and watched-progress UI are native in all three. |
| `focusScale`, `mask` | 1.10, allowed 1.00–1.20. Native center-pivot scaling. Default mask `round_mask` is an alpha asset stretched with the image. Classic overlaps the mask and info box at the seam. |
| `shadow`, `shadowMargin`, `shadowDrop` | No shadow for classic. Glass/featured default to `card_shadow9.9`. Margin 36, range 0–100. Drop 10, range 0–50. The shadow view is the thumbnail plus twice the margin per dimension, moved down by the drop. |
| `outline` | Unset in classic. Glass/featured default `card_ring9.9`. A nine-patch created lazily around the thumbnail on focus and drawn over its other layers. |
| `preview` | True only for glass by default. Native card animation applies to the overlay look when enabled by the app and user settings. Featured still cards can coexist with an independently enabled hero video. |
| `boxHeight`, `boxColor`, `boxFocusedColor`, `textFocusedColor` | Height default 104, range 60–200. Colors default to theme `cardInfo`, `cardInfoFocused`, `cardTextFocused`. Null means fallback to the theme. This is a native info panel with a fixed thumbnail join and metadata offsets. |
| `overlayPanel`, `overlayTextColor` | Default `card_info9.9` and theme text. The native title surface is 54 px tall and inset 8 px on the thumbnail. 44 px is reserved below the thumbnail for metadata. |

The source chooses thumbnail fetch resolution and data-saving behavior. Card specs do not expose bitmap URLs, native title formatting, badge colors as standalone settings, or a progress layout API.

[Parser and built-in styles](https://github.com/IIyn/omegatube/blob/f71845e8c8e63416900cfc0684ebc3ea4b526f27/app/OmegaTube/Plugins/PluginPackage.cs#L369-L411) · [Card renderer](https://github.com/IIyn/omegatube/blob/f71845e8c8e63416900cfc0684ebc3ea4b526f27/app/OmegaTube/Ui/Card.cs)

## Rail

| Fields | Default and behavior |
|---|---|
| `mode` | `drawer` by default, or `overlay`. Native drawer widens while focused. Overlay folds to the current-section pill, then expands over content. |
| `width`, `openWidth`, `shift` | 110 (60–300), 330 (width–700), 0 in drawer / 25 in overlay (0–100). Shift is applied by overlay; width participates in surrounding content geometry even when overlay is folded. |
| `panelColor`, `panelOpenColor`, `currentColor`, `focusedColor`, `focusedTextColor` | Drawer only. Defaults are theme background, surface, surfaceHigh, accent, and the native foreground/tint respectively. Explicit focused text color tints both text and icon. |
| `fade`, `fadeTail`, `chip` | Overlay only. Defaults are `nav_fade`, 150 (0–600 px), `glass_dark9.9`. The expanded fade covers shift + open width + tail. The folded pill automatically sizes to the native label. |
| `idleOpacity`, `openOpacity`, `underlineColor` | Overlay only. 0.25 and 0.70 (0–1), underline uses theme accent unless overridden. Current item stays at full opacity. The collapsed host actually hides the item list, so further changes to `idleOpacity` have no visible resting effect in this release. |
| `iconSuffix`, `icons` | Normally unset and empty. Suffix matches underscore followed by 1–20 lowercase letters/digits/underscores. Each icon key uses the same name rules as card look keys. The installed package image is first choice. Then matching host suffix if present, then stock icon. Only keys used by a native section/dynamic menu render. Built-in keys are `home`, `search`, `subscriptions`, `history`, `music`, `playlist_play`, `set_account`, `settings`. Additional documented menu keys include `gaming`, `trending`, `news`, `sports`, `live`, and `kids`. The avatar fallback is host-owned and does not use these overrides. |

[Rail parser](https://github.com/IIyn/omegatube/blob/f71845e8c8e63416900cfc0684ebc3ea4b526f27/app/OmegaTube/Plugins/PluginPackage.cs#L413-L460) · [Rail renderer](https://github.com/IIyn/omegatube/blob/f71845e8c8e63416900cfc0684ebc3ea4b526f27/app/OmegaTube/Ui/Rail.cs)

## Home and feeds

| Fields | Default and accepted range | Runtime |
|---|---|---|
| `feeds`, `header` | `auto`, true. Layout is `auto` or `rows`. | Auto preserves native shelf feeds (Home, Playlists and YouTube Music) and grids for flat Home sections (Subscriptions, History and pinned search topics). Rows converts flat sections to shelves. The standalone embedded Search screen is independently native and has a horizontal classic results row. Setting `header` to false hides the global section heading. Individual shelf headings remain native. |
| `rows.top`, `underRail`, `inset` | 90 (0–900), false, 30 (0–300) | List y, whether its x origin is the screen edge or beside the rail, focused strip's inset |
| `rows.card`, `cardWidth`, `cardGap`, `rowHeight` | classic, 352 (160–900), 30 (0–120), 470 (100–1000) | Later shelf style and spacing. Native thumbnail height uses integer `width × 9 / 16`. |
| `rows.firstCard`, `firstCardWidth`, `firstCardGap`, `firstRowHeight`, `firstRowTop` | No dedicated style by default. If selected, omitted width/gap/height use normal row values and the same limits. First-row offset 0 (0–900). | Optional featured style. `firstRowTop` adds to `rows.top` while hero's first row is focused. A titled shelf puts thumbnails 64 px below the row top. |
| `rows.flatFeatured`, `gridColumns`, `gridCardWidth`, `gridGap`, `gridRowHeight`, `gridTitledRowHeight` | 10 (0–50), 5 (1–10), 330 (120–900), 30 (0–120), 300 and 360 (100–1000 each) | Flat rows grouping and geometry for grid-shaped shelves. No effect on native flat `FeedGrid` columns, which are fixed at four. Nocturne keeps these defaults. |
| `grid.top`, `grid.left` | 110 (0–1000), -1 (-1–600) | Flat Home grid placement. -1 anchors x after the rail. Does not control layout of hosted Search, channel, or individual playlist grids. |
| `hero.leftScrim`, `bottomScrim`, `titleWidth`, `titleSize`, `videoPreview` | Hero absent by default. For a hero object, default images `hero_left` / `hero_bottom`, width 768 (200–1800), size 59 (20–120), video true. | Scrim images stretched to 1920×1080, on top of the still or muted video. Native title at most two lines, followed by details. User preview and data settings take precedence. In the pinned host, first-focus hero display also checks an eligible item on non-embedded flat sections, so native grid styling does not imply no hero in every state. |
| `tintBelowFirstRow`, `fades.left`, `right`, `bottom` | False, unset images | Later hero-row background can use `pageTint`. Fades overlay the rows only while the hero shows. Native placements are 90×620 at (0,460), 260×620 at (1660,460), and 1920×180 at (0,900). |

[Defaults](https://github.com/IIyn/omegatube/blob/f71845e8c8e63416900cfc0684ebc3ea4b526f27/app/OmegaTube/Ui/HomeSpec.cs) · [Feed selection and fades](https://github.com/IIyn/omegatube/blob/f71845e8c8e63416900cfc0684ebc3ea4b526f27/app/OmegaTube/Ui/HomeScreen.cs) · [Hero geometry and preview lifecycle](https://github.com/IIyn/omegatube/blob/f71845e8c8e63416900cfc0684ebc3ea4b526f27/app/OmegaTube/Ui/Hero.cs)

## Planned SDK features and host limits

- `player.json` has no reader. The native suggestions row uses `FeedRow` and its classic-card path. The player starts from Omega colors and receives the theme accent. Full control bar, caption styling, player layout, icons and per-widget parameters remain native.
- `lines` cards, plugin fonts, Jint handlers and script overrides are absent. The ZIP accepts JS as a file type, but neither loader nor renderer executes it. Font extensions are absent from the package allowlist.
- The address-by-phone QR setup and the planned desktop `tools/ui-preview` renderer are absent from this tree. The shipped source is a Tizen.NET target. Repository tests exercise native ELF/memfd loading and do not cover the interface plugin.
- Native renderer capabilities fix the view tree, portions of text positions/sizes, card count in grids, fade bounds, remote key mapping, player transitions, thumbnail requests and account sign-in. Real-time blur and extra layout modes would require host work.
- OmegaTube 1.7.1 only schedules moving thumbnail previews in later rows of a hero-enabled layout. The hero itself can play the focused item behind the first row. The SDK cannot move either preview mode into a hero-free feed.

[SDK roadmap](https://github.com/IIyn/omegatube/blob/f71845e8c8e63416900cfc0684ebc3ea4b526f27/docs/plugins.md#L313-L425) · [Actual player theme](https://github.com/IIyn/omegatube/blob/f71845e8c8e63416900cfc0684ebc3ea4b526f27/app/OmegaTube/Ui/Theme.cs#L15-L25)

## Latte reference inventory

All six JSON files were read. Its manifest localizes names/descriptions in five languages and supplies existing homepage/update URLs. The theme configures 23 color tokens and four image surfaces. Cards use classic, glass, featured and a larger `bubble` look. Its 1.15 bubble scale and all-feeds row conversion are deliberate Latte choices. The host interprets `base: "glass"` from the built-in glass, so Latte's featured/bubble declarations do not inherit the custom glass images. Its rail replaces only the subscriptions icon. Its Home and grid geometry, pale gradient treatment and pink focus informed which native controls to exercise. Nocturne's configuration, icons and asset generator were authored independently.

| Latte runtime art | Source dimensions |
|---|---|
| `card_info.9.png`, `card_mask.png`, `card_ring.9.png`, `card_shadow.9.png` | 50×50, 400×225, 66×66, 138×138 |
| `fade_bottom.png`, `fade_left.png`, `fade_right.png`, `hero_bottom.png`, `hero_left.png` | 16×320, 340×620, 260×620, 16×270, 480×16 |
| `icons/heart.png`, `menu_chip.9.png`, `menu_fade.png` | 96×96, 74×74, 320×32 |
| `panel.9.png`, `panel_lit.9.png`, `pill.9.png`, `pill_lit.9.png` | 74×74 each panel, 82×82 each pill |

All 16 Latte PNGs were opened and inspected for dimensions, alpha, and file sizes. The generator uses NumPy/Pillow for supersampled masks, deterministic noise, fades and stretch/padding marks and rsvg-convert for the SVG-to-PNG heart path. Its shell script zips the six root JSON files and `images/`. Its release workflow checks the version against the tag and uploads or replaces the plugin asset. Nocturne uses Pillow alone, a deterministic ZIP with runtime files and the MIT notice and an independently written verification/release workflow. Upstream references are [OmegaTube GPL-3.0](https://github.com/IIyn/omegatube/blob/f71845e8c8e63416900cfc0684ebc3ea4b526f27/LICENSE) and [Latte MIT](https://github.com/IIyn/catppuccin-latte-omegatube-plugin/blob/0a833217206f84f0fe65f35685deaa35794ab713/LICENSE). No upstream code or image files ship with Nocturne. The local host test compiles unmodified files from a separately supplied checkout and distributes no compiled host code.
