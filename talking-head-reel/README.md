# talking-head-reel

A Claude skill that turns a raw talking-head video into a fast-cut vertical reel: a new full-frame visual every 1-1.5 seconds on top, black captions in the middle, and the presenter keyed in at the bottom.

The agent transcribes the video, cuts repeated takes and dead space, builds a storyboard where every cut lands on a spoken word, captures readable phone-width screenshots, removes the background and renders the final 1080 x 1920, 60 fps reel.

## Use it

Download [talking-head-reel.skill](talking-head-reel.skill) and add it as a skill in Claude, or copy this folder into your agent's skills folder. Then give your agent a raw video and ask it to make a reel in this format.

Start with [SKILL.md](SKILL.md). Setup commands are at the top. Layout numbers are in [references/layout.md](references/layout.md).
