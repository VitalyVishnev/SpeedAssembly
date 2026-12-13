"""Single-level foliage proxy inspired by UE 5.9 NaniteBuilder/Cluster.cpp."""

from __future__ import annotations

import numpy as np

from .qem_simplification import _geometry_buffer_from_triangles


try:
    from ._triangle_cloud import sample_level
except ModuleNotFoundError:
    sample_level = None


def _voxel_samples(grid, resolution):
    if sample_level is None:
        for positions, moments in _surface_samples(grid):
            cells = np.clip(positions.astype(np.int32), 0, resolution - 1)
            yield cells @ _STRIDES, moments
        return

    while len(grid):
        keys, moments, children = sample_level(grid, resolution)
        if keys:
            yield np.frombuffer(keys, dtype=np.int32), np.frombuffer(moments, dtype=np.float64).reshape(-1, 6)
        grid = np.frombuffer(children, dtype=np.float64).reshape(-1, 3, 3)
        if len(grid) > 65536:
            for chunk in np.array_split(grid, 4):
                yield from _voxel_samples(chunk, resolution)
            return


def _surface_samples(triangles):
    """Bisect long edges until each centroid represents at most one cell width."""
    while len(triangles):
        edges = np.roll(triangles, -1, axis=1) - triangles
        lengths = np.einsum("ijk,ijk->ij", edges, edges)
        split = lengths.max(axis=1) > 1.0
        small = triangles[~split]
        if len(small):
            normals = np.cross(small[:, 1] - small[:, 0], small[:, 2] - small[:, 0])
            twice_area = np.linalg.norm(normals, axis=1)
            valid = twice_area > 0
            if valid.any():
                # Area-weighted SGGX second moment. Opposite normals reinforce each other.
                n = normals[valid] / np.sqrt(twice_area[valid, None])
                yield small[valid].mean(axis=1), n[:, (0, 1, 2, 0, 0, 1)] * n[:, (0, 1, 2, 1, 2, 2)]
        if not split.any():
            return
        large = triangles[split]
        first = lengths[split].argmax(axis=1)
        a, b, c = large[np.arange(len(large))[:, None], (first[:, None] + np.arange(3)) % 3].transpose(1, 0, 2)
        mid = (a + b) * 0.5
        triangles = np.concatenate((np.stack((a, mid, c), 1), np.stack((mid, b, c), 1)))
        if len(triangles) > 65536:
            for chunk in np.array_split(triangles, 4):
                yield from _surface_samples(chunk)
            return


def _reduce(keys, moments):
    order = np.argsort(keys, kind="stable")
    keys = keys[order]
    starts = np.r_[0, np.flatnonzero(np.diff(keys)) + 1]
    return keys[starts], np.add.reduceat(moments[order], starts, axis=0)


def _basis(n):
    x, y, z = n.T
    south = z < -0.9999999
    a = 1 / np.where(south, 1, 1 + z)
    u = np.column_stack((1 - x*x*a, -x*y*a, -x))
    v = np.column_stack((-x*y*a, 1 - y*y*a, -y))
    u[south], v[south] = (0, -1, 0), (-1, 0, 0)
    return u, v


def _sample_ndf(moments, rng):
    # SGGX.h FitIsotropic pairs the two most similar principal scales.
    tensor = moments[:, [[0, 3, 4], [3, 1, 5], [4, 5, 2]]]
    values, vectors = np.linalg.eigh(tensor)
    scales = np.sqrt(np.maximum(values, 0))
    low, mid, high = scales.T
    flat = low * high >= mid * mid
    flat |= mid <= high * 1e-7
    axis = np.where(flat[:, None], vectors[:, :, 2], vectors[:, :, 0])
    radial = np.where(flat, low + mid, mid + high) * 0.5
    axial = np.where(flat, high, low)
    # A normalized sum of two independent uniform sphere samples is uniform.
    sample = rng.standard_normal(axis.shape)
    u, v = _basis(axis)
    normal = (u * sample[:, :1] + v * sample[:, 1:2]) * radial[:, None]
    normal += axis * (sample[:, 2] * axial)[:, None]
    return normal / np.linalg.norm(normal, axis=1, keepdims=True)


_STRIDES = np.array([1, 1024, 1024**2], dtype=np.int32)


def _brick_triangles(cells, moments, size, origin):
    # Fixed 4x4x4 blocks, sorted Z/Y/X with X fastest inside each block.
    bricks = ((cells // 4) @ _STRIDES).astype(np.int64)
    order = np.argsort(bricks * 64 + (cells % 4) @ [1, 4, 16])
    starts = np.r_[0, np.flatnonzero(np.diff(bricks[order])) + 1]
    counts = np.diff(np.r_[starts, len(order)])
    centers = np.add.reduceat(cells[order], starts, axis=0) / counts[:, None]
    centers = origin + (centers + 0.5) * size

    # EvolveSobolSeed advances once for voxel selection and once for spin.
    seeds = np.arange(1, 2 * len(counts) + 1, dtype=np.uint32) * np.uint32(2739110765)
    seeds *= np.uint32(0x92955555)
    seeds ^= seeds >> 15
    chosen = order[starts + seeds[::2] % counts]
    n = _sample_ndf(moments[chosen], np.random.default_rng(0))
    u, v = _basis(n)
    angle = (seeds[1::2] >> 8)[:, None] * (2 * np.pi / 2**24)
    scale = size * np.sqrt(4 * counts[:, None])
    x = scale * (np.cos(angle) * u + np.sin(angle) * v)
    y = scale * (np.cos(angle) * v - np.sin(angle) * u)
    first = centers - (x + y) / 3
    return np.stack((first, first + y, first + x), axis=1)


def triangle_cloud(batches, minimum, maximum, resolution, budget):
    origin = np.asarray(minimum)
    span = np.asarray(maximum) - origin
    if not np.isfinite(span).all() or span.max() <= 0:
        raise ValueError("Invalid Assembly Part bounds for Triangle Cloud.")
    size = span.max() / resolution
    chunks = []
    for grid in batches(origin, size):
        if not np.isfinite(grid).all() or grid.min() < -0.001 or grid.max() > resolution + 0.001:
            raise ValueError("Assembly Part outside Triangle Cloud bounds.")
        for keys, moments in _voxel_samples(grid, resolution):
            chunks.append(_reduce(keys, moments))
    if not chunks:
        raise ValueError("Triangle Cloud requires non-degenerate Assembly Part faces.")
    keys, moments = _reduce(*(np.concatenate(items) for items in zip(*chunks)))
    del chunks
    # Coarsen before emission. QEM would collapse disconnected leaves.
    cells = (keys[:, None] // _STRIDES) % 1024
    chosen = 1
    low, high = 1, resolution
    candidate = high
    while low <= high:
        # Rebin occupied voxel centers. Count actual blocks at every trial.
        trial = ((2 * cells + 1) * candidate) // (2 * resolution)
        if len(np.unique((trial // 4) @ _STRIDES)) <= budget:
            chosen = candidate
            low = candidate + 1
        else:
            high = candidate - 1
        candidate = (low + high) // 2
    if chosen != resolution:
        coarse = ((2 * cells + 1) * chosen) // (2 * resolution)
        keys, moments = _reduce(coarse @ _STRIDES, moments)
        cells = (keys[:, None] // _STRIDES) % 1024
        size = span.max() / chosen
    origin = origin + np.minimum(span - size, 0) * 0.5
    faces = _brick_triangles(cells, moments, size, origin).astype(np.float32)
    edges = faces[:, 1:] - faces[:, :1]
    if not np.isfinite(faces).all() or not np.cross(edges[:, 0], edges[:, 1]).any(axis=1).all():
        raise ValueError("Triangle Cloud produced invalid or degenerate faces.")
    return _geometry_buffer_from_triangles(
        faces.reshape(-1, 3), np.arange(faces.size // 3).reshape(-1, 3), name="Foliage"
    )
