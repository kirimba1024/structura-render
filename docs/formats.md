# Format recipes

[Output table](https://github.com/kirimba1024/structura-render#outputs)
· [Rendering guide](guide.md)

## Isometric PNG

Run the commands in a fresh directory. The house works with plain colours.
The other four commands use the Java 1.21.1 client for the README textures.

```bash
structura-render examples demo --showcase
structura-render iso demo/demo.nbt demo/blocks.png --window 536 --transparent --no-textures
structura-render iso demo/demo.nbt demo/textures.png --window 536 --transparent --strict
structura-render iso demo/cat.nbt demo/cat.png --window 536 --transparent
structura-render iso demo/mill.nbt demo/mill.png --window 536 --transparent
structura-render iso demo/lighthouse.nbt demo/lighthouse.png --window 536 --transparent
```

Set `--rotation 1`, `2` or `3` for a different angle. In Python, `render` and
`render_isometric` are the same function.

## Choose an input

| File | CLI | Python |
|---|---|---|
| Java NBT or SNBT, second palette | `--palette 1` | `palette_index=1` |
| Litematica v5–7, one region | `--region Main` | `region="Main"` |
| Sponge v1 with a known Java version | `--source-data-version 1631` | `source_data_version=1631` |

Use the actual source version for Sponge v1. To see available palettes and regions,
run `structura-convert input.nbt --info` or use `structura_core.inspect_structure`.

## SVG plans and sections

```bash
structura-render svg house.nbt floor.svg --view top --depth 1 4 --title 'Ground floor'
structura-render svg house.nbt section.svg --view north --depth 4 5 --ground-y 1
```

`render_svg(source, output=None, view="top", depth=(1, 4), title="Ground floor")`
returns SVG text and optionally writes atomically. Visibility, colours,
coordinates and half-open depth ranges match PNG projections. One coordinate
unit is one block; adjacent equal colours merge into rectangles without an
embedded raster image. Titles remain text.

`ProjectionOverlays` gives each mask a named group, translucent fill and vector
outline; ground level is a dashed path. Masks are supplied by the caller.
SVG supports vector plans/annotations, not textured 3D rendering. Complex
plans can exceed PNG size: `max_elements=100_000` and `max_pixels=16_000_000`
bound output. The element limit counts the complete document, including the
root, title and description. Failures preserve an existing file.

## USD scenes

```bash
pip install 'structura-render[usdz]'
structura-render usd house.nbt house.usdc
structura-render usda house.nbt house.usda
```

Python: `export_structure("house.nbt", "house.usdc", strict=True)`.
USD/USDA/USDC/USDZ share scene building, materials, camera and geometry. USDA is
text; USDC/default USD are binary. Scenes are centred, Y-up, one metre per
block. Plain USD uses [adjacent texture resources](guide.md#3d-export-and-portability);
USDZ is a single file.

## MagicaVoxel VOX

```bash
structura-render vox house.nbt house.vox
```

Base-package export writes one coloured voxel per visible block using
projection family colours. It embeds no textures, Minecraft states or NBT.
Non-cube/unknown shapes become cubes, transparency becomes opaque and ordinary
entities are omitted. `RenderWarning` reports approximations; `--strict`
rejects them. At most 255 colours fit. Reduction weights colours by occupied
cell counts and reports a warning.

Sparse models are split into chunks of at most 256 cells per axis, positioned
by scene-graph transforms. No full bounding volume is allocated. Minecraft
`(x, y, z)` maps to VOX `(x, size_z - 1 - z, y)` (Z-up). `max_blocks` bounds
authored cells; mesh/atlas limits do not apply.

## Lossless WebP

```python
from structura_render import render_projection

image = render_projection("house.nbt", view="top", depth=(1, 4))
image.save("floor.webp", lossless=True, method=6)
```

Needs only Pillow with WebP support. Direct `image.save()` has Pillow's normal
write semantics; CLI `.webp` output is atomic with default encoding settings.
Lossless WebP is not always smaller than PNG; compare for your content.

## SNBT, Sponge v1 and Bedrock input

Use `--palette 1` to pick the second palette in a Java NBT or SNBT file.
For Sponge v1 without a DataVersion, supply the source game version directly.
For example, `structura-render iso old.schem old.png --source-data-version 1343`
uses 1343 as the source DataVersion. Missing versions produce an error.

Bedrock input requires `[bedrock]` and defaults to a Java 1.21.0 target. To
select another supported target, use `structura_core.load_structure` with
`target_version`. For strict input conversion, see
[rendering notices](guide.md#notices-fidelity-and-limits); for losses and version
rules, see the [core contract](https://github.com/kirimba1024/structura-core/blob/main/docs/formats.md).
Native Bedrock copying needs no translation extra.
