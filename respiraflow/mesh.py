"""Read the generated hexahedral mesh and integrate over its planar faces."""

from dataclasses import dataclass
from pathlib import Path
import re

import numpy as np

from .benchmark import Config
from .foam import PATCHES, patch_body, read_foam, read_list


@dataclass
class Mesh:
    points: np.ndarray
    faces: np.ndarray
    owner: np.ndarray
    neighbour: np.ndarray
    patches: dict[str, slice]

    @property
    def cells(self) -> int:
        return int(self.owner.max()) + 1

    @property
    def face_points(self) -> np.ndarray:
        return self.points[self.faces]


def read_mesh(case: Path) -> Mesh:
    path = case / 'constant/polyMesh'
    points = read_list(read_foam(path / 'points'), 3)
    faces = read_list(re.sub(r'(?m)\b4\s*\(', '(', read_foam(path / 'faces')), 4, int)
    owner = read_list(read_foam(path / 'owner'), dtype=int)
    neighbour = read_list(read_foam(path / 'neighbour'), dtype=int)
    boundary = read_foam(path / 'boundary')
    if not re.match(r'\s*3\s*\(', boundary):
        raise ValueError('Expected exactly three boundary patches')
    patches = {}
    for name in PATCHES:
        properties = patch_body(boundary, name)
        start = int(re.search(r'\bstartFace\s+(\d+);', properties)[1])
        count = int(re.search(r'\bnFaces\s+(\d+);', properties)[1])
        patches[name] = slice(start, start + count)
        if count == 0:
            raise ValueError(f'Mesh patch {name} is empty')
    if (len(owner) != len(faces) or patches['inlet'].start != len(neighbour)
            or patches['outlet'].start != patches['inlet'].stop
            or patches['wall'].start != patches['outlet'].stop
            or patches['wall'].stop != len(faces)):
        raise ValueError('OpenFOAM face counts or patch layout are inconsistent')
    return Mesh(points, faces, owner, neighbour, patches)


def face_quadrature(quads: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return 2nd-order triangle quadrature locations, unsigned weights and axial areas."""
    triangles = quads[:, [[0, 1, 2], [0, 2, 3]]]
    area_vectors = np.cross(triangles[:, :, 1] - triangles[:, :, 0],
                            triangles[:, :, 2] - triangles[:, :, 0]) / 2
    barycentric = np.full((3, 3), 1 / 6)
    np.fill_diagonal(barycentric, 2 / 3)
    positions = np.einsum('ij,ftjk->ftik', barycentric, triangles)
    weights = np.broadcast_to(np.linalg.norm(area_vectors, axis=-1)[..., None] / 3,
                              positions.shape[:-1])
    return positions, weights, area_vectors[:, :, 2].sum(axis=1)


def inlet_profile(mesh: Mesh, config: Config) -> tuple[np.ndarray, np.ndarray]:
    positions, weights, signed_area = face_quadrature(mesh.face_points[mesh.patches['inlet']])
    if np.any(signed_area >= 0):
        raise ValueError('Inlet faces must point upstream')
    radius_squared = np.sum(positions[..., :2] ** 2, axis=-1)
    axial_velocity = 2 * config.mean_velocity_m_s * (1 - radius_squared / config.radius_m**2)
    area = weights.sum(axis=(1, 2))
    face_velocity = (axial_velocity * weights).sum(axis=(1, 2)) / area
    return face_velocity, area


def mesh_quality(log: str) -> list[str]:
    if 'Mesh OK.' not in log or re.search(r'Failed \d+ mesh checks', log):
        raise RuntimeError('checkMesh did not confirm mesh validity')
    attributes = ('bounding box', 'aspect ratio', 'cell volume', 'non-orthogonality',
                  'skewness', 'pyramids', 'Number of regions')
    return [line.strip() for line in log.splitlines()
            if any(term.lower() in line.lower() for term in attributes)]
