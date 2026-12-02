"""Run the matched Phase 2 idealised airway comparison."""

import argparse
from dataclasses import asdict
from importlib.metadata import version
import logging
from pathlib import Path
import platform
import shutil

import numpy as np

from .__main__ import save_json
from .foam import run_tool
from .phase2_measure import measure_trachea
from .phase2_report import report
from .trachea import CASES, Trachea, prepare_case, verify_pair


def environment() -> dict:
    paths = {tool: shutil.which(tool) for tool in ('blockMesh', 'checkMesh', 'foamRun')}
    missing = [tool for tool, path in paths.items() if path is None]
    if missing:
        raise RuntimeError(f'Missing {", ".join(missing)}. Load the OpenFOAM 14 environment.')
    return {'python': platform.python_version(), 'platform': platform.platform(),
            'machine': platform.machine(), 'numpy': version('numpy'),
            'matplotlib': version('matplotlib'), 'tools': paths}


def finish(output: Path, cfg: Trachea, results: dict, runtime: dict) -> bool:
    normal, stenotic = (results[label] for label in CASES)
    checks = {
        'matched_inputs_and_valid_meshes': True,
        'matched_solver_build': normal['solver_build'] == stenotic['solver_build'],
        'configured_throat_area_ratios': all(
            np.isclose(result['throat_to_upstream_area_ratio'], ratio, rtol=0, atol=1e-9)
            and np.isclose(result['minimum_interior_area_m2'], result['sections']['throat']['area_m2'],
                           rtol=0, atol=1e-12)
            for result, ratio in ((normal, 1), (stenotic, cfg.minimum_area_ratio))),
    }
    for label, result in results.items():
        checks.update({
            f'{label}_convergence': result['converged'],
            f'{label}_mass_balance': result['mass_imbalance_pct'] <= cfg.mass_imbalance_limit_pct,
            f'{label}_flow_rate_and_wall_flux': (
                result['target_flow_error_pct'] <= cfg.mass_imbalance_limit_pct
                and result['max_plane_flow_error_pct'] <= cfg.mass_imbalance_limit_pct
                and result['wall_absolute_flow_m3_s'] <= 1e-12 * result['inlet_flow_m3_s']),
        })
    checks = {name: bool(passed) for name, passed in checks.items()}
    save_json(output / 'verification.json', checks)
    report(output, cfg, results, checks, runtime)
    return all(checks.values())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=Path('configs/phase2.json'))
    parser.add_argument('--output', type=Path, required=True, help='New run directory')
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
    try:
        cfg = Trachea.load(args.config)
        runtime = environment()
        output = args.output.resolve()
        output.mkdir(parents=True, exist_ok=False)
        save_json(output / 'config.json', asdict(cfg))
        save_json(output / 'environment.json', runtime)
        meshes, results = {}, {}
        for label in CASES:
            meshes[label], results[label] = prepare_case(output / label, cfg, label)
        verify_pair(output, cfg, meshes['normal'], meshes['stenotic'])
        for label in CASES:
            case = output / label
            log, elapsed = run_tool(case, 'foamRun')
            result = results[label]
            result.update(measure_trachea(case, meshes[label], cfg, label, log), runtime_s=elapsed)
            save_json(case / 'metrics.json', result)
            logging.info('%s: Δp %.6g Pa, mass imbalance %.3g%%, converged=%s',
                         label, result['pressure_drop_pa'], result['mass_imbalance_pct'], result['converged'])
        return 0 if finish(output, cfg, results, runtime) else 2
    except (OSError, ValueError, RuntimeError, TypeError) as exc:
        logging.error('%s', exc)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
