# Tidra (test story)

The manifests from the member test of World Forge (29.12.2026). Tidra is an invented brand.
Brief: a smart reusable bottle whose lid ring glows when you forget to drink. For long desk days.
Feeling: calm, cared for. Action: join the first batch. English, 6 beats, 2 directions (B, "Blue hour", chosen).

Files, in the order the flow uses them:
1. `directions_frames.json` + `directions.json`: two key frames and the directions board (step 3).
2. `visuals.json`: the beat pictures, with the chosen key frame as a shared reference (step 4).
3. `splits.json`: the one layer split (the problem beat).
4. `story.json`: the build (step 5). The clip `turn2.mp4` was made with:
   `python scripts/animate.py --image assets/turn_off.png --end assets/turn.png --prompt "..." --duration 5 --model seedance-2.6 --name turn2 --out clips`

Pictures and clips are not in the repo; run the manifests to make your own.
