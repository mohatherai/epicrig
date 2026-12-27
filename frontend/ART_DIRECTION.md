# EpicRig: art direction

Decided on 2026-12-23, new look on 2026-12-26: gunmetal, orange and ice in place of violet and magenta, games and laptops as pictures. Ideas were studied; no code, text, logo, picture or font was taken from any site.

## What we studied (VERIFIED = measured in a browser on that day, INFERRED = our reading)

| Site | What makes it feel premium | Adopt | Adapt | Skip |
|---|---|---|---|---|
| Epic Games Store | VERIFIED: near-black page, one blue button colour, art does the talking, 80 px sticky bar, moves of 0.125 to 0.3 s, one curve `cubic-bezier(0.16, 1, 0.3, 1)`, 0.9 MB | short moves, one curve, cover art first | list beside a large feature becomes list to detail | carousels that move by themselves |
| Cyberpunk 2077 site | VERIFIED: black with one loud colour, technical display face, cut corners, video, 4 fixed layers, 1.0 MB before any choice. INFERRED: the loud flat colour is the brand | one loud colour, cut corners, bands | HUD frames become our panels | autoplay video, yellow, its lettering |
| VALORANT | VERIFIED: very tall condensed titles, light and dark bands in turn, sticky titles, 2 videos. INFERRED: scale contrast does the work | giant type against small labels, sticky titles | | light bands, video |
| Razer laptops | VERIFIED: 12,000 px page, 3 videos, thin 40 px titles, 1.5 MB. INFERRED: product light on black sells the metal | rim light on dark metal | the lit product is our FPS number | page length, weight |

Added on 2026-12-26 for the market (Steam, Razer, ROG and Back Market seen in a browser; the others from articles):

| Seen at | One idea taken |
|---|---|
| Steam | the game's picture first; more photos when the mouse moves over a card |
| Razer, ROG | one product under light, large, beside the title |
| [Back Market](https://help.backmarket.com/hc/articles/360026656634) | search at the top, the condition on every card |
| [Swappa](https://swappa.com/blog/?p=28732) | the price high on the card, parts easy to scan |
| [StockX](https://ixd.prattsi.org/2020/08/design-critique-stockx-website/) | one strong number per product |
| [Baymard](https://baymard.com/blog/product-listing-page-plp-ux) | few facts per card, filters that people use |

Our own: choose a game and every laptop answers with its FPS range.

None of the four pages drew with WebGL (VERIFIED: no canvas). A light 3D object is therefore our own signature, not a copy.

## Palette

Two colours with one job each: **orange is what you press, ice is performance.** The metal is grey-blue, never violet.

| Role | Value |
|---|---|
| Night, panel | `#0B0F13` `#161D24` |
| Press it | `#FF6B2C` |
| Performance (playable, smooth) | `#74D0FF` |
| Borderline, not playable | `#FFC857` `#FF8A80` |
| Titanium plate behind laptop photos | light grey; white photo paper melts into it |

All values are in `styles/tokens.css`. A verdict always has an icon and words too, never colour alone.

## Type
Changa 700 (titles, numbers): square, technical, drawn for Latin and Arabic together. IBM Plex Sans Arabic 400 and 600 (reading).
Both SIL Open Font License; trimmed copies are renamed "EpicRig HUD" and "EpicRig Text".

## Layout
12 columns, 8 px steps, 14 px smallest text. Panels lose one corner, at the bottom end; the cut mirrors in Arabic.
Depth from back to front: night, the picture of the chosen game (Check page), panels, number, pointer light. Fine grain at low strength.

## Motion rules
1. Every move answers a question: where am I, what changed, what can I press, how large is it.
2. Three lengths: 160 ms (press, hover), 420 ms (enter, open), 1100 ms (count, gauge). One curve: `cubic-bezier(.2, .8, .2, 1)`.
3. Groups follow each other by 60 ms, eight at most.
4. Only `transform`, `opacity` and the gauge stroke move.
5. Three modes: **full**; **light** (still pictures, short fades; a button in the header); **none** (the system asks for reduced motion).
6. Nothing is hidden when a script fails.
7. A press answers where it was pressed: light spreads from that point (`src/motion/press.ts`) and the part gives a little.
8. Windows grow from below and leave faster than they come. Pages change with a short fade; the header stays in place.
9. A step that takes something away (block, remove, take back, cancel) asks once, says what will happen, and starts on "Go back".

## Header
Clear at the top of a page. After 40 px it becomes a floating glass bar; it leaves on the way down and returns on the way up ([NN/g on sticky headers](https://www.nngroup.com/articles/sticky-headers/)).

## The hall
A dark metal hall behind every page (`src/scene/hall.ts`): light runs through its frames, dust hangs at three depths, the view follows the pointer and walks on with the scroll. One WebGL shader, no library.
It is background: dark on the side of the words, dimmer after the first screen and on the shop, seller and admin pages. About 30 pictures a second at 0.6 of the size; it lowers its detail, then stands still when a device is slow. One still picture in light and reduced motion; none when the browser saves data.
Sources: [Codrops on WebGL for designers](https://tympanus.net/codrops/2026/03/04/webgl-for-designers-creating-interactive-shader-driven-graphics-directly-in-the-browser/), [MDN on WebGL](https://developer.mozilla.org/en-US/docs/WebGL/WebGL_best_practices).

## Pictures
Games: Steam's pictures, loaded from Steam. Eleven games that are not on Steam have scenes drawn by us (`scripts/art.mjs`). Steam's pictures belong to Steam and the publishers: clear the rights before a commercial launch.
`public/assets/digits` and the icons are drawn from the same 3D digits and `favicon.svg`.

## Words
The range stands alone; no labels about confidence. "Wide range" is said when the two numbers lie too far apart for one verdict. How an answer was made is folded under "How we got this".

## 3D plan
The object is the number. Ten digits drawn by us, extruded and bevelled; dark metal, a neon channel, a mirror image below.
It starts at 30 (our "playable" line) and counts to the middle estimate; the range is always written beside it. The light in the digits takes the colour of the verdict.
Loaded after the page is usable. Pictures of the same digits replace it without WebGL, on weak devices, in light mode and with reduced motion.

## Performance budget
| What | Limit |
|---|---|
| Script needed for the first use | 45 KB compressed |
| Style | 17 KB compressed (15 before the third round) |
| 3D, loaded later | 180 KB compressed |
| Largest paint, slow phone | 2.5 s |
| Layout shift | 0.1 |
| 3D | stops off screen; lowers its resolution, then gives way to the picture when frames are slow |
