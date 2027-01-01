import pytest

from structura_render.textures import TextureBank, _tint, texture_bank_or_exit


def test_cherry_leaves_keep_their_petals_and_oak_gets_a_tint(monkeypatch):
    from PIL import Image
    from structura_render.block_colours import block_color
    from structura_render.textures import FOLIAGE_TINT, tint_for

    bank = TextureBank()
    petal = (239, 167, 205, 173)
    monkeypatch.setattr(bank, "_read", lambda stem: Image.new("RGBA", (1, 1), petal))
    for name in ("minecraft:cherry_leaves", "minecraft:flowering_azalea_leaves", "minecraft:azalea_leaves"):
        assert tint_for(name) is None
        assert bank.resolve(name)["all"].getpixel((0, 0)) == petal
    assert tint_for("minecraft:oak_leaves") == FOLIAGE_TINT
    assert bank.resolve("minecraft:oak_leaves")["all"].getpixel((0, 0)) != petal
    assert block_color("minecraft:cherry_leaves", "family") == petal[:3]
    assert block_color("minecraft:orange_concrete_powder", "family") == block_color("minecraft:orange_wool", "family")


def test_missing_texture_tint_and_composite_resolve_to_fallback(monkeypatch):
    bank = TextureBank()
    monkeypatch.setattr(bank, "_read", lambda stem: None)

    assert _tint(None, (1, 2, 3)) is None
    assert bank.resolve("minecraft:grass_block") is None
    assert bank.resolve("minecraft:dirt_path") is None
    assert bank.resolve("minecraft:farmland") is None


def test_flat_fallback_must_be_explicit_when_assets_are_missing(tmp_path, monkeypatch):
    monkeypatch.setenv("STRUCTURA_MINECRAFT_ASSETS", str(tmp_path))

    with pytest.raises(SystemExit, match="STRUCTURA_MINECRAFT_ASSETS"):
        texture_bank_or_exit()

    assert isinstance(texture_bank_or_exit(allow_flat_fallback=True), TextureBank)


def test_tall_static_texture_is_not_treated_as_an_animation(tmp_path):
    from PIL import Image
    path = tmp_path / 'static.png'
    Image.new('RGBA', (16, 48), (12, 34, 56, 255)).save(path)
    assert TextureBank._open(path).size == (16, 48)


def test_animation_uses_declared_first_frame_without_resizing(tmp_path):
    from PIL import Image
    path = tmp_path / 'animated.png'
    image = Image.new('RGBA', (32, 64), (12, 34, 56, 255))
    image.paste((44, 55, 66, 255), (0, 32, 32, 64))
    image.save(path)
    path.with_suffix('.png.mcmeta').write_text('{"animation":{"frames":[{"index":1,"time":2},0]}}')
    result = TextureBank._open(path)
    assert result.size == (32, 32) and result.getpixel((0, 0)) == (44, 55, 66, 255)


@pytest.mark.parametrize('animation', [
    {'width': 0}, {'height': True}, {'width': 7}, {'frames': [999]},
])
def test_invalid_animation_metadata_fails_explicitly(tmp_path, animation):
    import json

    from PIL import Image
    path = tmp_path / 'broken.png'
    Image.new('RGBA', (16, 32)).save(path)
    path.with_suffix('.png.mcmeta').write_text(json.dumps({'animation': animation}))
    with pytest.raises(ValueError, match='animation'):
        TextureBank._open(path)


def test_animated_asset_frames_follow_the_declared_order_and_timing(tmp_path):
    import numpy as np
    from PIL import Image
    from structura_render.assets import AssetContext
    path = tmp_path / 'textures/block/flow.png'
    path.parent.mkdir(parents=True)
    image = Image.new('RGBA', (4, 12))
    for index, color in enumerate(((255, 0, 0, 255), (0, 255, 0, 255), (0, 0, 255, 255))):
        image.paste(color, (0, index * 4, 4, index * 4 + 4))
    image.save(path)
    path.with_suffix('.png.mcmeta').write_text('{"animation":{"frametime":2,"frames":[2,0,1,0]}}')
    with AssetContext(tmp_path).activate() as context:
        bank = TextureBank(context)
        frames, seconds = bank.read_asset_frames('block/flow', (255, 255, 255), 128)
        still = np.asarray(bank.read_asset('block/flow', (255, 255, 255), None, 128))
    assert seconds == .1 and [tuple(frame[0, 0, :3]) for frame in frames] == [(0, 0, 255), (255, 0, 0), (0, 255, 0), (255, 0, 0)]
    assert np.array_equal(frames[0], still) and (frames[..., 3] == 128).all()


def test_mixed_frame_times_expand_to_ticks(tmp_path):
    from PIL import Image
    path = tmp_path / 'mixed.png'
    Image.new('RGBA', (2, 4), (9, 9, 9, 255)).save(path)
    path.with_suffix('.png.mcmeta').write_text('{"animation":{"frames":[{"index":1,"time":3},0]}}')
    image, boxes, seconds = TextureBank._animation(path)
    assert seconds == .05 and boxes == ((0, 2, 2, 4),) * 3 + ((0, 0, 2, 2),)
