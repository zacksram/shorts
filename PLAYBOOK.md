# Daily Short playbook
One original vertical Short per day (1080x1920, 30 fps, 25-40 s). The owner likes the look of `obby/`.

## Pick the idea
Read `log.json`. Alternate: every other video is the robot obby; the ones between rotate marble race, side-view vehicle physics, destruction test. Never reuse an idea. Change voice, palette, camera angle, level layout and opening line each time.
Ideas - obby: friction fades each level; you get heavier each level; outrun sound then light; wind gets stronger; bounce pads of different materials; lava rises; tiny vs giant robot. Marble: 8 planets race downhill; solid vs hollow; heavy vs light. Vehicle: speed needed to clear each gap; bridge weight limits; braking distance on ice. Destruction: one ball on wood, ice, steel; drop height doubles.

## Content rules
- Audience is kids (the channel is Made for Kids): friendly, nothing scary, violent or gross; never ask for personal details, and no "comment below" (comments are off).
- Original only: no Roblox/Minecraft/other game characters, names, logos, music or footage. The robot is our own.
- Physics must be right: simulate it with real formulas and calculate every spoken number.
- Layout: two-line headline on top, game in the middle, 3-word captions about y=1395, fact strip about y=1500 at the left. Keep the right edge and bottom 300 px clear of text.
- Hook in the first 2 seconds; the ending should lead back into the opening line.

## Build
1. `pip install --break-system-packages kokoro-onnx soundfile cairocffi`; fetch `kokoro-v1.0.fp16.onnx` and `voices-v1.0.bin` from github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/ into `tts/` as `model.onnx` and `voices.bin` (never commit them).
2. Copy `obby/` to a working folder outside the repo. `voice.py` writes voice.wav + tl.json; `gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC -o r.so r.c -lm`; `python3 game.py s 0.9 5.6 ...` makes stills; `python3 game.py render` makes the video (about 5 min). Write a new scene script for other styles; r.c draws any boxes, and cairo suits 2D.
3. Look at stills from every scene before the full render: nothing cut off, overlapping or hidden.
4. `music.py SECONDS SEED music.wav`, new seed daily, mixed about 15 dB under the narration.
5. Final file: H.264, crf 20, under 40 MB, about -14 LUFS.

## Publish
1. Save as `videos/DATE-slug.mp4`, add a log.json entry with uploaded false, commit, push to main. Check the raw.githubusercontent.com link returns 200.
2. Zapier YouTube `upload_video`: title at most 100 characters including hashtags, made_for_kids true, category 20 (Gaming), notify_subscribers false, language en, `video` = the raw link.
3. Privacy is private unless `AUTOPUBLISH` in this repo contains `yes`. Only the owner changes that file.
4. One upload per day at most. On a 429, wait and retry once; any unclear error: do not retry, since it may have uploaded. Then set uploaded true with the video ID, commit and push.
