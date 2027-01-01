"""Adapt shared geometry to trimesh without importing it for PNG or USDZ."""

import numpy as np
import trimesh
from PIL import Image

from .atlas import upscale_atlas
from .geometry import TexturedMesh, material_buffers, triangulate_quads
from .shading import face_normals, shaded_triangles, vertex_brightness


def _vertex_normals(points, quads):
    points = np.asarray(points, dtype=np.float32)
    quads = np.asarray(quads)
    normals = np.zeros_like(points)
    np.add.at(normals, quads, face_normals(points, quads)[:, None, :])
    lengths = np.linalg.norm(normals, axis=1)
    normals[lengths == 0] = (0, 1, 0)
    return normals / np.where(lengths == 0, 1, lengths)[:, None]


def export_parts(meshes, flat_groups, center):
    parts = []
    for mesh_index, item in enumerate(meshes):
        if isinstance(item, TexturedMesh):
            mesh, texture, pixels = item, None, item.image
        else:
            mesh, texture = item
            pixels = texture.to_array()
        image = upscale_atlas(Image.fromarray(pixels))
        for mode, points, quads, uv, shading in material_buffers(mesh, texture):
            options = {"alphaCutoff": 0.5} if mode == "MASK" else {}
            material = trimesh.visual.material.PBRMaterial(
                name=f"Atlas{mesh_index}_{mode}", baseColorTexture=image,
                baseColorFactor=(1.0, 1.0, 1.0, 1.0),
                metallicFactor=0.0, roughnessFactor=1.0, alphaMode=mode,
                doubleSided=True, **options,
            )
            visual = trimesh.visual.TextureVisuals(uv=uv, material=material)
            if shading is not None:
                colors = np.full((len(points), 4), 255, np.uint8)
                colors[:, :3] = np.rint(vertex_brightness(shading)[:, None] * 255)
                visual.vertex_attributes["color"] = colors
            part = trimesh.Trimesh(
                vertices=np.asarray(points, dtype=np.float32) - center,
                faces=shaded_triangles(quads, shading) if shading is not None else triangulate_quads(quads),
                vertex_normals=_vertex_normals(points, quads), visual=visual, process=False,
            )
            parts.append((f"Blocks{mesh_index}_{mode}", part))

    for index, (color, points, faces) in enumerate(flat_groups):
        material = trimesh.visual.material.PBRMaterial(
            name=f"Flat{index}", baseColorFactor=np.asarray(color, dtype=np.uint8),
            metallicFactor=0.0, roughnessFactor=1.0,
            alphaMode="BLEND" if color[3] < 255 else "OPAQUE", doubleSided=True,
        )
        part = trimesh.Trimesh(
            vertices=np.asarray(points, dtype=np.float32) - center,
            faces=triangulate_quads(faces), vertex_normals=_vertex_normals(points, faces),
            visual=trimesh.visual.TextureVisuals(material=material), process=False,
        )
        parts.append((f"Flat{index}", part))
    return parts
