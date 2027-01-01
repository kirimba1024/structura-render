"""Shared Core input and selection options for images and models."""

import shutil
import tempfile
from pathlib import Path

from structura_core import Structure, save_structure
from structura_core import load_structure as load_native
from structura_core.limits import DEFAULT_MAX_BLOCKS, DEFAULT_MAX_NBT_BYTES, check_volume
from structura_core.schematic import MissingSchematicDataVersion


def add_input_options(parser):
    parser.add_argument("--region", help="one named Litematic region")
    parser.add_argument("--palette", type=int, help="Java NBT or SNBT palette index, starting at zero")
    parser.add_argument("--source-data-version", type=int, help="source game DataVersion for Sponge v1")
    parser.add_argument("--max-blocks", type=int, default=DEFAULT_MAX_BLOCKS)
    parser.add_argument("--max-nbt-bytes", type=int, default=DEFAULT_MAX_NBT_BYTES)


def input_options(args):
    return dict(region=args.region, palette_index=args.palette, source_data_version=args.source_data_version,
                max_blocks=args.max_blocks, max_nbt_bytes=args.max_nbt_bytes)


def load_structure(path, *, region=None, palette_index=None, source_data_version=None,
                   max_blocks=DEFAULT_MAX_BLOCKS, max_nbt_bytes=DEFAULT_MAX_NBT_BYTES, strict=False):
    if isinstance(path, Structure):
        if region is not None or palette_index is not None or source_data_version is not None:
            raise ValueError("region, palette_index and source_data_version apply only to file inputs")
        path.validate()
        src = path
    else:
        path = Path(path).expanduser()
        try:
            src = load_native(path, region=region, source_data_version=source_data_version, strict=strict,
                              max_blocks=max_blocks, max_nbt_bytes=max_nbt_bytes, palette_index=palette_index)
        except MissingSchematicDataVersion as error:
            raise MissingSchematicDataVersion(
                "Sponge v1 has no DataVersion. Supply source_data_version or --source-data-version"
            ) from error
        except ImportError as error:
            if error.name != "amulet" and "structura-core[legacy]" not in str(error):
                raise
            extra = "legacy" if path.suffix.lower() == ".schematic" else "bedrock"
            raise ModuleNotFoundError(
                f"Input translation needs pip install 'structura-render[{extra}]'", name="amulet"
            ) from error
    check_volume(len(src.present), max_blocks)
    return src


def as_structure_nbt(path):
    path = Path(path)
    if path.suffix.lower() in {".nbt", ".snbt"}:
        return path
    src = load_structure(path)
    directory = tempfile.mkdtemp(prefix="structura-render-legacy-")
    try:
        output = Path(directory) / f"{path.stem}.nbt"
        save_structure(src, output, src.size)
        return output
    except BaseException:
        shutil.rmtree(directory, ignore_errors=True)
        raise
