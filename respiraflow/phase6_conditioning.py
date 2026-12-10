"""Reproduce the boundary-preserving conditioning of the Case 01 HXT mesh."""
from hashlib import file_digest
from itertools import product
from pathlib import Path

import numpy as np

from .geometry import header, write_dictionary

# The local cell indices below refer to this exact ASCII Gmsh 4.15.2 mesh.
INPUT_SHA256 = '942f33310875ab27f6eddea8c6c289093c184538453fe4e526591bbca3897ba4'
MERGES = ((5070, 46594), (70439, 70559))
EXTRA_SPLIT = 47629
LOCAL_FACES = np.array(((1, 2, 3), (0, 3, 2), (0, 1, 3), (0, 2, 1)))
PATCHES = ('wall', 'inlet', 'outlet_right', 'outlet_left')


def read_tetrahedra(path: Path, *, expected_sha=INPUT_SHA256) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    if expected_sha is not None:
        with path.open('rb') as stream:
            if file_digest(stream, 'sha256').hexdigest() != expected_sha:
                raise ValueError('The mesh correction requires the recorded Case 01 HXT mesh SHA-256')
    lines = path.read_text(encoding='ascii').splitlines()
    nodes, elements = lines.index('$Nodes'), lines.index('$Elements')
    node_rows = [line.split() for line in lines[nodes + 2:lines.index('$EndNodes')]]
    if len(node_rows) != int(lines[nodes + 1]):
        raise ValueError('MSH2 node count mismatch')
    labels = {int(row[0]): i for i, row in enumerate(node_rows)}
    points = np.array([row[1:] for row in node_rows], dtype=float)
    boundaries, tetrahedra = [], []
    for line in lines[elements + 2:lines.index('$EndElements')]:
        _, kind, tag_count, *values = map(int, line.split())
        indices = values[tag_count:]
        if kind == 2:
            if tag_count < 1 or values[0] not in range(1, 5) or len(indices) != 3:
                raise ValueError('Invalid physical patch triangle in MSH2 mesh')
            boundaries.append((values[0], *[labels[node] for node in indices]))
        elif kind == 4:
            tetrahedra.append([labels[node] for node in indices])
    if not tetrahedra or not boundaries:
        raise ValueError('MSH2 mesh lacks volume cells or physical boundary triangles')
    return points, np.array(boundaries), np.array(tetrahedra)


def face_pairs(faces: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    keys = np.sort(faces, axis=1)
    order = np.lexsort(keys[:, ::-1].T)
    sorted_keys = keys[order]
    pairs = (sorted_keys[1:] == sorted_keys[:-1]).all(axis=1)
    if np.any(pairs[1:] & pairs[:-1]):
        raise ValueError('Tetrahedral face appears more than twice')
    single = order[~(np.r_[False, pairs] | np.r_[pairs, False])]
    return order[:-1][pairs], order[1:][pairs], single


def signed_volumes(xyz: np.ndarray) -> np.ndarray:
    return np.einsum('ni,ni->n', xyz[:, 1] - xyz[:, 0],
                     np.cross(xyz[:, 2] - xyz[:, 0], xyz[:, 3] - xyz[:, 0])) / 6


def interpolation_weight(left, right):
    return np.minimum(left, right) / (left + right)


def choose_splits(tetrahedra, xyz, volumes, areas, internal, pairs, *, merges=MERGES, extra=(EXTRA_SPLIT,)):
    """Build each star subdivision with positive barycentric volume fractions."""
    left, right = pairs
    adjacency = np.full(len(tetrahedra) * 4, -1)
    adjacency[left], adjacency[right] = right, left
    adjacency = adjacency.reshape(-1, 4)
    internal_areas = areas * internal[..., None]
    avg = np.linalg.norm(internal_areas, axis=2).sum(1) / np.maximum(internal.sum(1), 1)
    normals = internal_areas / np.maximum(avg[:, None, None], 1e-25)
    determinants = np.abs(np.linalg.det(np.einsum('nfi,nfj->nij', normals, normals)))
    bad_weights = interpolation_weight(volumes[left // 4], volumes[right // 4]) < .05
    ca, cb = left[bad_weights] // 4, right[bad_weights] // 4
    larger = np.where(volumes[ca] > volumes[cb], ca, cb)
    selected = np.setdiff1d(np.concatenate((np.flatnonzero(determinants < .001), larger,
                                           np.asarray(extra, dtype=int))), merges)
    active = np.isin(np.arange(len(tetrahedra)), selected)
    neighbours = adjacency.clip(0)
    adjacent_volumes = volumes[neighbours // 4].copy()
    centroids = xyz.mean(axis=1)
    for first, second in merges:
        cells = [first, second]
        centre = np.average(centroids[cells], axis=0, weights=volumes[cells])
        for cell in cells:
            for face_index, matching_face in enumerate(adjacency[cell]):
                if matching_face >= 0 and matching_face // 4 not in cells:
                    tail = xyz[cell, LOCAL_FACES[face_index, 0]]
                    # Convert the projected distance of the polyhedron centroid to an
                    # equivalent tetrahedron volume for this common face.
                    adjacent_volumes[matching_face // 4, matching_face % 4] = (
                        4 / 3 * abs(areas[cell, face_index] @ (centre - tail)))
    lattice = [(a, b, c, 16 - a - b - c) for a, b, c in product(range(1, 14), repeat=3)
               if a + b + c < 16]
    grid = np.vstack((np.full(4, .25), np.array(lattice) / 16))
    internal_weights = interpolation_weight(grid.min(1), grid.max(1))
    fractions = np.full((len(tetrahedra), 4), .25)
    for _ in range(8):
        for cell in selected:
            node = grid @ xyz[cell]
            children = np.concatenate((
                np.broadcast_to(node[:, None, None, :], (len(grid), 4, 1, 3)),
                np.broadcast_to(xyz[cell, LOCAL_FACES], (len(grid), 4, 3, 3))), axis=2)
            faces = children[:, :, LOCAL_FACES]
            vectors = np.cross(faces[..., 1, :] - faces[..., 0, :],
                               faces[..., 2, :] - faces[..., 0, :]) / 2
            external = internal[cell]
            vectors[:, :, 0] *= external[None, :, None]
            scale = np.linalg.norm(vectors, axis=3).sum(2) / (3 + external)
            vectors /= scale[..., None, None]
            minimum_det = np.abs(np.linalg.det(np.einsum('csfi,csfj->csij', vectors, vectors))).min(1)
            other = neighbours[cell]
            neighbour_volume = adjacent_volumes[cell] * np.where(
                active[other // 4], fractions[other // 4, other % 4], 1.)
            weights = interpolation_weight(grid * volumes[cell], neighbour_volume)
            weights[:, ~external] = 1
            minimum_weight = np.minimum(weights.min(1), internal_weights)
            score = np.minimum(minimum_det / .0015, minimum_weight / .065)
            fractions[cell] = grid[score.argmax()]
    return selected, fractions[selected]


def write_poly_mesh(path: Path, points, triangles, tetrahedra, cell_id) -> None:
    flips = signed_volumes(points[tetrahedra]) < 0
    tetrahedra[flips] = tetrahedra[flips][:, [0, 2, 1, 3]]
    faces = tetrahedra[:, LOCAL_FACES].reshape(-1, 3)
    a, b, single = face_pairs(faces)
    external_to_group = cell_id[a // 4] != cell_id[b // 4]
    a, b = a[external_to_group], b[external_to_group]
    swap = cell_id[a // 4] > cell_id[b // 4]
    a[swap], b[swap] = b[swap], a[swap].copy()
    owners, neighbours = cell_id[a // 4], cell_id[b // 4]
    internal_order = np.lexsort((neighbours, owners))
    patch_by_face = {tuple(sorted(face)): name for name, *face in triangles}
    patch = np.array([patch_by_face[tuple(sorted(face))] for face in faces[single]])
    if len(single) != len(triangles):
        raise ValueError('Mesh conditioning changed the boundary face count')
    boundary_order = np.argsort(patch, kind='stable')
    single, patch = single[boundary_order], patch[boundary_order]
    all_faces = np.vstack((faces[a[internal_order]], faces[single]))
    owners = np.r_[owners[internal_order], cell_id[single // 4]]
    neighbours = neighbours[internal_order]
    path.mkdir(parents=True)
    for name, values, kind, fmt in (
        ('points', points, 'vectorField', '(%.17g %.17g %.17g)'),
        ('faces', all_faces, 'faceList', '3(%d %d %d)'),
        ('owner', owners, 'labelList', '%d'), ('neighbour', neighbours, 'labelList', '%d')
    ):
        with (path / name).open('w', encoding='ascii') as stream:
            stream.write(header(name, kind) + f'{len(values)}\n(\n')
            np.savetxt(stream, values, fmt=fmt)
            stream.write(')\n')
    start = len(neighbours)
    definitions = []
    for i, name in enumerate(PATCHES, 1):
        count = int(np.count_nonzero(patch == i))
        kind = 'wall' if name == 'wall' else 'patch'
        definitions.append(f'{name}\n{{\n type {kind};\n nFaces {count};\n startFace {start};\n}}')
        start += count
    write_dictionary(path / 'boundary', '4\n(\n' + '\n'.join(definitions) + '\n)\n', 'polyBoundaryMesh')


def condition_case(source_mesh: Path, case: Path, *, case01=True) -> dict:
    merges, extra = (MERGES, (EXTRA_SPLIT,)) if case01 else ((), ())
    points, boundary, tetrahedra = read_tetrahedra(source_mesh, expected_sha=INPUT_SHA256 if case01 else None)
    xyz = points[tetrahedra]
    volumes = np.abs(signed_volumes(xyz))
    face_nodes = tetrahedra[:, LOCAL_FACES]
    a, b, _ = face_pairs(face_nodes.reshape(-1, 3))
    internal = np.zeros(face_nodes.shape[0] * 4, dtype=bool)
    internal[a], internal[b] = True, True
    internal = internal.reshape(-1, 4)
    triangles = points[face_nodes]
    areas = np.cross(triangles[..., 1, :] - triangles[..., 0, :],
                     triangles[..., 2, :] - triangles[..., 0, :]) / 2
    selected, fractions = choose_splits(tetrahedra, xyz, volumes, areas, internal, (a, b), merges=merges, extra=extra)
    added = np.einsum('nf,nfj->nj', fractions, xyz[selected])
    star = np.broadcast_to(np.arange(len(points), len(points) + len(selected))[:, None, None],
                           (len(selected), 4, 1))
    children = np.concatenate((face_nodes[selected], star), axis=2).reshape(-1, 4)
    remain = np.ones(len(tetrahedra), dtype=bool)
    remain[selected] = False
    groups = np.arange(len(tetrahedra))
    for first, second in merges:
        shared = np.intersect1d(tetrahedra[first], tetrahedra[second])
        if len(shared) != 3:
            raise ValueError('Conditioning merge does not share one triangle')
        groups[second] = first
    _, cell_ids = np.unique(np.r_[groups[remain], np.arange(len(tetrahedra), len(tetrahedra) + len(children))],
                            return_inverse=True)
    write_poly_mesh(case / 'constant/polyMesh', np.vstack((points, added)), boundary,
                    np.vstack((tetrahedra[remain], children)), cell_ids)
    with source_mesh.open('rb') as stream:
        digest = file_digest(stream, 'sha256').hexdigest()
    return {'input_sha256': digest, 'split_tetrahedra': len(selected),
            'merged_pairs_zero_based': merges, 'additional_split_zero_based': EXTRA_SPLIT if case01 else None,
            'cells': int(cell_ids.max()) + 1}
