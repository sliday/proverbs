# How to prepare one country (`<c>` = two-letter code)

A country is one huge painting: a stage without people, then proverbs acted out word for word, painted crop by crop by Nano Banana 3.
Look at `countries/pl/` for a complete example. Write only in `countries/<c>/`, `ref/<c>/`, `gen/<c>/`. Do not edit `src/`.

1. `ref/<c>/*.jpg`: 2 public-domain paintings (painter died before 1950) of that country's own tradition, width 1000+, from Wikimedia Commons
   (`curl -A "image-research/1.0"`, `Special:FilePath/<name>?width=2560`). Village, market or peasant scenes. Look at them.
2. `stage.txt`: prompt for the empty stage. Copy the structure of `countries/pl/stage.txt`: high bird's-eye view, horizon in the top seventh, 4:3,
   much empty ground, many roofs, windows, porches, water. Buildings, plants, light, soil and PAINTING STYLE must be unmistakably that country.
   Name the painters of the tradition. Say what it must not look like. No people, no text, nothing modern.
   Run `source ~/.api_keys; .venv/bin/python src/stage.py <c> 2`. View both JPG previews. Copy the better one to `gen/<c>/stage.png`. One more run at most.
3. `terrain.json`: polygons in fractions (x right, y down) of the chosen stage, later ones paint over earlier ones; everything else is ground.
   `f` far fields and hills, `k` sky, `w` water and banks, `r` roofs, walls and porches.
4. `pool.txt`: 130 or more lines `kind | proverb | visual | meaning`. Kinds: g ground (about 95), r (12), w (12), f (10), k (5).
   - proverb: a REAL, well-known proverb or idiom of that country, in its own language, correct spelling and accents. Nothing invented, nothing translated from English. No duplicates. Nothing that insults a people, a religion or a group.
   - visual: English, one sentence, literal, concrete, funny, readable without words. Say what the key objects are and where. No blood, no nudity, no sexual content, no text in the picture, nobody real. Never write the proverb's name in it.
   - meaning: that country's language, at most 12 plain words.
   - no ` | ` inside a field.
5. `meanings.txt`: lines `proverb | meaning`, made from pool.txt (`awk -F' \\| ' '!/^#/{print $2" | "$4}'`).
6. `prompt.txt`: copy `countries/pl/prompt.txt`, change only place, tradition, painters and the Style line (clothes of that country). Keep {where} {n} {items} {pct}.
7. `ref.jpg`: about 1900 px wide, 1-2 crops of faces and clothes from your references.
8. `site.json`: copy `countries/en/site.json`, translate every string in that language (keep {i} {n} {{count}}), set lang, name (country in its own language), order. title = "<Country> Proverbs" in that language.
