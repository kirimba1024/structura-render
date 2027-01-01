# Try a build

Run these commands in the folder with `demo.nbt`. The house includes a sign,
a chest, stairs, windows, water and trees. Both commands work without game files.

```sh
structura-render iso demo.nbt house.png --no-textures
structura-render svg demo.nbt floor.svg --depth 1 4
```

## Gallery

`structura-render examples demo --showcase` also puts these three Java 1.21.1
builds in `demo`. Use your Java client for textures. To use plain colours,
add `--no-textures`.

```sh
structura-render iso cat.nbt cat.png --transparent
structura-render iso lighthouse.nbt coast.png --transparent --rotation 1
structura-render iso mill.nbt mill.png --transparent
```

## Catalogs

`--showcase` includes two catalogs for checking block and entity support.
Use Java 26.2 assets for these files.

- `blocks.nbt` covers 1,195 non-air block IDs and selected stair and slab shapes.
- `entities.nbt` includes all 162 entity IDs handled by the renderer, including
  legacy aliases and invisible markers. These are static test cases.
- `coverage.json` gives counts, dimensions and file hashes for the catalogs and house.

Use a client jar for the painting registry. No client textures or models are bundled.
The copy command leaves any changed files alone.
