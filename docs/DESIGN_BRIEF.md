# EpicRig design brief: "The bench at night"

Status: design direction, INFERRED from general design knowledge. No specific site was surveyed or copied.

## The idea
A laptop on a dark workbench, lit only by its own screen. **Light means evidence.** Things we know glow; things we
do not know are drawn as dashed, unlit outlines. This makes the honest message ("we are not sure") part of the look.

## Ideas weighed, and what we keep

| Theme | Kept | Left out, and why |
|---|---|---|
| Type scale | One ratio (1.25) from 13 px to a hero that fits the window height; display face only for headings and big numbers | A third font; thin light weights (hard to read on cheap panels) |
| Spacing | 8 px steps; section rhythm 64 / 96 / 128 px; one 12-column grid | Full-bleed text; free-floating elements off the grid |
| Depth | Four layers: ground, glow, object, glass. Each has one shadow and one border recipe | Many drop shadows; blur on long lists (slow on weak GPUs) |
| Glass and light | Glass only on small floating panels; a light edge on top of surfaces; a soft light that follows the pointer on cards | Page-wide blur, noise videos |
| Micro-interactions | Press, hover and focus answer within 150 ms; range bars grow from the low end; copied links confirm in place | Bouncing, confetti, cursor replacement |
| Scroll choreography | One story: the machine turns as three steps light up. Other cards only rise once | Scroll-jacking. The object stays in place beside the steps, but the page always scrolls at the visitor's own speed |
| Loading | Skeletons with the final sizes, so nothing jumps; a plain sentence after 4 s | Spinners, fake progress |
| Empty states | Say what is missing and offer one next step | Jokes, illustrations with no action |
| Motion | Only transform and opacity; one curve; no sound | Autoplay media |
| Accessibility | Keyboard first, visible focus, 44 px targets, status never by colour alone, reduced motion gives a still page | Tooltips that only work with a mouse |

## Rules
1. **One accent**, lime `#C6F432`: the main action, the light, and "good". States also differ by fill, outline or dashes.
2. **Two fonts**: Anton (display), Inter (text). Arabic uses the device's own Arabic fonts, no tracking, right to left.
3. **A number is always a range.** The bar shows low, middle and high; the evidence line sits directly under it.
4. **Two kinds of answer never look alike.** FPS estimates get a lit range bar. Requirements checks get a checklist and
   the words "Requirements check, not an FPS prediction", and never a number of frames.
5. **Budget**: no library; 3D code under 8 KB compressed, loaded after the page; about 30 frames a second; one still
   picture if the machine cannot keep up, if WebGL is missing, or if reduced motion is on.
