"""Render a fixed-angle preview on the CPU with NumPy and Pillow."""

import argparse
import warnings
from os import PathLike
from typing import Optional, Union

import numpy as np
from PIL import Image
from structura_core import Structure
from structura_core.limits import DEFAULT_MAX_BLOCKS, DEFAULT_MAX_NBT_BYTES

from .diagnostics import RenderWarning
from .export_io import write_image
from .geometry import DEFAULT_MAX_ATLAS_SIZE, DEFAULT_MAX_VOXELS, triangulate_quads
from .legacy_input import add_input_options, input_options, load_structure
from .mesh import build_scene_geometry
from .packets import polygon_packets, textured_packets
from .projection_grid import DEFAULT_MAX_PIXELS, check_pixels
from .shading import flat_packet_shading, shade_colors
from .textures import MISSING_ASSETS_MESSAGE, TextureBank


def _packets(geometry):
    for mesh in geometry.meshes:
        yield from textured_packets(mesh)
    for color, points, quads in geometry.flat_groups:
        mode = "BLEND" if color[3] < 255 else "OPAQUE"
        for packet in polygon_packets(points, quads, mode, color=color):
            yield flat_packet_shading(packet)


def _project(packets, window, rotation):
    x, z = ((1, 1), (1, -1), (-1, -1), (-1, 1))[rotation]
    axes = np.asarray([[z, 0, -x], [x, -2, z], [x, 1, z]], np.float64)
    axes /= np.linalg.norm(axes, axis=1, keepdims=True)
    projected = [packet.points @ axes.T for packet in packets]
    low = np.min([p[:, :2].min(axis=0) for p in projected], axis=0)
    high = np.max([p[:, :2].max(axis=0) for p in projected], axis=0)
    scale = window * .94 / max(float((high - low).max()), 1e-6)
    for points in projected:
        xy = (points[:, :2] - (low + high) * .5) * scale + window * .5
        points[:, :2] = np.rint(xy * 256) / 256
    return projected


def _samples(x, y, triangle, area):
    weights = []
    inside = True
    for start, end in ((1, 2), (2, 0), (0, 1)):
        a, b = triangle[start], triangle[end]
        dx, dy = b[0] - a[0], b[1] - a[1]
        edge = (y - a[1]) * dx - (x - a[0]) * dy
        inside &= edge >= 0 if dy < 0 or (dy == 0 and dx > 0) else edge > 0
        weights.append(edge)
    rows, columns = np.nonzero(inside)
    return rows, columns, np.stack([value[inside] for value in weights], axis=1) / area


def _over(source, destination):
    alpha = source[:, 3:4] / 255
    remaining = destination[:, 3:4] / 255 * (1 - alpha)
    total = alpha + remaining
    source[:, :3] = (source[:, :3] * alpha + destination[:, :3] * remaining) / np.maximum(total, 1e-8)
    source[:, 3:4] = total * 255
    return source


def _triangle(canvas, depth, packet, colors, points, face):
    triangle = points[face]
    ab, ac = triangle[1] - triangle[0], triangle[2] - triangle[0]
    area = ab[0] * ac[1] - ab[1] * ac[0]
    if area == 0:
        return
    if area < 0:
        face = face[[0, 2, 1]]
        triangle = triangle[[0, 2, 1]]
        area = -area
    left, top = np.floor(triangle[:, :2].min(axis=0)).astype(int)
    right, bottom = np.ceil(triangle[:, :2].max(axis=0)).astype(int)
    step = max(1, 65536 // max(1, right - left))
    for start in range(top, bottom, step):
        y, x = np.ogrid[start:min(bottom, start + step), left:right]
        rows, columns, weights = _samples(x + .5, y + .5, triangle, area)
        if not rows.size:
            continue
        rows += start
        columns += left
        z = weights @ triangle[:, 2]
        visible = z >= depth[rows, columns]
        if not visible.any():
            continue
        rows, columns, weights = rows[visible], columns[visible], weights[visible]
        rgba = weights @ colors[face]
        if packet.image is not None:
            uv = weights @ packet.uv[face]
            height, width = packet.image.shape[:2]
            u = np.clip((uv[:, 0] * width).astype(int), 0, width - 1)
            v = np.clip(((1 - uv[:, 1]) * height).astype(int), 0, height - 1)
            rgba *= packet.image[v, u] / 255
        if packet.mode == "BLEND":
            rgba = _over(rgba, canvas[rows, columns])
        else:
            keep = rgba[:, 3] >= 127.5 if packet.mode == "MASK" else slice(None)
            rows, columns, rgba = rows[keep], columns[keep], rgba[keep]
            rgba[:, 3] = 255
            depth[rows, columns] = z[visible][keep]
        canvas[rows, columns] = np.rint(rgba).astype(np.uint8)


def _rasterize(geometry, window, rotation, transparent):
    packets = list(_packets(geometry))
    if not packets:
        raise ValueError("structure produced no visible geometry")
    projected = _project(packets, window, rotation)
    depth = np.full((window, window), -np.inf)
    canvas = np.full((window, window, 4), 0 if transparent else 255, np.uint8)
    blended = []
    distances = []
    for packet, points in zip(packets, projected):
        faces = packet.indices
        if faces.shape[1] == 4:
            faces = triangulate_quads(faces)
        colors = shade_colors(packet)
        if packet.mode == "BLEND":
            distances.append(points[faces, 2].mean(axis=1))
            blended.append((packet, colors, points, faces))
        else:
            for face in faces:
                _triangle(canvas, depth, packet, colors, points, face)
    if blended:
        order = np.argsort(np.concatenate(distances), kind="stable")
        starts = np.cumsum([0] + [len(values) for values in distances])
        for index, group in zip(order, np.searchsorted(starts[1:], order, side="right")):
            packet, colors, points, faces = blended[group]
            _triangle(canvas, depth, packet, colors, points, faces[index - starts[group]])
    image = Image.fromarray(canvas)
    return image if transparent else image.convert("RGB")


def render_isometric(source: Union[str, PathLike[str], Structure], output: Optional[Union[str, PathLike[str]]] = None, *,
                     window: int = 768, rotation: int = 0, transparent: bool = False,
                     no_textures: bool = False, texture_bank: Optional[TextureBank] = None,
                     region: Optional[str] = None, palette_index: Optional[int] = None,
                     source_data_version: Optional[int] = None, max_blocks: int = DEFAULT_MAX_BLOCKS,
                     max_nbt_bytes: int = DEFAULT_MAX_NBT_BYTES, max_pixels: int = DEFAULT_MAX_PIXELS,
                     max_voxels: int = DEFAULT_MAX_VOXELS, max_atlas_size: int = DEFAULT_MAX_ATLAS_SIZE,
                     strict: bool = False) -> Image.Image:
    """Return a Pillow image and optionally save it to output.

    Pass a path or a loaded Structure. Set window to the side length in pixels
    and rotation to 0, 1, 2 or 3 quarter turns. Use no_textures=True for
    coloured blocks or strict=True to require the local Minecraft resources.
    """
    if type(window) is not int or window < 1:
        raise ValueError("window must be a positive integer")
    if type(rotation) is not int or rotation not in range(4):
        raise ValueError("rotation must be 0, 1, 2 or 3")
    check_pixels((window, window), max_pixels)
    src = load_structure(source, region=region, palette_index=palette_index, source_data_version=source_data_version,
                         max_blocks=max_blocks, max_nbt_bytes=max_nbt_bytes, strict=strict)
    bank = None
    if not no_textures:
        bank = texture_bank if texture_bank is not None else TextureBank()
        if not bank.available():
            if strict:
                raise ValueError(MISSING_ASSETS_MESSAGE)
            warnings.warn("Minecraft assets unavailable. Using coloured blocks.", RenderWarning, stacklevel=2)
            bank = None
    geometry = build_scene_geometry(src, bank, max_voxels=max_voxels, max_atlas_size=max_atlas_size, strict=strict)
    image = _rasterize(geometry, window, rotation, transparent)
    if output is not None:
        write_image(image, output)
    return image


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("src")
    parser.add_argument("output")
    add_input_options(parser)
    parser.add_argument("--window", type=int, default=768, help="square image side in pixels")
    parser.add_argument("--rotation", type=int, choices=range(4), default=0, help="quarter turns from southeast")
    parser.add_argument("--transparent", action="store_true", help="use a transparent background")
    parser.add_argument("--no-textures", action="store_true", help="use coloured blocks without a client")
    parser.add_argument("--strict", action="store_true", help="reject reported approximations before writing")
    parser.add_argument("--max-pixels", type=int, default=DEFAULT_MAX_PIXELS)
    parser.add_argument("--max-voxels", type=int, default=DEFAULT_MAX_VOXELS)
    parser.add_argument("--max-atlas-size", type=int, default=DEFAULT_MAX_ATLAS_SIZE)
    args = parser.parse_args(argv)
    try:
        with warnings.catch_warnings(record=True) as notices:
            warnings.simplefilter("always", RenderWarning)
            render_isometric(args.src, args.output, **input_options(args), window=args.window, rotation=args.rotation,
                             transparent=args.transparent, no_textures=args.no_textures, strict=args.strict,
                             max_pixels=args.max_pixels, max_voxels=args.max_voxels, max_atlas_size=args.max_atlas_size)
        for notice in notices:
            parser._print_message(f"warning: {notice.message}\n")
    except (ValueError, OSError, ImportError, RuntimeError) as error:
        parser.error(str(error))
    print(args.output)
