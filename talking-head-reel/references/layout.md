# Layout spec

All numbers at 1080 x 1920. Double them for 2160 x 3840.

## Canvas
- White (#FFFFFF) everywhere that has no content.
- 60 fps, H.264 yuv420p, Rec.709 tags (`-color_primaries bt709 -color_trc bt709 -colorspace bt709`), AAC 256 kbps.

## Visual zone
- Box: x 180-900, y 120-920. Centre (540, 520).
- Images are scaled to fit the box (up to 1.5x for screenshots; photos are cropped to 4:5 at 600 x 750 if portrait-ish, otherwise fit to 660 wide).
- Screenshots are multiplied onto white, so white page backgrounds disappear and only the content shows.
- Every visual gets the same print filter: 1.1 px blur, red x0.972, green +3, blue x0.945, light grain on content only. Pure white stays pure white.

## Caption band
- y 950-1060, text centred on (540, 1005).
- Inter Tight Bold, 46 px, colour #111111, one line, about 700 px max width.
- No boxes, outlines, word highlights or animation.

## Presenter
- The source is a vertical 1080 x 1920 talking-head take. Background removed with Robust Video Matting, composited on white.
- Scaled to 670 x 1190 and placed with its top-left corner at (205, 840). The bottom about 110 px runs off the frame.
- The head top lands around y 1160, just below the captions. Hands raised high can overlap the caption band, which is fine.

## Opening
- Optional logo run: 14 logos of well-known companies in the same space, 0.2 s each, hard cuts, then the subject's logo lands and holds for about 0.6 s before the speaker names the subject. Don't include the subject in the 14.

## Why these choices
- Visual on top, face on the bottom: the viewer reads the proof while still seeing a person talk.
- The caption sits between the two, so the eye never has to jump to the very bottom of the screen where app UI covers text.
- One visual per 1-1.5 s keeps retention high, but only works if each one is readable instantly. A frame the viewer can't read in under a second is worse than no frame.
