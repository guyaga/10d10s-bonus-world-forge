# Field demo (free)

A four-beat Particle Field story for an invented notes app. No keys and no assets: the field forms a knot because there is no GLB.

```bash
python scripts/build_world.py --story examples/field-demo/story.json --out field-demo-site
python scripts/check.py --site field-demo-site --serve        # open the printed address
python scripts/posters.py --site field-demo-site --story examples/field-demo/story.json   # stills, then build again
```
