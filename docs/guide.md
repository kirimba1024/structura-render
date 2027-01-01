# Rendering guide

[Quick start and formats](https://github.com/kirimba1024/structura-render#readme)
· [SVG, USD, VOX, WebP and Bedrock recipes](formats.md)

## Images and sections

```python
from structura_core import load_structure
from structura_render import render_hero, render_projection, render_projections, render_svg

structure = load_structure("house.litematic", region="Main")
image = render_projection(structure, "top.png", view="top", scale=8, transparent=True)
render_projections(structure, "views.png", views=("top", "north"))
render_hero(structure, "house.png", transparent=True, orthographic=True)
render_svg(structure, "floor.svg", view="top", depth=(1, 4), title="Ground floor")
```

Image functions return Pillow images; `render_svg` returns text. Functions
accepting an output path write atomically. Calling Pillow's `image.save()`
directly uses its usual write semantics.

Projections show the nearest non-air block cell using family colours, without
textures or a graphics backend. `structure_void` is invisible. Ordinary
projections allocate by image area, without constructing a dense 3D volume.

`depth=(start, stop)` selects local coordinates including `start`, excluding
`stop`: Y for top/bottom, Z for north/south, X for west/east. A one-cell range
shows a layer. Bounds must lie inside the axis and `start < stop`. Opposite
views use the same range; image dimensions and alignment do not change.
On multi-axis sheets, the range applies separately to each selected view.

## Diagnostic overlays

```python
from structura_render import ProjectionOverlays

overlays = ProjectionOverlays(envelope=envelope_mask, cavern_aura=cavern_mask,
                              aura=aura_mask, ground_y=12)
render_projections(structure, "diagnostic.png", overlays=overlays)
```

`render_projection` and `render_svg` accept the same option. Masks are boolean
arrays matching the structure's local X/Y/Z size; inputs remain unchanged.
Envelope is purple with a contour, cavern aura translucent blue, aura cyan.
Side views show `ground_y` as a dashed line. Masks follow the selected depth;
computing them belongs to the caller's geometry layer.

CLI: `structura-render projections house.schem views.png --ground-y 12` or
`--overlays masks.npz`. Write the optional `envelope`, `aura`, `cavern_aura`
arrays with `numpy.savez_compressed`; object arrays and oversized archives
are rejected. All overlay fields are optional.

## Resources and caches

```python
from structura_render import AssetContext, TextureBank, export_structure

resources = AssetContext("/path/to/assets/minecraft")
bank = TextureBank(resources)
export_structure(structure, "house.glb", texture_bank=bank)
render_hero(structure, "house.png", texture_bank=bank)
```

A context owns JSON, texture, entity, item and font caches. Reuse it across
renders; use another context for another resource root. Independent renders
and nested calls keep resources separate. After changing files, call
`resources.clear()`; existing banks refresh too. Low-level helpers can use
`with resources.activate():`. Imports do not discover or extract assets.

Without a bank, `TextureBank()` resolves `STRUCTURA_MINECRAFT_ASSETS` (client
jar or extracted `assets/minecraft`), then a working-tree asset directory,
then a launcher-installed 1.21.1 client on macOS/Linux/Windows. Jars are cached
by path, size and modification time, and published only after extraction.
Resource-pack layering and arbitrary modded clients are outside the contract.
The supported asset layout is Minecraft 1.13+; end-to-end checks cover 1.21.1
and 26.2. Choose client resources matching your structure.

Textured exports fail when assets are missing. Diagnostic mesh exports can
request `allow_flat_fallback=True` / `--allow-flat-fallback`; hero images use
`no_textures=True` / `--no-textures`. Diagnostic hero images include flat entity
geometry as well as coloured block cubes; technical invisible blocks stay hidden.
If an individual special-block or entity texture is missing, its shape remains
visible with a solid colour. The missing-texture notice still fails strict mode.
Partly resolved JSON block models also retain missing-texture faces with flat
colours; if none of their textures resolve, the complete-block fallback applies.

## Isometric preview

`render(source)` is the short name for `render_isometric(source)`. Both accept
the same options, return a Pillow image and write a file only if you give an
output path. Use `render_svg` for a plan and `export_structure` for a 3D model.

```python
from structura_render import render_isometric

image = render_isometric("demo/demo.nbt", "house.png", window=536, transparent=True)
```

The base install uses NumPy and Pillow. `rotation` accepts 0 through 3,
starting at the southeast corner. The result is square and framed around
visible geometry. Use `no_textures=True` for coloured cubes. Auto-detection
falls back with a warning when client resources are absent. An invalid
explicit asset path is an error.

CPU rendering uses the same models, texture coordinates, ambient occlusion
and face shading as mesh construction. It tests opaque and cutout depth per
pixel, then draws transparent triangles back to front by centre depth.
Intersecting transparent faces can blend in the wrong order. Use small
regions for fast previews. The full bounding volume still matters.

Every image and model API accepts `region`, `palette_index`, `source_data_version`,
`max_blocks` and `max_nbt_bytes`. Selectors apply to file inputs. Pass a loaded
`Structure` to reuse a selection across several outputs.

## 3D export and portability

`export_structure` accepts a path or `Structure`, returns the absolute main
file `Path`, and selects the writer by `.glb`, `.gltf`, `.obj`, `.stl`, `.usd`,
`.usda`, `.usdc`, `.usdz` or `.vox`. VOX needs no texture bank. Other keywords:
`region`, `strict`, `allow_flat_fallback`, `max_blocks`, `max_voxels`,
`max_atlas_size`. Missing backends report the matching install command.

GLB, USDZ, STL and VOX are single files. glTF and plain USD use an adjacent
`.assets/` directory derived from the filename. OBJ also has an adjacent `.mtl`. Move these
together. Resource names are relative, ASCII-safe and content-derived. The
main file is published last; old resources remain because other models may
reference them. Non-ASCII, long and space-containing names gain a hash suffix.
A modified resource with a matching filename causes an error. A failed export
can leave unreferenced assets but preserves the main destination.

GLB and glTF retain the texture, normals and per-corner shading. USD uses
texture scale for uniform face lighting. Varying corner light produces a
warning or a strict error. OBJ readers differ on alpha and surface lighting.

## Notices, fidelity and limits

`RenderWarning` groups repeated mesh-render issues with capped examples:
missing textures/models, approximate entities, markers and omissions.
`strict=True` / `--strict` on isometric, hero and 3D exports rejects reported
approximations before writing. Reused banks retain notices. CLI warnings go
to stderr and successful paths to stdout. This checks known fallback paths,
not pixel-perfect fidelity or printability.

Bedrock and Alpha input can also emit `ConversionWarning`. All entry points
pass strictness to the input translator. For projections and SVG, strict
mode applies to translation only.
Java preview conversion retains bounds, authored air and entity payloads
without datapack cleanup. Litematic supports disjoint regions and signed
sizes. Overlaps require `--region`. Core can read Alpha block layouts
directly. Install `[legacy]` to translate Alpha
entities and block entities through Amulet.

Textured mesh outputs share `geometry.TexturedMesh` (NumPy points, quads, UVs,
alpha modes and RGBA atlas), built by `mesh.build_textured_geometry`.
`to_pyvista()` adapts it for hero rendering; `build_textured_meshes` retains
its existing PyVista interface. `mesh.build_scene_geometry(structure, bank)`
also includes flat surfaces and returns `SceneGeometry(meshes, flat_groups)`.
Pass `bank=None` for diagnostic geometry. Each `FlatMesh` has `color`, `points`
and `quads` fields and also unpacks as a three-item tuple. Geometry stays in
local structure coordinates; file exporters apply their centering separately.

For section rendering, `build_textured_geometry` and `flat_block_groups` accept
`emit_bounds=(lower, upper)` in local block coordinates, with an exclusive upper
bound. They emit only blocks whose origins fall inside that box while retaining
the complete input for neighbor checks. Supply a one-block halo around each
section for the current adjacency rules. Geometry belonging to those blocks may
extend outside the box; this is not triangle clipping. Ordinary entities are
built separately and are not filtered by this block emission boundary.
An optional boolean `emit_mask` with the voxel state's shape further restricts
emission by block origin. It combines with `emit_bounds` and leaves all neighbors
available for model connections and occlusion. Complementary masks can partition
the same scene into opaque and preview layers without changing block shapes.

Client blockstates, multipart models, parent models, rotations and UV locking
supply block geometry. Special blocks use textured models; entity rendering
is static. Animation, item predicates, glint, trims and arbitrary display
transforms are not evaluated. See [coverage](block-render-audit-26.2.md).

Atlases retain source texture pixels and crops with edge padding. Animated
block/item textures use the first frame specified by `.png.mcmeta`.
glTF requests nearest filtering; glTF/USD group alpha materials, and OBJ writes
an opacity map. STL removes duplicate triangles and welds vertices, but plants,
open planes and intersecting shapes may need repair/thickening for printing.

| Guard | Default | Override |
|---|---|---|
| Input / decompressed NBT bytes | 256 MiB each | `max_nbt_bytes` / `--max-nbt-bytes` |
| Authored Java cells or decoded region cells | 2,000,000 | `max_blocks` / `--max-blocks` on applicable loaders/CLI |
| Image pixels | 16,000,000 | `max_pixels` / `--max-pixels` |
| Mesh bounding-box cells | 16,000,000 | `max_voxels` / `--max-voxels` |
| Atlas side | 2048 pixels | `max_atlas_size` / `--max-atlas-size` |
| Texture decode | 16,000,000 pixels | fixed |

Raise guards only for trusted inputs; they do not bound total process memory.
Atlas overflow fails without downsampling; multi-page atlases are unsupported.
SVG/VOX have additional [format-specific limits](formats.md).

## Installation diagnostics

```bash
structura-render doctor
structura-render doctor --json
structura-render doctor --assets /path/to/client.jar --render-test
```

Ordinary diagnostics inspect package metadata, resource layout and cache
permissions without importing graphics backends, extracting jars or writing
caches. `dependencies_present` does not certify imports/version compatibility;
layout checks do not validate every resource. Client version comes from
`version.json` when available. SVG/VOX and Bedrock have no separate report entries.

`--render-test` creates an offscreen image in a child with a 30-second timeout;
failed explicit tests return exit code 1. Ordinary reports return 0 even if an
optional backend is absent. JSON includes `schema_version`, package versions,
resource/cache details, backend output status and the graphics test result.

## Compact examples and showcase

`structura-render examples ./examples` copies the authored Java 1.21.1 demo.
Add `--showcase` to get the cat, lighthouse and floating windmill from the gallery.
The same option includes two catalogs of 1,195 non-air block IDs and 162 entity
IDs. Use 26.2 resources for the catalogs. They include representative states,
technical blocks and invisible entities. See `coverage.json` for counts and hashes.

The six builds total less than 80 KiB compressed. Copying into a directory with
a modified example stops before writing. The package includes no game assets.

## Command compatibility

The unified CLI and `python -m structura_render` accept `projections`, `iso`, `png`,
`svg`, `glb`, `gltf`, `obj`, `stl`, `usd`, `usda`, `usdc`, `usdz`, `vox`, `doctor`
and `examples`. The existing dedicated render/export commands remain supported.
`--help` works without optional backends or game assets. For a temporary tool:

```bash
uvx --from 'structura-render[gltf]' structura-render glb house.litematic house.glb
```
