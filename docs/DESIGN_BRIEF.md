# EpicRig design system

Approved on 2026-12-23. The style reference (cyberpunk.net) gave ideas for layout and rhythm only: a full-height opening, bold
colour fields, cut corners, a dark footer. No text, code, picture, logo or font was taken from it.

## Pages: one job each

| Page | Job |
|---|---|
| Check (`index.html`) | Pick a laptop and a game, read the answer, see every other game |
| Compare (`compare.html`) | Two laptops on one scale |
| Steam games (`games.html`) | Stated requirements only, never an FPS number |
| About (`about.html`) | How it works, what the verdicts mean, what the data cannot tell |
| Guide (`protocol.html`) | Measure FPS; linked from About and every footer |

## Rules

1. **Values live in `styles/tokens.css`.** No colour, size or timing anywhere else, except sizes that belong to one part.
2. **One accent**, lime `#C6F432`. Amber `#F2B53C` is for warnings only. Red and green verdicts were tested and rejected: too alike for
   colour-blind people (difference 5.3 where 8 is the target).
3. **An answer is never told by colour alone.** Each verdict has its own icon, words and fill.
4. **Two font families**, each with Latin and Arabic letters: Alexandria 700 (titles, main figure), IBM Plex Sans Arabic 400 and 600 (text).
   The files are cut-down copies, renamed "EpicRig Display" and "EpicRig Text" because the licence reserves the name "Plex".
5. **Smallest text 14 px.** Titles in sentence case, so English and Arabic have the same weight.
6. **8 px steps, 12 columns, square corners.** Buttons and cards lose one corner at the end of the line; it is mirrored in Arabic. The cut is
   part of the background, so focus rings are never clipped.
7. **A number is a range.** Most likely range first, then the full range, middle, confidence and samples. "Estimate, not measured" is next to it.
8. **A caution is written once.** Under the answer when it holds for the whole laptop, inside the row when it holds for one game.
9. **Motion is feedback only:** loading placeholders and the arrow of a row. Off with reduced motion.
10. **One bright field per page.**

## Contrast (computed, WCAG AA needs 4.5 for text and 3 for outlines)

| On | bg | surface-1 | surface-2 | surface-3 |
|---|---|---|---|---|
| text | 17.7 | 16.3 | 14.4 | 11.6 |
| muted | 8.9 | 8.2 | 7.2 | 5.8 |
| accent | 15.2 | 14.0 | 12.4 | 9.9 |
| warn | 10.6 | 9.8 | 8.7 | 6.9 |
| line-strong | 4.9 | 4.5 | 4.0 | 3.2 |

Dark text on lime 15.2, on light hover 16.6; white text on the hover of a plain button 7.3.

## Components

Button, field, searchable picker, card, badge, chip, range bar, facts, table, notes, explained word, message, placeholder. There are no
tabs or dialogs, because no page needs one.
