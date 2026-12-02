"""Run and record the Phase 1 experiment."""

import argparse
from dataclasses import asdict
import json
import logging
import platform
from pathlib import Path
import re
import shutil
import sys

from .benchmark import Config, MESH_NAMES, analytical, load_config


def save_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def run_case(case: Path, config: Config, label: str) -> dict:
    import numpy as np

    from .foam import run_tool, write_controls, write_fields
    from .geometry import block_mesh
    from .measure import measure
    from .mesh import inlet_profile, mesh_quality, read_mesh

    block_mesh(case, config, label)
    write_controls(case, config)
    run_tool(case, 'blockMesh')
    mesh_log, _ = run_tool(case, 'checkMesh', '-allGeometry', '-allTopology')
    quality = mesh_quality(mesh_log)
    mesh = read_mesh(case)
    core, radial, axial = config.meshes[label]
    expected = core * (core + 4 * radial) * axial
    if mesh.cells != expected:
        raise ValueError(f'Mesh has {mesh.cells} cells, expected {expected}')
    wall_nodes = np.unique(mesh.faces[mesh.patches['wall']])
    if (not np.allclose(np.linalg.norm(mesh.points[wall_nodes, :2], axis=1),
                        config.radius_m, rtol=1e-8, atol=0)
            or not np.isclose(np.ptp(mesh.points[:, 2]), config.length_m, rtol=1e-8, atol=0)):
        raise ValueError('Mesh wall radius or axial length differs from configuration')
    speed, area = inlet_profile(mesh, config)
    scale = write_fields(case, config, speed, area)
    (case / 'pipe.foam').touch()
    log, runtime = run_tool(case, 'foamRun')
    values = measure(case, mesh, config, label, log)
    build = re.search(r'(?m)^Build\s*:\s*(14(?:-\S+)?)\s*$', log)
    if not build:
        raise ValueError('Expected OpenFOAM Foundation version 14. See foamRun.log.')
    dimensions = np.ptp(mesh.points, axis=0)
    values.update(cells=mesh.cells, mesh_points=len(mesh.points), mesh_dimensions_m=dimensions.tolist(),
                  inlet_area_m2=float(area.sum()), inlet_profile_scale=scale,
                  quality=quality, runtime_s=runtime, solver_build=build[1])
    save_json(case / 'metrics.json', values)
    logging.info('%s: %d cells, pressure drop %.6g Pa, mass imbalance %.3g%%, converged=%s',
                 label, values['cells'], values['pressure_drop_pa'], values['mass_imbalance_pct'],
                 values['converged'])
    return values


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=Path('configs/phase1.json'))
    parser.add_argument('--output', type=Path, help='New directory for a full run')
    parser.add_argument('--analytical-only', action='store_true')
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
    try:
        config = load_config(args.config)
        reference = analytical(config)
        if args.analytical_only:
            print(json.dumps(reference, indent=2))
            return 0
        if args.output is None:
            parser.error('--output is required for a CFD run')
        missing = [tool for tool in ('blockMesh', 'checkMesh', 'foamRun') if not shutil.which(tool)]
        if missing:
            raise RuntimeError(f'Missing {", ".join(missing)}. Load the FoamWin OpenFOAM 14 shell.')
        from importlib.metadata import version

        output = args.output.resolve()
        output.mkdir(parents=True, exist_ok=False)
        environment = {
            'python': platform.python_version(), 'platform': platform.platform(),
            'machine': platform.machine(), 'numpy': version('numpy'), 'matplotlib': version('matplotlib'),
            'tools': {tool: shutil.which(tool) for tool in ('blockMesh', 'checkMesh', 'foamRun')},
        }
        save_json(output / 'config.json', asdict(config))
        save_json(output / 'analytical.json', reference)
        save_json(output / 'environment.json', environment)
        results = {label: run_case(output / label, config, label) for label in MESH_NAMES}
        from .report import report

        return 0 if report(output, config, reference, results) else 2
    except (OSError, RuntimeError, ValueError, TypeError) as exc:
        logging.error('%s', exc)
        if args.output and args.output.exists():
            logging.info('Review preserved files in %s', args.output)
        return 1


if __name__ == '__main__':
    sys.exit(main())
