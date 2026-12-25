# EpicRig v2: art direction

Decided on 2026-12-23. Ideas were studied; no code, text, logo, picture or font was taken from any site.

## What we studied (VERIFIED = measured in a browser on that day, INFERRED = our reading)

| Site | What makes it feel premium | Adopt | Adapt | Skip |
|---|---|---|---|---|
| Epic Games Store | VERIFIED: near-black page, one blue button colour, art does the talking, 80 px sticky bar, moves of 0.125 to 0.3 s, one curve `cubic-bezier(0.16, 1, 0.3, 1)`, 0.9 MB | short moves, one curve, cover art first | list beside a large feature becomes list to detail | carousels that move by themselves |
| Cyberpunk 2077 site | VERIFIED: black with one loud colour, technical display face, cut corners, video, 4 fixed layers, 1.0 MB before any choice. INFERRED: the loud flat colour is the brand | one loud colour, cut corners, bands | HUD frames become our panels | autoplay video, yellow, its lettering |
| VALORANT | VERIFIED: very tall condensed titles, light and dark bands in turn, sticky titles, 2 videos. INFERRED: scale contrast does the work | giant type against small labels, sticky titles | bands become our ticker and story | light bands, video |
| Razer laptops | VERIFIED: 12,000 px page, 3 videos, thin 40 px titles, 1.5 MB. INFERRED: product light on black sells the metal | rim light on dark metal | the lit product is our FPS number | page length, weight |

None of the four pages drew with WebGL (VERIFIED: no canvas). A light 3D object is therefore our own signature, not a copy.

## Palette

Accent test on our four surfaces: magenta `#FF3DA5` 6.1 to 5.0, violet `#9D5CFF` 5.1 to 4.2 (fails 4.5), cyan `#19E3FF` 12.8 to 10.4.
**Magenta wins:** it passes AA, it is far from amber, and blue already belongs to the big stores. Violet is only light and depth, never text.

| Role | Value |
|---|---|
| Night, haze, panel, raised | `#0B0616` `#140B26` `#1C1033` `#281745` |
| Accent, its hot core | `#FF3DA5` `#FFD3EA` |
| Text, quiet text | `#F1ECFF` `#B3A8CF` |
| Warning only | `#FFB454` |

## Type
Changa 700 (titles, numbers): square, technical, drawn for Latin and Arabic together. IBM Plex Sans Arabic 400 and 600 (reading).
Both SIL Open Font License; trimmed copies are renamed "EpicRig HUD" and "EpicRig Text".

## Layout
12 columns, 8 px steps, 14 px smallest text. Panels lose two opposite corners; the cut mirrors in Arabic.
Depth from back to front: night gradient, city, haze, panels, number, pointer light. Grain and scan lines lie over all at low strength.

## Motion rules
1. Every move answers a question: where am I, what changed, what can I press, how large is it.
2. Three lengths: 160 ms (press, hover), 420 ms (enter, open), 1100 ms (count, gauge). One curve: `cubic-bezier(.2, .8, .2, 1)`.
3. Groups follow each other by 60 ms, eight at most.
4. Only `transform`, `opacity` and the gauge stroke move.
5. Three modes: **full**; **light** (still pictures, short fades; a button in the header); **none** (the system asks for reduced motion).
6. Nothing is hidden when a script fails.

## 3D plan
The object is the number. Ten digits drawn by us, extruded and bevelled; dark metal, a neon channel, a mirror image below.
It starts at 30 (our "playable" line) and counts to the middle estimate; the range is always written beside it. When data is too thin the neon flickers.
Loaded after the page is usable. Pictures of the same digits replace it without WebGL, on weak devices, in light mode and with reduced motion.

## Performance budget
| What | Limit |
|---|---|
| Script needed for the first use | 45 KB compressed |
| Style | 15 KB compressed |
| 3D, loaded later | 180 KB compressed |
| Largest paint, slow phone | 2.5 s |
| Layout shift | 0.1 |
| 3D | stops off screen; lowers its resolution, then gives way to the picture when frames are slow |
