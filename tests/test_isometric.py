import numpy as np
import pytest
from PIL import Image
from structura_core import Structure

from structura_render import AssetContext, RenderWarning, TextureBank, render_isometric
from structura_render.__main__ import main
from structura_render.examples import copy_examples
from structura_render.geometry import ALPHA_MODES, SceneGeometry, TexturedMesh
from structura_render.isometric import _rasterize


def plane(color, offset=0, mode="OPAQUE"):
    points = np.array([[0, 0, 0], [0, 0, 1], [1, 0, 1], [1, 0, 0]], dtype=float) + offset
    return TexturedMesh(
        points, np.arange(4).reshape(1, 4), np.array([[0, 0], [0, 1], [1, 1], [1, 0]]),
        np.array([ALPHA_MODES.index(mode)]), np.full((1, 1, 4), color, np.uint8),
    )


def test_public_render_is_discoverable_and_works_in_memory(tmp_path):
    import structura_render
    from structura_render import render

    source, _ = copy_examples(tmp_path)
    assert set(structura_render.__all__) <= set(dir(structura_render))
    assert render is render_isometric
    first = render(source, window=72, no_textures=True)
    output = tmp_path / "preview.png"
    second = render(Structure(source), output, window=72, no_textures=True)
    assert isinstance(first, Image.Image) and first.size == (72, 72)
    with Image.open(output) as saved:
        assert first == second
        np.testing.assert_array_equal(np.asarray(first), np.asarray(saved))


def test_depth_cutout_transparency_and_shared_edges():
    red = plane((255, 0, 0, 255))
    hidden = plane((0, 255, 0, 255), -2)
    cutout = plane((0, 255, 0, 0), 1, "MASK")
    blue = plane((0, 0, 255, 128), 2, "BLEND")
    for meshes in ([red, hidden, cutout, blue], [blue, cutout, hidden, red]):
        result = _rasterize(SceneGeometry(meshes, []), 65, 0, True)
        assert result.getpixel((32, 32)) == (127, 0, 128, 255)
        assert result.getpixel((0, 0)) == (0, 0, 0, 0)
        assert set(result.getdata()) == {(127, 0, 128, 255), (0, 0, 0, 0)}


def test_cpu_preview_needs_no_assets_and_matches_cli(tmp_path, monkeypatch):
    source, _ = copy_examples(tmp_path)
    monkeypatch.setenv("STRUCTURA_MINECRAFT_ASSETS", str(tmp_path / "absent"))
    output = tmp_path / "house.png"
    main(["iso", str(source), str(output), "--no-textures", "--transparent", "--window", "80"])
    with Image.open(output) as image:
        expected = render_isometric(Structure(source), window=80, transparent=True, no_textures=True)
        assert image.size == (80, 80) and image.mode == "RGBA"
        np.testing.assert_array_equal(np.asarray(image), np.asarray(expected))
        assert image.getextrema()[3] == (0, 255)
    rotations = {render_isometric(source, window=48, no_textures=True, rotation=i).tobytes() for i in range(4)}
    assert len(rotations) == 4


def test_missing_assets_or_empty_geometry_preserve_previous_result(tmp_path):
    path, _ = copy_examples(tmp_path)
    bank = TextureBank(AssetContext(tmp_path))
    output = tmp_path / "old.png"
    output.write_bytes(b"keep")
    with pytest.raises(ValueError, match="Minecraft assets"):
        render_isometric(path, output, texture_bank=bank, strict=True)
    with pytest.warns(RenderWarning, match="coloured"):
        fallback = render_isometric(path, window=32, texture_bank=bank)
    assert fallback == render_isometric(path, window=32, no_textures=True)
    source = Structure(path)
    source.present.clear()
    source.block_nbt.clear()
    with pytest.raises(ValueError, match="no visible geometry"):
        render_isometric(source, output, no_textures=True)
    assert output.read_bytes() == b"keep"


@pytest.mark.parametrize("options", [{"window": True}, {"rotation": -1}, {"rotation": 4}, {"max_pixels": 10}])
def test_bad_options_are_rejected_before_reading(options):
    with pytest.raises(ValueError):
        render_isometric("missing.nbt", **options)
