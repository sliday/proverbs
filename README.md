# Proverbs

How many can you name? One huge painting per country, in which people act out the proverbs of that country word for word, after the idea of Bruegel's *Netherlandish Proverbs* (1559). Tap a scene, type the saying, and an AI judge looks at the picture and tells you if you are right. Three guesses for each scene.

Play: https://sliday-proverbs.vercel.app

The paintings are made by an image model (Nano Banana 3 on Replicate). They are not historical works. A language model wrote the proverb lists from memory; nobody checked them against a dictionary, so corrections are welcome.

## How a painting is made

1. `src/stage.py` paints an empty 8K village in the painting tradition of the country, then scales it to 14016 × 10512.
2. `src/place.py` finds free ground, roof, water and sky for groups of one to six proverbs. Each group gets an overlapping crop.
3. `src/build.py` sends each crop to the model with a scale guide: grey dummies that show how tall an adult must be at that depth. Crops that do not touch run in parallel.
4. The merge step registers the answer to the painting (SIFT), matches the colour, keeps only the changed pixels, and blends them over a Laplacian pyramid. There is no grid and no seam.
5. `src/locate.py` asks a vision model to find and check each scene. What it does not find goes into the next layer. England has six layers.
6. `src/repair.py` mends one bad spot, for example a join in a house.
7. `src/tiles.py` cuts Deep Zoom tiles, scene pictures and the page.

Country data is in `countries/<code>/`. The large master files are not in this repo.

## Run it

```bash
cd site && npm install && cd ..
npm install
OPENROUTER_API_KEY=... node src/dev.mjs     # http://localhost:4180
npm run test:e2e                            # 8 tests, desktop and phone, no key needed
LIVE_JUDGE=1 npm run test:e2e               # also asks the real judge
```

`site/` deploys to Vercel. The judge (`site/api/judge.js`) uses `openrouter/auto` and reads `OPENROUTER_API` or `OPENROUTER_API_KEY`.

## Credits

Viewer: [OpenSeadragon](https://openseadragon.github.io) (BSD). Fonts: IM Fell DW Pica, Alegreya, Alegreya Sans (OFL).
