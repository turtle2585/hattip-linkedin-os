---
name: talking-head-reel
description: Turn a raw talking-head video into a fast-cut vertical reel - presenter keyed in at the bottom, a new full-frame visual every 1-1.5 s above, black captions in between. Use when someone hands over raw footage and wants it storyboarded, recut and rendered in this layout.
---

# Talking-head reel: raw video to storyboard to finished cut

The person gives you a raw talking-head recording (one take or several takes stitched together). You produce:

1. A clean recut: false starts and repeated takes removed, every pause trimmed.
2. A storyboard: one visual per beat, each cut landing on a specific spoken word.
3. A finished vertical reel in the layout below.

Work in this order. Show the storyboard and get a yes before rendering.

## Setup (once)

```
pip install faster-whisper onnxruntime playwright cairosvg numpy pillow opencv-python-headless
python3 -m playwright install chromium
curl -L -o rvm.onnx https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_mobilenetv3_fp32.onnx
```

You also need ffmpeg, and the Inter Tight font (Bold for captions; 500/700/800/900 in ~/.fonts as inter-tight-500.ttf etc. for reelkit.py), from the google/fonts GitHub repo, folder ofl/intertight. Copy the scripts folder into your working folder and run everything from there.

The whole run, in commands:

```
python3 transcribe.py raw.mp4                       # words.json, runs.json; read the printout
python3 edl.py --delete 20.69 39.08 --speed 1.07     # edl.json, newwords.json
#   ...write beats.json, make frames with reelkit.py...
python3 reelkit.py storyboard beats.json storyboard "Title"   # review page; get approval
python3 matte.py raw.mp4 --speed 1.07 --chunk 0      # repeat with --chunk 1, 2 ... until 'done'
python3 matte.py --join                              # presenter_white.mp4
python3 build.py cut raw.mp4                         # presenter_cut.mp4, voice.wav
python3 build.py timeline beats.json                 # visuals.txt
python3 build.py captions InterTight-Bold.ttf fixes.json   # caption PNGs
python3 build.py render reel.mp4 --music bed.mp3     # final 1080 x 1920, 60 fps
```

## The layout (never change it)

Canvas 1080 x 1920 (or 2160 x 3840 for 4K, every number doubled). White background.

| Zone | 1080 x 1920 | What goes there |
|---|---|---|
| Visual | x 180-900, y 120-920, centred on (540, 520) | One image per beat: screenshot, photo, logo or illustration |
| Caption band | y 950-1060, centred on y 1005 | Black (#111) Inter Tight Bold, 46 px, one line, centred |
| Presenter | scaled to 670 x 1190, top-left at (205, 840) | Background removed, composited on white, bottom runs off the frame |

Nothing in the visual may enter the caption band. No zooms, pans, transitions, borders, shadows, drop-in animations or title cards. Hard cuts only. Export 60 fps, H.264, SDR (Rec.709), AAC audio.

Full spec and the reasons behind each number: references/layout.md.

## Step 1: Transcribe with word timings

Run scripts/transcribe.py on the raw video (faster-whisper, small.en, word timestamps). It writes words.json and runs.json (speech runs from the audio level, which are more accurate than Whisper's word edges).

Read the transcript yourself, line by line, against what the person meant to say. Whisper often drops one copy of a repeated phrase, so also look at runs.json: two short runs a fraction of a second apart before the same words usually mean a false start.

## Step 2: Recut (scripts/edl.py)

- List every false start and repeated take by the start time of its speech run. Keep the last clean take of each line. Typical ones: "and, and yes...", "Enter, enter the...", "we have to, we have to make sure", "every, every week".
- Trim every gap between kept speech runs to about 0.1 s (0.04 s pad before a run, 0.07 s after). The viewer should never see the presenter waiting, looking off at a script, or breathing in silence.
- Start on the first spoken word. No lead-in.
- Optional speed-up: 1.07x with pitch kept (video setpts, audio atempo applied once to the whole joined track, never per segment, or the audio drifts out of sync).
- If the opening needs a beat of silence (for example, the subject's logo should land and hold before their name is said), stretch a short idle clip of the presenter rather than inventing a pause in the audio.

The script prints the new length and writes edl.json plus a word map from raw times to new times.

## Step 3: Storyboard (one visual per 3-5 words)

Build beats.json, one entry per beat in spoken order. The storyboard and the render both read this one file:

```json
[{"n": "001", "section": "Hook", "line": "Watch me cook", "visual": "frames/001.png", "at": 0.0,
  "kind": "Logo", "desc": "Cursor logo", "source": "https://cursor.com", "status": "ready"},
 {"n": "016", "section": "Hook", "line": "Bret Taylor from Sierra.", "trigger": "Bret", "raw": 3.57,
  "visual": "frames/016.png", "kind": "Photo", "desc": "Bret headshot", "source": "https://...", "status": "ready"}]
```

- `trigger` is the word the cut lands on; `raw` is roughly when it's said in the raw video (from transcribe.py), so the right occurrence is found.
- `at` is a fixed output time instead of a word, for the opening logo run (0.0, 0.2, 0.4 ...).
- `visual` is a finished 2160 x 3840 frame (made with reelkit.py), or null with `status: "needed"` and a `desc` of what to get.

Rules:

- A new visual every 1-1.5 s. A list cuts once per item.
- Every beat is tied to the words actually spoken, not to a script. If the speaker skipped a scripted line, drop its visuals. If the speaker added a line, give it a visual.
- Cut 30 ms before the word starts. For words inside a merged speech run, check the run start; Whisper's first word is often early.
- One idea per frame. No collages, grids or split screens. Reuse an image only as a deliberate callback.
- Never a beat that is just the presenter with nothing above.

Choose each visual in this order:

1. Real proof: the actual headline, stat, page or post being talked about.
2. The named person or company: official photo or logo.
3. A concept or process: a simple flat illustration (see references/illustration-style.md).
4. A physical scene: one stock photo that matches the words literally.

Never fake a screenshot, dashboard, transcript or quote. Blur names and faces of private people in screenshots (commenters, reaction lists). Don't blur stock models or a company's own published photos.

## Step 4: Make every screenshot readable (scripts/capture.py)

The bar: a stranger scrolling on a phone reads it in under a second.

- Capture pages in a headless browser at phone width (260-390 CSS px) and 3-4x pixel density. Narrower width means bigger text.
- Crop to the one element that matters: the headline, the stat, or the single key sentence. For a sentence inside a paragraph, highlight it in yellow and crop to it plus one line of context, cutting on whole lines.
- Headline text should come out at least as tall as the captions (about 45 px cap height at 1080 wide). If it doesn't, crop tighter or capture narrower.
- Reflow, never retype: if a line is too long, cut the real word images and stack them.
- If a site shows a bot check or login wall, don't get around it. Use another outlet that reports the same fact, or ask the person to screenshot it.
- Place every image with scripts/reelkit.py place_print (screenshots, logos) or place_photo (photos). Both centre it in the visual zone and apply the house print filter.

## Step 5: Show the storyboard

Run `python3 scripts/reelkit.py storyboard beats.json storyboard "Title"`. It renders each beat as a phone-shaped frame (visual, caption, grey presenter silhouette) on one HTML page grouped by section. Publish or send it, and wait for approval or notes. Fix notes frame by frame.

## Step 6: Remove the background (scripts/matte.py)

Robust Video Matting (rvm_mobilenetv3 ONNX, downsample 0.25) composites the presenter onto pure white, frame by frame, keeping the recurrent state between frames. About 0.07 s per 1080p frame on 4 CPU cores. If your shell has a time limit per call, run it in chunks (the script takes a chunk index and warms up on 30 frames before each chunk).

## Step 7: Captions (scripts/captions.py)

Built from the new word timings, not from a separate subtitle file.

- One line, up to about 700 px wide at 46 px. Break at sentence ends, at commas once the line is long enough, and wherever the speaker pauses.
- Fix proper nouns and handles: subreddits as r/Name, product names, people's names spelled correctly, acronyms in caps.
- Add back words Whisper dropped, and remove words from takes that were cut.
- Each caption shows from its first word until the next caption starts, at most 1 s after its last word.

Put the corrections in fixes.json and check the printed caption list line by line:

```json
{"words": {"brett": "Bret", "coos": "COOs"},
 "phrases": [["r slash customer success,", "r/CustomerSuccess,"], ["tech founders LinkedIn", "tech founder's LinkedIn"]]}
```

## Step 8: Render (scripts/render.sh)

ffmpeg concat of the beat images (with durations), overlay the matted presenter at (205, 840), overlay the caption PNGs, mux the audio. Render in chunks of about 60 s if your shell has a time limit, then join with `-c copy`.

Then check it yourself before sending: grab stills at the middle of 15-20 beats and confirm the visual is right for the words under it, nothing is clipped, and text is readable at phone size. Say plainly what you checked and what you could not (for example, lip sync needs a human to watch with sound).

## Lessons from real review notes

Read references/review-lessons.md before the first render. Every item there came from a person's notes on an earlier cut.
