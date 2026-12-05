# Nocturne design

Nocturne is built for remote-controlled viewing on a large screen. Video artwork carries the color. Graphite surfaces and restrained blue-gray details let the active title and the remote focus lead.

## Palette and surfaces

| Role | Color | Use |
|---|---|---|
| Midnight graphite | `#0A0C12` | Page and hero/shelf scrims |
| Blue-gray page | `#10151E` | Feed background after the hero |
| Smoked panel | `#161C28F4` | Dense Settings and Account forms |
| Focused card body | `#344259` | Classic card information on focus |
| Primary text | `#F5F7FC` | Titles, labels and focus text |
| Secondary text | `#C0CADB` | Metadata and secondary labels |
| Muted text | `#A9B6CC` | Lower-priority hints without gray-on-gray loss |
| Steel blue | `#586CA0` | Progress, filled native keyboard focus, account step badges and LIVE |
| Silver blue | `#D2DEFF` | Card keyline with a dark inner separation |
| Rail accent | `#BECFFF` | Underline where exposed by the overlay renderer |

The native host uses one accent for white-on-color buttons as well as colored icons and progress. A pale global accent made key labels and badges low contrast. Nocturne uses a mid-tone accent for those fills and reserves silver for the independent keyline, rim and rail underline. The resting panel edges are roughly 1 px. Focused settings pills use a 2 px edge and an elevated fill so focus reads through both color and outline. The four panel/pill surfaces are high-opacity smoked glass with pre-rendered corners. Title overlays are near opaque to protect text on daylight artwork. Borders and text do not depend on a glow.

The app's typeface stays native. Base sizes are 36 for headings, 25 for body and 20 for small text. The featured title is 60 px in an 898 px measure. Metadata remains on its separate native line.

## Layout decisions at 1920×1080

| State | Geometry and visual behavior |
|---|---|
| Home hero | The full-screen artwork remains visible across the right side. The horizontal scrim holds beneath the entire title block and eases out beyond it. The second scrim protects the lower metadata and row without a visible panel seam. Content begins at x=144 and the title area's y is approximately 352–502, with metadata ending at y=572. The first shelf label starts at y=588. |
| Featured focus | Thumbnail band starts at y=652. Its 364×204 cards reach about 388×217 at focus. The 34 px gap leaves 22 px beside a focused card, before decorative shadow. Four complete card positions and the start of the fifth fit on screen. The rightmost cards meet a soft screen-edge fade. |
| Later shelves | 342×192 thumbnails with 44 px native metadata area, 32 px gaps and 1.055× focus. The list moves up under the rail and uses the graphite-blue field. A shadow and focused title differentiate the current card when the hero goes away. |
| Native collection grids | Four columns use boxed info, 108 px of title/metadata area and 1.05× focus. History and Subscriptions keep their native grid. Individual channel and playlist grids use their host positions. |
| Overlay rail | The host folds to a compact icon-and-label chip while content has focus. Open width is 362 px, shifted 12 px, with a 196 px fade tail. Eight custom outline icons are drawn at 96×96, tinted and shown by the host at its native sizes. Expanded focus uses the brighter silver-edged pill. |

Geometry was explored with the host equations. The proposed first row around y=670 with thumbnails wider than 400 px reduced useful density and left less bottom breathing room. A compact row near y=500 let more content intrude into the hero. The chosen y=588 balances the title area, four complete artwork positions and a shallow next-row peek. The static model includes a center-pivot focus expansion and the native strip offsets. No on-device clipping, animation, or safe-area conclusion was drawn from the formulas.

## Screen-by-screen implications

| Screen | Applied Nocturne treatment and host boundary |
|---|---|
| Home and pinned topics | The shared native hero/shelves and flat-feed grid take theme colors, assets and widths. Muted previews still require the app setting and a playable item. |
| Search | Native TV keyboard and horizontal classic results row. Filled blue key focus meets white-label contrast. Keyboard layout, typeahead, scroll and remote focus order belong to OmegaTube. |
| Subscriptions and History | Dark classic cards in native grids. Core signed-out, empty and account requirements stay in place. |
| Playlists and YouTube Music feed | Shared native shelf geometry where the feed supplies shelves. An individual playlist or channel view uses classic cards and host heading placements. |
| Channels | Classic cards and palette. Accent can color the native Subscribe control. Layout and state continue through the host. |
| Settings | The four image surfaces give the host glass variants smoke density and consistent focus borders. Header, available settings, footer and large remote focus targets remain native. |
| Account and dialogs | Account uses the theme panels and native sign-in/selection. Dialogs with host glass support use the dark panel/pills. Other native controls inherit the applicable palette. |
| Player and watch surfaces | Omega stays in charge of controls and captions. Nocturne contributes the steel-blue accent and the native path where suggestions use classic cards. |

## Asset and performance budget

The runtime uses 23 static RGBA PNGs. Axis scrims are only 12 px thick in the other dimension. A fixed Bayer pattern disperses adjacent alpha quantization levels. Shadows and rounded coverage are baked offline with Pillow. Nine-patch strips preserve corners while keeping textures small, and the small outline is instantiated by the host only when needed. The total source RGBA footprint is 0.94 MiB if every PNG is expanded once. This is an estimate from image dimensions, excluding renderer duplication, textures, and artwork. On-device frame time, texture allocations and gradient banding are unmeasured.

Use [TESTING.md](TESTING.md) for on-device checks. No visual previews were produced at the user's request.
