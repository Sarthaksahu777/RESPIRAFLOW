"""Prepare and run a separate, lower-cost Case B comparison for Bates et al."""
import argparse
from dataclasses import replace
from io import BytesIO
from pathlib import Path
import shutil
from zipfile import ZipFile

from CGAL.CGAL_Polygon_mesh_processing import isotropic_remeshing
import networkx as nx
import numpy as np
import trimesh

from . import phase6, phase8, phase12
from .foam import write_controls
from .geometry import write_dictionary
from .phase6_conditioning import condition_case
from .phase6_proximal_geometry import cap_geometry, samples, surface_distance, write_off
from .phase8_geometry import surface_audit, validate_domain

DATA = phase6.ROOT / 'local_data/bates2017'
DEFAULT = phase6.ROOT / 'results/case03-phase16-18/bates-case-b'
FLOW = 30 / 60000
# The exact material properties and inlet turbulence were not deposited.
CONFIG = replace(phase6.CONFIG, max_iterations=200, initial_residual_limit=1e-6)


def unpack(source, out):
    with ZipFile(source / 'europepmc.zip') as bundle:
        with ZipFile(BytesIO(bundle.read('mmc2.zip'))) as archive:
            geom = archive.read('mmc2.stl')
        (out / 'published.stl').write_bytes(geom)
        (out / 'figure3.jpg').write_bytes(bundle.read('gr3.jpg'))
        (out / 'centreline.csv').write_bytes(bundle.read('mmc5.txt'))
        inventory = {}
        for name in ('mmc2.zip', 'mmc3.zip', 'mmc4.zip'):
            with ZipFile(BytesIO(bundle.read(name))) as archive:
                inventory[name] = archive.namelist()
    return inventory


def caps(wall):
    edges = wall.edges_sorted[trimesh.grouping.group_rows(wall.edges_sorted, require_count=1)]
    graph = nx.Graph()
    graph.add_edges_from(edges)
    loops = nx.cycle_basis(graph)
    if len(loops) != 3 or any(d != 2 for _, d in graph.degree()):
        raise ValueError('The published wall must expose three simple rims')
    inlet = max(loops, key=lambda loop: wall.vertices[loop, 2].mean())
    right, left = sorted((loop for loop in loops if loop != inlet),
                         key=lambda loop: -wall.vertices[loop, 0].mean())
    rims = dict(zip(phase8.PORTS, (inlet, right, left), strict=True))
    planes = {}
    mesh_centre = wall.vertices.mean(0)
    for name, loop in rims.items():
        xyz = wall.vertices[loop]
        centre = xyz.mean(0)
        normal = np.linalg.svd(xyz-centre, full_matrices=False)[2][-1]
        normal *= np.sign((centre-mesh_centre) @ normal)
        planes[name] = (centre, normal)
    return rims, planes


def prepare(out, remesh_mm=None):
    original = trimesh.load_mesh(out / 'published.stl', process=False)
    vertices, indices = np.unique(original.vertices, axis=0, return_inverse=True)
    wall = trimesh.Trimesh(vertices*1000, indices[original.faces], process=False)
    original_audit = surface_audit(wall)
    deviation = None
    if remesh_mm is not None:
        original_poly = write_off(out / 'published-wall-mm.off', wall)
        trial = write_off(out / 'mesh-wall-mm.off', wall)
        isotropic_remeshing(trial.facets(), remesh_mm, trial, 5)
        trial.write_to_file(str(out / 'mesh-wall-mm.off'), 17)
        new_wall = trimesh.load_mesh(out / 'mesh-wall-mm.off', process=False)
        deviation = {'published_to_remeshed': surface_distance(samples(wall), trial),
                     'remeshed_to_published': surface_distance(samples(new_wall), original_poly)}
        phase6.save_json(out / 'wall-deviation.json', deviation)
        if max(row['max_mm'] for row in deviation.values()) > .35:
            raise ValueError('Remeshing departed more than the 0.35 mm geometric screen')
        wall = new_wall
    rims, planes = caps(wall)
    projected_mm = {}
    if remesh_mm is not None:
        for name, rim in rims.items():
            centre, normal = planes[name]
            height = (wall.vertices[rim] - centre) @ normal
            projected_mm[name] = float(abs(height).max())
            if projected_mm[name] > .35:
                raise ValueError('A benchmark rim requires more than 0.35 mm of planar projection')
            wall.vertices[rim] -= height[:, None]*normal
        deviation['remeshed_to_published_projected'] = surface_distance(samples(wall), original_poly)
        if deviation['remeshed_to_published_projected']['max_mm'] > .35:
            raise ValueError('The projected benchmark rim exceeds the geometric screen')
    xyz, groups = cap_geometry(out, wall, rims, lambda directory, stem, dimension:
                               phase6.run_gmsh(directory, stem, dimension, phase6.GMSH),
                               planes=planes, edge_mm=remesh_mm or .7)
    domain = trimesh.Trimesh(xyz, np.vstack(list(groups.values())), process=False)
    before_winding = domain.faces.copy()
    trimesh.repair.fix_winding(domain)
    if not np.array_equal(domain.faces[:len(wall.faces)], before_winding[:len(wall.faces)]):
        raise ValueError('Rim closure changed the published wall orientation')
    audit = validate_domain(domain, out / 'closed-mm.off')
    audit['cap_winding_repairs'] = int(np.count_nonzero(np.any(domain.faces != before_winding, axis=1)))
    boundaries = {}
    offset = 0
    for name, rows in groups.items():
        triangles = domain.vertices[domain.faces[offset:offset + len(rows)]]
        offset += len(rows)
        if name == 'wall':
            continue
        cross = np.cross(triangles[:, 1]-triangles[:, 0], triangles[:, 2]-triangles[:, 0])
        areas = np.linalg.norm(cross, axis=1)/2
        point, normal = planes[name]
        boundaries[name] = {'area_mm2': float(areas.sum()), 'outward_normal': normal.tolist(),
                            'point_mm': point.tolist(),
                            'max_plane_deviation_mm': float(abs((triangles-point) @ normal).max()),
                            'cap_faces': len(rows)}
    write_off(out / 'domain.off', trimesh.Trimesh(xyz*.001, domain.faces, process=False))
    return {'boundaries': boundaries, 'audit': audit, 'wall_faces': len(groups['wall']),
            'published_wall_audit': original_audit, 'remesh_target_mm': remesh_mm,
            'remesh_deviation_mm': deviation, 'rim_projection_mm': projected_mm}


def controls(out):
    write_controls(out, CONFIG)
    phase6.write_fields(out, flow=FLOW)
    write_dictionary(out / 'constant/momentumTransport',
        'simulationType RAS;\nRAS { model kOmegaSST; turbulence on; printCoeffs on; }\n')
    solution = out / 'system/fvSolution'
    text = solution.read_text()
    text = text.replace('solver PCG;\n        preconditioner DIC;', 'solver GAMG;\n        smoother DICGaussSeidel;')
    insert = ('"(k|omega)" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-10; relTol .05; }\n'
              '    "(k|omega)Final" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-10; relTol 0; }')
    text = text.replace('    UFinal', '    ' + insert + '\n    UFinal')
    text = text.replace('fields { p 0.9; }', 'fields { p 0.45; }')
    text = text.replace('equations { U 0.8; }', 'equations { U 0.55; k 0.5; omega 0.5; }')
    text = text.replace('consistent yes;', 'consistent no;')
    text = text.replace('residualControl {', 'residualControl { k 1e-6; omega 1e-6;')
    solution.write_text(text)
    control = out / 'system/controlDict'
    control.write_text(control.read_text().replace(f'writeInterval {CONFIG.max_iterations};', 'writeInterval 50;'))
    schemes = out / 'system/fvSchemes'
    text = schemes.read_text().replace('bounded Gauss linearUpwind grad(U)', 'bounded Gauss upwind')
    text = text.replace('    default none;\n    div(phi,U)', '    default none;\n    div(phi,k) bounded Gauss upwind;\n'
                        '    div(phi,omega) bounded Gauss upwind;\n    div(phi,U)')
    schemes.write_text(text + '\nwallDist { method meshWave; }\n')
    for name, dims, initial, inlet, wall in (
        ('k', '[0 2 -2 0 0 0 0]', '.005', 'fixedValue', 'kqRWallFunction'),
        ('omega', '[0 0 -1 0 0 0 0]', '50', 'fixedValue', 'omegaWallFunction'),
        ('nut', '[0 2 -1 0 0 0 0]', '0', 'calculated', 'nutkWallFunction')):
        outlet = 'calculated' if name == 'nut' else 'zeroGradient'
        write_dictionary(out / '0' / name, f"""dimensions {dims};
internalField uniform {initial};
boundaryField
{{
    inlet {{ type {inlet}; value uniform {initial}; }}
    outlet_right {{ type {outlet}; value uniform {initial}; }}
    outlet_left {{ type {outlet}; value uniform {initial}; }}
    wall {{ type {wall}; value uniform {initial}; }}
}}
""", 'volScalarField')


def finish(out, geometry):
    mesh, stats = phase8.inspect_mesh(out, geometry)
    phase6.save_json(out / 'mesh-quality-initial.json', stats)
    if not stats['accepted'] and stats['regions'] == 1 and stats['patches_passed']:
        shutil.copyfile(out / 'checkMesh.log', out / 'checkMesh-initial.log')
        correction = condition_case(out / 'airway.msh', out / 'conditioning', case01=False)
        phase6.save_json(out / 'mesh-conditioning.json', correction)
        paths = [(out / item).resolve() for item in ('constant/polyMesh', 'initial-polyMesh', 'conditioning/constant/polyMesh')]
        if not all(path.is_relative_to(out) for path in paths):
            raise ValueError('Invalid mesh installation path')
        native, archive, replacement = paths
        native.rename(archive)
        replacement.rename(native)
        mesh, stats = phase8.inspect_mesh(out, geometry)
    phase6.save_json(out / 'mesh-quality.json', stats)
    if not stats['accepted']:
        raise ValueError('Benchmark mesh failed mandatory checks. See logs.')
    solve(out, stats)


def solve(out, stats):
    (out / 'benchmark.foam').touch()
    log, elapsed, failure = phase6.solve(out)
    history, _ = phase6.write_solver_history(out, log)
    phase8.convergence_plot(out)
    phase6.save_json(out / 'run-status.json', {'failure': failure, 'solver_seconds': elapsed,
        'last_logged_residuals': history[-1] if history else None, 'mesh': stats,
        'solver_reported_convergence': 'SIMPLE solution converged' in log})
    if failure:
        raise RuntimeError(failure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=DATA)
    parser.add_argument('--output', type=Path, default=DEFAULT)
    parser.add_argument('--remesh-mm', type=float)
    parser.add_argument('--surface-case', type=Path, help='Reuse a prepared planar-rim surface for the finer trial')
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True)
    phase8.configure_foam()
    if args.surface_case:
        if args.remesh_mm is not None:
            parser.error('The surface-case option reuses an existing surface')
        for key in ('geometry.json', 'domain.off', 'centreline.csv', 'figure3.jpg', 'provenance.json'):
            shutil.copyfile(args.surface_case / key, out / key)
        geometry = phase12.read_json(out / 'geometry.json')
        controls(out)
        phase6.tetrahedral_mesh(out, geometry, phase6.GMSH, min_size_m=.00055, max_size_m=.00125,
                               size_field='Mesh.MeshSizeExtendFromBoundary = 1;')
        finish(out, geometry)
        return
    inventory = unpack(args.source, out)
    phase6.save_json(out / 'provenance.json', {'doi': '10.1016/j.dib.2016.11.091',
        'license_article_and_associated_material': 'CC BY 4.0',
        'archive_url': 'https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5144758/supplementaryFiles',
        'archive_sha256': phase12.digest(args.source / 'europepmc.zip'),
        'stl_sha256': phase12.digest(out / 'published.stl'), 'nested_zip_members': inventory})
    geometry = prepare(out, args.remesh_mm)
    phase6.save_json(out / 'geometry.json', geometry)
    controls(out)
    phase6.tetrahedral_mesh(out, geometry, phase6.GMSH, min_size_m=.00078, max_size_m=.0019)
    finish(out, geometry)


if __name__ == '__main__':
    main()
