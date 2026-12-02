"""Validate SI inputs and evaluate the independent circular-pipe solution."""

from dataclasses import dataclass
import json
import math
from pathlib import Path


MESH_NAMES = ('coarse', 'medium', 'fine')


@dataclass(frozen=True)
class Config:
    diameter_m: float
    length_m: float
    temperature_c: float
    density_kg_m3: float
    dynamic_viscosity_pa_s: float
    mean_velocity_m_s: float
    outlet_gauge_pressure_pa: float
    pressure_planes_m: list[float]
    profile_plane_m: float
    meshes: dict[str, list[int]]
    max_iterations: int
    initial_residual_limit: float
    mass_imbalance_limit_pct: float
    medium_to_fine_limit_pct: float
    fine_pressure_error_limit_pct: float

    @property
    def radius_m(self) -> float:
        return self.diameter_m / 2

    def __post_init__(self) -> None:
        for name in ('diameter_m', 'length_m', 'density_kg_m3', 'dynamic_viscosity_pa_s',
                     'mean_velocity_m_s', 'initial_residual_limit', 'mass_imbalance_limit_pct',
                     'medium_to_fine_limit_pct', 'fine_pressure_error_limit_pct'):
            value = getattr(self, name)
            if not finite(value) or value <= 0:
                raise ValueError(f'{name} must be finite and positive')
        if not finite(self.temperature_c) or self.temperature_c <= -273.15:
            raise ValueError('temperature_c must be above absolute zero')
        if not finite(self.outlet_gauge_pressure_pa):
            raise ValueError('outlet_gauge_pressure_pa must be finite')
        if type(self.max_iterations) is not int or self.max_iterations < 2:
            raise ValueError('max_iterations must be an integer of at least 2')
        if not isinstance(self.pressure_planes_m, list) or len(self.pressure_planes_m) != 2:
            raise ValueError('pressure_planes_m must contain two planes')
        planes = [*self.pressure_planes_m, self.profile_plane_m]
        if (not all(finite(z) and 0 < z < self.length_m for z in planes)
                or planes[0] >= planes[1]):
            raise ValueError('sampling planes must be interior and pressure planes must be ordered')
        if not isinstance(self.meshes, dict) or set(self.meshes) != set(MESH_NAMES):
            raise ValueError('meshes must define coarse, medium and fine')
        previous = (0, 0, 0)
        for label in MESH_NAMES:
            cells = self.meshes[label]
            if (not isinstance(cells, list) or len(cells) != 3
                    or any(type(n) is not int or n <= p for n, p in zip(cells, previous))
                    or cells[0] % 2 != 1 or cells[0] < 3):
                raise ValueError(f'{label} requires increasing [odd core >= 3, radial, axial] counts')
            if any(not math.isclose(z / self.length_m * cells[2],
                                    round(z / self.length_m * cells[2]), abs_tol=1e-9, rel_tol=0)
                   for z in planes):
                raise ValueError(f'sampling planes must coincide with {label} axial mesh stations')
            previous = cells
        if analytical(self)['reynolds'] >= 2000:
            raise ValueError('Reynolds number must be below 2000 for this benchmark')


def finite(value: object) -> bool:
    return type(value) in (int, float) and math.isfinite(value)


def load_config(path: Path) -> Config:
    return Config(**json.loads(path.read_text(encoding='utf-8')))


def analytical(config: Config) -> dict[str, float]:
    radius = config.radius_m
    flow = math.pi * radius**2 * config.mean_velocity_m_s
    velocity = flow / (math.pi * radius**2)
    gradient = 8 * config.dynamic_viscosity_pa_s * flow / (math.pi * radius**4)
    upstream, downstream = config.pressure_planes_m
    return {
        'reynolds': config.density_kg_m3 * velocity * config.diameter_m / config.dynamic_viscosity_pa_s,
        'flow_m3_s': flow,
        'mean_velocity_m_s': velocity,
        'centreline_velocity_m_s': 2 * velocity,
        'pressure_drop_pa': gradient * (downstream - upstream),
        'pressure_gradient_pa_m': gradient,
    }


def percent_error(value: float, reference: float) -> float:
    return 100 * abs((value - reference) / reference)
