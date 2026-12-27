# Bricks

The banner and the contact scene on the profile page. A README cannot run scripts, so every scene is a real 3D scene rendered ahead of time and saved as a looping AVIF.

| File | What it does |
| --- | --- |
| `engine.js` | Offline renderer on three.js. Each frame averages many renders with a different moment, lens position and light direction, which gives motion blur, depth of field and soft shadows. |
| `hero.js` | The banner: the drawing of Yuki as 26,000 bricks at their own depth, scattered into a white cat and built again. |
| `cat.js` | The white cat, from signed distances. |
| `contact.js` | The contact scene: Yuki, the cat and a letter. |
| `prep_hero.py` | Makes most of `data/`: depth, what each brick belongs to, and closed eyes. |
| `render.cjs`, `encode.cjs`, `build.cjs` | Film a scene in Chrome, encode it over GitHub's page colour, or do everything. |

```sh
npm install --no-save three@0.186 playwright-core
node build.cjs work            # everything, into assets/readme/bricks
node build.cjs work contact    # one scene
node render.cjs contact --stills=0,3.5 --out=test   # single frames while working on one
```

Yuki's outfit in `data/` comes from the [niansia.github.io](https://github.com/niansia/niansia.github.io) repository.
