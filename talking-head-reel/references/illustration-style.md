# Illustration style (for concept beats)

Use this when no real proof, person, logo or literal photo fits a line, for example "map every topic back to one of four things".

- Flat fills only. No outlines, gradients, shadows or 3D.
- 12 px white gaps between touching shapes.
- Palette: blue #3A44A6, gold #EFA03A, green #3F967A, teal #5FB9BE, red #E2452F, orange #EE7F33, warm grey card #ECE8E1, ink #1C1C1D.
- Labels in Inter Tight, tracked -4.5%, sentence case, one or two words. No all-caps eyebrow labels, and no small label sitting above a bigger headline.
- Call-outs: a solid ink dot on the shape, a dotted leader line, then the label.
- The picture carries the point; a cold viewer should get it without the voiceover.
- A recurring diagram (for example a funnel) keeps the same geometry and colours every time it appears.

scripts/reelkit.py has primitives for this: funnel(), card(), callout(), t(), dot(), leader(), and svg_frame() to render an SVG body into a finished frame with the print filter. Change the palette constants at the top of the file to match your own brand.
