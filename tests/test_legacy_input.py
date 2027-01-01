from pathlib import Path

import pytest
from amulet_nbt import ByteArrayTag, CompoundTag, IntTag, ListTag, ShortTag
from structura_core import Structure, convert_structure, export_litematic, parse_state
from structura_core.nbt_io import write_root

from structura_render import export_structure, render_isometric, render_projection, render_projections, render_svg
from structura_render.__main__ import main
from structura_render.legacy_input import load_structure


def variants():
    return Structure.from_root(CompoundTag({
        "DataVersion": IntTag(3955), "size": ListTag([IntTag(1)] * 3),
        "palettes": ListTag([ListTag([parse_state(name)]) for name in ("minecraft:stone", "minecraft:dirt")]),
        "blocks": ListTag([CompoundTag({"pos": ListTag([IntTag(0)] * 3), "state": IntTag(0)})]),
    }))


def test_sponge_v1_needs_an_explicit_source_version_even_with_legacy_installed(tmp_path, capsys):
    src, output = tmp_path / "v1.schem", tmp_path / "model.vox"
    root = CompoundTag({
        "Version": IntTag(1), "Width": ShortTag(1), "Height": ShortTag(1), "Length": ShortTag(1),
        "Palette": CompoundTag({"minecraft:stone": IntTag(0)}), "BlockData": ByteArrayTag([0]),
    })
    write_root(root, src)
    output.write_bytes(b"previous")
    with pytest.raises(ValueError, match="source_data_version"):
        export_structure(src, output)
    with pytest.raises(SystemExit):
        main(["vox", str(src), str(output)])
    assert "--source-data-version" in capsys.readouterr().err
    assert output.read_bytes() == b"previous"
    main(["vox", str(src), str(output), "--source-data-version", "1343"])
    assert output.read_bytes().startswith(b"VOX ")
    assert load_structure(src, source_data_version=1343).data_version == 1343
    assert render_projection(src, source_data_version=1343).size == (16, 16)


@pytest.mark.parametrize("suffix", ["nbt", "snbt"])
def test_every_base_renderer_uses_the_selected_palette(tmp_path, suffix):
    path = convert_structure(variants(), tmp_path / f"source.{suffix}")
    before = path.read_bytes()
    for operation in (render_projection, render_projections, render_svg, render_isometric):
        kwargs = {"no_textures": True, "window": 32} if operation == render_isometric else {}
        first = operation(path, palette_index=0, **kwargs)
        second = operation(path, palette_index=1, **kwargs)
        assert first != second
    main(["vox", str(path), str(tmp_path / "selected.vox"), "--palette", "1"])
    default = export_structure(path, tmp_path / "default.vox")
    assert default.read_bytes() != (tmp_path / "selected.vox").read_bytes()
    assert path.read_bytes() == before
    with pytest.raises(ValueError, match="palette"):
        render_svg(path, palette_index=2)
    with pytest.raises(ValueError, match="max_nbt_bytes"):
        render_projection(path, max_nbt_bytes=1)


def test_region_applies_to_images_models_and_cli(tmp_path):
    source = export_litematic(variants(), tmp_path / "main.litematic", name="Main")
    image = render_projection(source, region="Main")
    assert image.size == (16, 16)
    assert "svg" in render_svg(source, region="Main")
    assert export_structure(source, tmp_path / "model.vox", region="Main").exists()
    with pytest.raises(ValueError, match="unknown Litematic"):
        render_projections(source, region="missing")
    with pytest.raises(ValueError, match="file inputs"):
        render_projection(variants(), palette_index=0)
    before = Path(source).read_bytes()
    main(["svg", str(source), str(tmp_path / "image.svg"), "--region", "Main"])
    assert Path(source).read_bytes() == before
