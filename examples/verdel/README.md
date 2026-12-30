# Verdel: the showcase (Splat Flight + product model)

An invented product, made to show the skill: a stoneware planter with a water reservoir. The reader walks down the aisle of a
Victorian greenhouse, looks up at the glass roof ("the water was already there"), and finds the planter standing on the tiles.
The world dims around it, two callouts point at the water window and the brass foot, and the camera pulls back for the action.

Total generation cost (December 2026): $0.81 (product photo $0.014, product model $0.30, splat world $0.50).

## Remake it

```bash
S=~/.claude/skills/10d10s-bonus-world-forge/scripts
python $S/new_story.py --engine splat --name verdel                    # starter = this story.json
cp $S/../examples/verdel/story.json verdel/story.json

# product photo (any image skill works; this is the prompt used)
#   "Product photo of an invented self-watering ceramic planter named Verdel: a smooth matte sage-green stoneware pot, softly
#    rounded cylinder, with a thin brass ring around the base and a small round glass water window on the front showing water
#    level, a small fern growing in it. Centered, whole object visible, three-quarter view slightly from above, plain light grey
#    seamless studio background, soft even light, no text, no logo."   -> verdel/raw/product.png

python $S/make_model.py --image verdel/raw/product.png --out verdel/assets --name product --yes
python $S/make_world.py --out verdel/assets --name world --yes --prompt "Inside an old Victorian glass greenhouse at golden morning light: a long central aisle of weathered terracotta tiles, tall ferns, monstera and hanging vines on iron benches on both sides, glass roof with white-painted iron ribs, soft mist in the air, warm sun shafts, a small round wooden table at the far end of the aisle."
python $S/splat_web.py --in verdel/assets/world.sog --out verdel/assets
python $S/build_world.py --story verdel/story.json --out verdel/site
python $S/posters.py --site verdel/site --story verdel/story.json && python $S/build_world.py --story verdel/story.json --out verdel/site
python $S/check.py --site verdel/site --out verdel/check --lighthouse
```

A new world is a new place: the generator makes a different greenhouse each time, so check the cameras with
`posters.py --probe --sheet` and move the product to the floor height `splat_web.py` prints.
