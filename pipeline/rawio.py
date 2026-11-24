"""rawio — the one reader for pulled files under data/raw and data/raw_nhl.

A finished pull is archived to ``<name>.zst`` and the raw file is deleted
(verify-then-delete, ops 2026-11-17). Everything that reads a pull has to go
through this module: an ``open()`` or a glob on the raw name keeps working
right up until the archive step deletes the file. That failure recurred four
times in one week — the nightly bake (11-20), the schedule reader (11-22), and
the games-mart and periods steps on every nightly run from 11-18 to 11-24 —
before the readers were consolidated here.

    lines(path)                   non-empty text lines, raw or .zst
    resolve(path)                 the file that exists (raw, else .zst), or None
    each_file(directory, pattern) every logical file matching a raw-name glob
                                  exactly once (a .zst stands in for its raw)
"""
from pathlib import Path

import zstandard

_MAX = 2 ** 33  # an upper bound only: single-shot archives carry their size in the frame header


def resolve(path) -> Path | None:
    path = Path(path)
    if path.exists():
        return path
    zst = Path(f"{path}.zst")
    return zst if zst.exists() else None


def read_bytes(path) -> bytes:
    f = resolve(path)
    if f is None:
        raise FileNotFoundError(path)
    data = f.read_bytes()
    if f.name.endswith(".zst"):
        dctx = zstandard.ZstdDecompressor()
        try:
            data = dctx.decompress(data, max_output_size=_MAX)
        except zstandard.ZstdError:
            # no content size in the header, or several frames appended
            with open(f, "rb") as fh:
                data = dctx.stream_reader(fh, read_across_frames=True).read()
    return data


def lines(path):
    for line in read_bytes(path).decode("utf-8", errors="replace").splitlines():
        if line.strip():
            yield line


def each_file(directory, pattern) -> list[Path]:
    directory = Path(directory)
    names = {p.name for p in directory.glob(pattern)}
    names |= {p.name[:-4] for p in directory.glob(pattern + ".zst")}
    return [directory / n for n in sorted(names)]
