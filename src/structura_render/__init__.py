"""Render a Minecraft build as an image, floor plan or 3D model."""

__version__ = "0.8.8"

_MODULES = {
    "render_isometric": "isometric",
    "render_projection": "projections",
    "render_projections": "projections",
    "render_svg": "svg",
    "render_hero": "hero",
    "export_structure": "export",
    "ProjectionOverlays": "overlays",
    "AssetContext": "assets",
    "TextureBank": "textures",
    "tint_for": "textures",
    "RenderWarning": "diagnostics",
}
__all__ = ["render", *_MODULES]


def __dir__():
    return sorted(set(globals()).union(__all__))


def __getattr__(name):
    from importlib import import_module

    target = "render_isometric" if name == "render" else name
    if target not in _MODULES:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    return getattr(import_module(f".{_MODULES[target]}", __name__), target)
