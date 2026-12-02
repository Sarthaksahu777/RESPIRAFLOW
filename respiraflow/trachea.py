"""Phase 2 matched O-grids and checks for one cosine constriction."""

from dataclasses import dataclass
import json
import math
from pathlib import Path

import numpy as np

from .benchmark import finite
from .foam import run_tool, write_controls, write_fields
from .geometry import block_mesh, write_dictionary
from .mesh import Mesh, inlet_profile, mesh_quality, read_mesh


CASES = ('normal', 'stenotic')


@dataclass(frozen=True)
class Trachea:
    diameter_m: float
    length_m: float
    stenosis_start_m: float
    stenosis_end_m: float
    minimum_area_ratio: float
    temperature_c: float
    density_kg_m3: float
    dynamic_viscosity_pa_s: float
    mean_velocity_m_s: float
    outlet_gauge_pressure_pa: float
    pressure_planes_m: list[float]
    mesh: list[int]
    max_iterations: int
    initial_residual_limit: float
    mass_imbalance_limit_pct: float

    @classmethod
    def load(cls, path: Path):
        return cls(**json.loads(path.read_text(encoding='utf-8')))

    def __post_init__(self):
        positive = (self.diameter_m, self.length_m, self.density_kg_m3,
                    self.dynamic_viscosity_pa_s, self.mean_velocity_m_s,
                    self.initial_residual_limit, self.mass_imbalance_limit_pct)
        if not all(finite(value) and value > 0 for value in positive):
            raise ValueError('Dimensions, air properties, speed and limits must be finite and positive')
        if (not finite(self.temperature_c) or self.temperature_c <= -273.15
                or not finite(self.outlet_gauge_pressure_pa)):
            raise ValueError('Temperature and outlet pressure are invalid')
        if (len(self.pressure_planes_m) != 2 or not all(finite(value) for value in
                (*self.pressure_planes_m, self.stenosis_start_m, self.stenosis_end_m,
                 self.minimum_area_ratio))):
            raise ValueError('Specify two pressure planes, stenosis bounds and an area ratio')
        upstream, downstream = self.pressure_planes_m
        if not (0 < upstream < self.stenosis_start_m < self.stenosis_end_m
                < downstream < self.length_m and 0 < self.minimum_area_ratio < 1):
            raise ValueError('Pressure planes must bracket an interior constriction with an area ratio between 0 and 1')
        if (len(self.mesh) != 3 or any(type(n) is not int or n <= 0 for n in self.mesh)
                or self.mesh[0] < 3 or self.mesh[0] % 2 != 1):
            raise ValueError('Mesh needs [odd core >= 3, radial, axial] positive cell counts')
        if type(self.max_iterations) is not int or self.max_iterations < 2:
            raise ValueError('max_iterations must be an integer of at least 2')
        stations = self.axial_stations
        for z in (*self.sections, self.stenosis_start_m, self.stenosis_end_m):
            if not np.any(np.isclose(stations, z, atol=1e-11, rtol=0)):
                raise ValueError(f'z = {z:g} m is not an axial mesh station')

    @property
    def radius_m(self) -> float:
        return self.diameter_m / 2

    @property
    def minimum_radius_m(self) -> float:
        return self.radius_m * math.sqrt(self.minimum_area_ratio)

    @property
    def sections(self) -> tuple[float, float, float]:
        return (self.pressure_planes_m[0], (self.stenosis_start_m + self.stenosis_end_m) / 2,
                self.pressure_planes_m[1])

    @property
    def dz(self) -> float:
        return self.length_m / self.mesh[2]

    @property
    def axial_stations(self) -> np.ndarray:
        return np.arange(self.mesh[2] + 1) * self.dz

    @property
    def axial_grading(self) -> str:
        return '1'

    @property
    def meshes(self) -> dict[str, list[int]]:
        return {'matched': self.mesh}

    @property
    def faces_per_section(self) -> int:
        core, radial, _ = self.mesh
        return core * (core + 4 * radial)

    def radius(self, z, label: str) -> np.ndarray:
        z = np.asarray(z)
        if label == 'normal':
            return np.full(z.shape, self.radius_m)
        if label != 'stenotic':
            raise ValueError(f'Unknown airway: {label}')
        s = np.clip((z - self.stenosis_start_m) /
                    (self.stenosis_end_m - self.stenosis_start_m), 0, 1)
        return self.radius_m - (self.radius_m - self.minimum_radius_m) * np.sin(np.pi * s)**2


def prepare_case(case: Path, cfg: Trachea, label: str, *, quartic_inlet: bool = False) -> tuple[Mesh, dict]:
    block_mesh(case, cfg, 'matched', axial_grading=cfg.axial_grading)
    write_controls(case, cfg)
    run_tool(case, 'blockMesh')
    mesh = read_mesh(case)
    if label == 'stenotic':
        # Homothetic sections preserve inlet, outlet and full mesh connectivity.
        points = mesh.points.copy()
        points[:, :2] *= (cfg.radius(points[:, 2], label) / cfg.radius_m)[:, None]
        rows = '\n'.join(f'({x:.16g} {y:.16g} {z:.16g})' for x, y, z in points)
        write_dictionary(case / 'constant/polyMesh/points', f'{len(points)}\n(\n{rows}\n)\n', 'vectorField')
        mesh = read_mesh(case)
    log, _ = run_tool(case, 'checkMesh', '-allGeometry', '-allTopology')
    quality = mesh_quality(log)
    wall = mesh.points[np.unique(mesh.faces[mesh.patches['wall']])]
    stations = cfg.axial_stations
    if (mesh.cells != cfg.faces_per_section * cfg.mesh[2]
            or not np.allclose(np.unique(np.round(wall[:, 2], 12)), stations, rtol=0, atol=1e-11)
            or not np.allclose(np.linalg.norm(wall[:, :2], axis=1), cfg.radius(wall[:, 2], label),
                               rtol=0, atol=1e-11)):
        raise ValueError(f'{label}: generated mesh differs from the specified geometry')
    speed, area = inlet_profile(mesh, cfg, quartic=quartic_inlet)
    scale = write_fields(case, cfg, speed, area)
    (case / 'airway.foam').touch()
    return mesh, {'cells': mesh.cells, 'mesh_points': len(mesh.points), 'quality': quality,
                  'inlet_area_m2': float(area.sum()), 'inlet_profile_scale': scale}


def verify_pair(root: Path, cfg: Trachea, normal: Mesh, stenotic: Mesh,
                *, folders: tuple[str, str] = CASES) -> None:
    if (normal.patches != stenotic.patches
            or any(not np.array_equal(getattr(normal, key), getattr(stenotic, key))
                   for key in ('faces', 'owner', 'neighbour'))):
        raise ValueError('Matched grids differ in topology')
    z = normal.points[:, 2]
    unchanged = (z <= cfg.stenosis_start_m) | (z >= cfg.stenosis_end_m)
    if (not np.array_equal(z, stenotic.points[:, 2])
            or not np.array_equal(normal.points[unchanged], stenotic.points[unchanged])
            or not np.allclose(stenotic.points[:, :2],
                               normal.points[:, :2] * (cfg.radius(z, 'stenotic') / cfg.radius_m)[:, None],
                               rtol=0, atol=1e-14)):
        raise ValueError('Matched mesh points differ outside the prescribed radial mapping')
    for filename in ('0/U', '0/p', 'constant/physicalProperties', 'constant/momentumTransport',
                     'system/blockMeshDict', 'system/controlDict', 'system/fvSchemes', 'system/fvSolution'):
        if (root / folders[0] / filename).read_bytes() != (root / folders[1] / filename).read_bytes():
            raise ValueError(f'Matched case inputs differ in {filename}')
