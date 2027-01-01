# structura-render

Turn Minecraft builds into pictures, floor plans and 3D models with Python.

| Lighthouse | Marmalade the cat | Sky mill |
|:---:|:---:|:---:|
| ![Lighthouse with a sailboat by the pier](https://raw.githubusercontent.com/kirimba1024/structura-render/main/docs/screenshots/lighthouse.png) | ![Ginger cat with a bell in a flower meadow](https://raw.githubusercontent.com/kirimba1024/structura-render/main/docs/screenshots/cat.png) | ![Windmill on a floating island with a waterfall](https://raw.githubusercontent.com/kirimba1024/structura-render/main/docs/screenshots/mill.png) |

## Make your first picture

All three builds come with the package. Try the cat first.

```bash
python -m pip install structura-render
structura-render examples demo --showcase
structura-render iso demo/cat.nbt demo/cat.png --transparent
```

Or use Python. Pass a file path or a [Core](https://github.com/kirimba1024/structura-core) `Structure`.

```python
from structura_render import render

image = render("demo/cat.nbt", "demo/cat.png", transparent=True)
```

You get a Pillow image. Leave out the second path to keep it in memory.

## With or without Minecraft

| Coloured blocks · `no_textures=True` | Local Java textures · automatic |
|:---:|:---:|
| ![The demo house in flat colours](https://raw.githubusercontent.com/kirimba1024/structura-render/main/docs/screenshots/iso-blocks.png) | ![The same house with stairs, leaves, glass and water](https://raw.githubusercontent.com/kirimba1024/structura-render/main/docs/screenshots/iso-textures.png) |

Previews run on the CPU. If Render can't find a Java 1.21.1 client, it warns and uses coloured blocks.
For the gallery look, set `STRUCTURA_MINECRAFT_ASSETS` to your client `.jar` or `assets/minecraft` folder.
Game assets stay on your machine.

## Turn the lighthouse

| `rotation=1` | `rotation=2` | `rotation=3` |
|:---:|:---:|:---:|
| ![The sailboat on the left](https://raw.githubusercontent.com/kirimba1024/structura-render/main/docs/screenshots/coast-1.png) | ![The rocky back of the island](https://raw.githubusercontent.com/kirimba1024/structura-render/main/docs/screenshots/coast-2.png) | ![The pier in front](https://raw.githubusercontent.com/kirimba1024/structura-render/main/docs/screenshots/coast-3.png) |

```python
from structura_render import render

for turn in range(4):
    render("demo/lighthouse.nbt", f"demo/view-{turn}.png", rotation=turn, transparent=True)
```

## Outputs

| Result | Python | Install |
|---|---|---|
| PNG or WebP | `render(src, "view.png")` | Base |
| A floor plan | `render_svg(src, "floor.svg", depth=(1, 4))` | Base |
| One view or a sheet | `render_projection(src, "top.png")` or `render_projections(src, "views.png")` | Base |
| MagicaVoxel | `export_structure(src, "build.vox")` | Base |
| A perspective view | `render_hero(src, "view.png")` | `[hero]` |
| GLB or glTF | `export_structure(src, "build.glb")` | `[gltf]` |
| USDZ or USD | `export_structure(src, "build.usdz")` | `[usdz]` |
| OBJ or STL | `export_structure(src, "build.obj")` or `"build.stl"` | `[obj]` or `[stl]` |

Import each function from `structura_render`. To make a textured GLB with your Java assets, install the glTF extra.

```bash
python -m pip install "structura-render[gltf]"
structura-render glb demo/mill.nbt demo/mill.glb
```

Open `.nbt`, `.snbt`, `.litematic`, `.schem` or `.schematic` files. Old schematics with entities need `[legacy]`.
Bedrock `.mcstructure` needs `[bedrock]`. Run `structura-render doctor` to check your setup.

[Python and CLI guide](https://github.com/kirimba1024/structura-render/blob/main/docs/guide.md) · [Formats and limits](https://github.com/kirimba1024/structura-render/blob/main/docs/formats.md) · [Block coverage](https://github.com/kirimba1024/structura-render/blob/main/docs/block-render-audit-26.2.md) · [Changelog](https://github.com/kirimba1024/structura-render/blob/main/CHANGELOG.md)
