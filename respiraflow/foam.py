"""OpenFOAM 14 case dictionaries, ASCII field parsing and native execution."""

import logging
from pathlib import Path
import re
import shutil
import subprocess
from time import perf_counter

import numpy as np

from .benchmark import Config, analytical
from .geometry import write_dictionary


NUMBER = r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?'
PATCHES = ('inlet', 'outlet', 'wall')


def read_foam(path: Path) -> str:
    text = re.sub(r'/\*.*?\*/|//[^\n]*', '', path.read_text(encoding='ascii'), flags=re.S)
    if not re.search(r'\bformat\s+ascii\s*;', text):
        raise ValueError(f'Expected an ASCII OpenFOAM file at {path}')
    return re.sub(r'^\s*FoamFile\s*\{[^}]*\}', '', text, count=1).strip()


def read_list(text: str, components: int = 1, dtype: type = float) -> np.ndarray:
    match = re.fullmatch(r'\s*(\d+)\s*\((.*)\)\s*;?\s*', text, re.S)
    if not match:
        raise ValueError('Expected a counted OpenFOAM list')
    count = int(match[1])
    values = np.fromstring(match[2].replace('(', ' ').replace(')', ' '), sep=' ', dtype=dtype)
    if values.size != count * components or not np.isfinite(values).all():
        raise ValueError('OpenFOAM list length or values are invalid')
    return values.reshape(count, components) if components > 1 else values


def patch_body(text: str, name: str) -> str:
    match = re.search(rf'(?m)^\s*{re.escape(name)}\s*\{{', text)
    if not match:
        raise ValueError(f'Missing OpenFOAM patch {name}')
    start = match.end()
    depth = 1
    for brace in re.compile(r'[{}]').finditer(text, start):
        depth += 1 if brace[0] == '{' else -1
        if depth == 0:
            return text[start:brace.start()]
    raise ValueError(f'Unclosed OpenFOAM patch {name}')


def read_field(text: str, key: str, count: int, components: int = 1) -> np.ndarray:
    match = re.search(rf'(?m)^\s*{key}\s+(uniform|nonuniform)\s+([^;]*);', text)
    if not match:
        raise ValueError(f'Missing written field {key}')
    if match[1] == 'uniform':
        values = np.array([float(value) for value in re.findall(NUMBER, match[2])])
        if values.size != components or not np.isfinite(values).all():
            raise ValueError(f'Unexpected uniform field {key}')
        return np.full(count, values[0]) if components == 1 else np.tile(values, (count, 1))
    values = read_list(re.sub(r'^List<\w+>\s*', '', match[2].strip()), components)
    if len(values) != count:
        raise ValueError(f'{key} has {len(values)} entries, expected {count}')
    return values


def write_controls(case: Path, cfg: Config) -> None:
    write_dictionary(case / 'system/controlDict', f"""
application foamRun;
solver incompressibleFluid;
startFrom startTime;
startTime 0;
stopAt endTime;
endTime {cfg.max_iterations};
deltaT 1;
writeControl timeStep;
writeInterval {cfg.max_iterations};
writeFormat ascii;
writePrecision 15;
writeCompression off;
runTimeModifiable false;
""")
    write_dictionary(case / 'constant/physicalProperties', f"""
viscosityModel constant;
nu {cfg.dynamic_viscosity_pa_s / cfg.density_kg_m3:.16g};
""")
    write_dictionary(case / 'constant/momentumTransport', 'simulationType laminar;\n')
    write_dictionary(case / 'system/fvSchemes', """
ddtSchemes { default steadyState; }
gradSchemes { default Gauss linear; }
divSchemes
{
    default none;
    div(phi,U) bounded Gauss linearUpwind grad(U);
    div((nuEff*dev2(T(grad(U))))) Gauss linear;
}
laplacianSchemes { default Gauss linear corrected; }
interpolationSchemes { default linear; }
snGradSchemes { default corrected; }
""")
    write_dictionary(case / 'system/fvSolution', f"""
solvers
{{
    p
    {{
        solver PCG;
        preconditioner DIC;
        tolerance 1e-11;
        relTol 0.01;
    }}
    pFinal {{ $p; relTol 0; }}
    U
    {{
        solver smoothSolver;
        smoother symGaussSeidel;
        tolerance 1e-11;
        relTol 0.01;
    }}
    UFinal {{ $U; relTol 0; }}
}}
SIMPLE
{{
    consistent yes;
    momentumPredictor yes;
    nNonOrthogonalCorrectors 1;
    residualControl {{ p {cfg.initial_residual_limit}; U {cfg.initial_residual_limit}; }}
}}
relaxationFactors
{{
    fields {{ p 0.9; }}
    equations {{ U 0.8; }}
}}
""")


def write_fields(case: Path, cfg: Config, inlet_speed_m_s: np.ndarray, inlet_area_m2: np.ndarray) -> float:
    reference_speed = cfg.mean_velocity_m_s
    target = analytical(cfg)['flow_m3_s']
    scale = target / float(inlet_speed_m_s @ inlet_area_m2)
    rows = '\n'.join(f'(0 0 {value * scale:.16g})' for value in inlet_speed_m_s)
    write_dictionary(case / '0/U', f"""
dimensions [0 1 -1 0 0 0 0];
internalField uniform (0 0 {reference_speed:.16g});
boundaryField
{{
    inlet
    {{
        type fixedValue;
        value nonuniform List<vector>
        {len(inlet_speed_m_s)}
        (
{rows}
        );
    }}
    outlet {{ type zeroGradient; }}
    wall {{ type noSlip; }}
}}
""", 'volVectorField')
    pressure = cfg.outlet_gauge_pressure_pa / cfg.density_kg_m3
    write_dictionary(case / '0/p', f"""
dimensions [0 2 -2 0 0 0 0];
internalField uniform {pressure:.16g};
boundaryField
{{
    inlet {{ type zeroGradient; }}
    outlet {{ type fixedValue; value uniform {pressure:.16g}; }}
    wall {{ type zeroGradient; }}
}}
""", 'volScalarField')
    return scale


def run_tool(case: Path, name: str, *args: str) -> tuple[str, float]:
    executable = shutil.which(name)
    if executable is None:
        raise RuntimeError(f'{name} is unavailable. Load the FoamWin OpenFOAM 14 shell and retry.')
    log = case / f'{name}.log'
    logging.info('%s in %s (log %s)', name, case.name, log)
    start = perf_counter()
    with log.open('w', encoding='utf-8') as stream:
        result = subprocess.run([executable, *args], cwd=case, stdout=stream,
                                stderr=subprocess.STDOUT, check=False)
    elapsed = perf_counter() - start
    output = log.read_text(encoding='utf-8', errors='replace')
    if result.returncode:
        raise RuntimeError(f'{name} exited with code {result.returncode}. See {log}.')
    return output, elapsed


def latest_fields(case: Path) -> Path:
    times = [p for p in case.iterdir() if p.is_dir() and re.fullmatch(NUMBER, p.name)
             and float(p.name) > 0]
    if not times:
        raise RuntimeError(f'No solver-written iteration in {case}')
    return max(times, key=lambda p: float(p.name))
