"""Run the AeroPath Case 03 geometry, mesh and engineering benchmark gates."""
import argparse
import csv
from hashlib import file_digest
from importlib.metadata import version
import json
import logging
import os
from pathlib import Path
import re
import shutil
import subprocess

from CGAL.CGAL_Polygon_mesh_processing import isotropic_remeshing
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import map_coordinates
from shapely import Polygon
import trimesh

from . import phase6
from .foam import NUMBER, run_tool, write_controls
from .mesh import mesh_quality
from .phase6_geometry import write_surface
from .phase6_conditioning import condition_case
from .phase6_proximal_geometry import cap_geometry, samples, surface_distance, write_off
from .phase8_geometry import (NAMES, PORTS, RIM_TOL, cap_surface, clip_surface, load_label,
                              load_stl, lps_ras, marker_checks, medial_paths, section_planes, section_rims,
                              surface_audit, validate_domain)

SOURCE = phase6.ROOT / 'local_data/phase8/case3/cfd_prep'
STL = 'case03_airway_original.stl'
LABEL = 'case03_airways_original.seg.nrrd'
MARKERS = 'case03_boundary_markers.json'
SCENE = 'case03_geometry_selection.mrb'
FRAME = 'RAS'
RESOLUTIONS = {'coarse': (.70, 1.10), 'fine': (.46, .74)}
MAX_DISPLACEMENT_MM = .35
MAX_AREA_CHANGE_PCT = 3.


def hashes(source):
    result = {}
    for name in (STL, LABEL, MARKERS, SCENE):
        if name == SCENE and not (source / name).exists():
            continue
        with (source / name).open('rb') as stream:
            result[name] = file_digest(stream, 'sha256').hexdigest()
    return result


def configure_foam():
    root = phase6.ROOT / '.tools/foamwin14/OpenFOAM-14'
    platform = root / 'platforms/linuxmingw-w64GccDPInt32Opt'
    if os.name == 'nt' and (platform / 'bin/checkMesh.exe').is_file():
        os.environ.update(WM_PROJECT='OpenFOAM', WM_PROJECT_VERSION='14',
                          WM_PROJECT_DIR=root.as_posix(), WM_OPTIONS=platform.name,
                          FOAM_ETC=(root / 'etc').as_posix(), FOAM_APPBIN=(platform / 'bin').as_posix(),
                          FOAM_LIBBIN=(platform / 'lib').as_posix(), FOAM_MPI='dummy', WM_MPLIB='dummy')
        os.environ['PATH'] = os.pathsep.join(str(path) for path in
                                           (platform / 'bin', platform / 'lib', platform / 'lib/dummy',
                                            os.environ['PATH']))


def source_check(directory, source):
    try:
        log, _ = run_tool(directory, 'surfaceCheck', '-checkSelfIntersection', str(source / STL))
    except RuntimeError as exc:
        return {'status': 'failed', 'detail': str(exc)}
    if 'Surface is not self-intersecting' in log:
        status = 'no intersections reported by OpenFOAM'
    elif 'Surface is self-intersecting' in log:
        status = 'intersections reported by OpenFOAM'
    else:
        status = 'no conclusive self-intersection result'
    return {'status': status, 'log': 'source-audit/surfaceCheck.log',
            'detail': [line.strip() for line in log.splitlines()
                       if re.search('intersect|illegal|bounding box|connected part|normal orientation|number of zones',
                                    line, re.I)]}


def section_plot(path, mask, origin, spacing, wall, rims, planes, *, label='Case 03', ct=None):
    figure, panels = plt.subplots(1, 3, figsize=(10, 3.4), layout='constrained')
    u, v = np.meshgrid(np.linspace(-12, 12, 145), np.linspace(-12, 12, 145))
    grid = np.column_stack((u.ravel(), v.ravel(), np.zeros(u.size)))
    for ax, name in zip(panels, PORTS, strict=True):
        plane = planes[name]
        transform = trimesh.geometry.plane_transform(plane['point_ras_mm'], plane['outward_normal'])
        world = trimesh.transform_points(grid, np.linalg.inv(transform))
        mask_slice = map_coordinates(mask, ((world - origin) / spacing).T, order=0).reshape(u.shape)
        if ct is not None:
            inverse = np.linalg.inv(ct.affine)
            ijk = world @ inverse[:3, :3].T + inverse[:3, 3]
            low = np.maximum(np.floor(ijk.min(axis=0)).astype(int)-1,0)
            high = np.minimum(np.ceil(ijk.max(axis=0)).astype(int)+2,ct.shape)
            local = tuple(slice(first,last) for first,last in zip(low,high,strict=True))
            hu = map_coordinates(np.asarray(ct.dataobj[local],dtype=float),(ijk-low).T,
                                 order=1,cval=-1024).reshape(u.shape)
            ax.imshow(hu,origin='lower',extent=(-12,12,-12,12),cmap='gray',vmin=-1000,vmax=100)
        xy = trimesh.transform_points(wall.vertices[rims[name]], transform)
        xy = np.vstack((xy, xy[0]))
        ax.contourf(u, v, mask_slice, levels=[.5, 1.5], colors=['#bad9e5'],alpha=.45 if ct is not None else 1.)
        ax.plot(*xy[:, :2].T, color='#40d7e5' if ct is not None else '#174d73', lw=1.2)
        ax.scatter(0, 0, color='#ff9b6b' if ct is not None else '#a33f21', marker='+')
        ax.set(title=name.replace('_', ' ').title(), xlabel='In-plane mm', ylabel='In-plane mm',
               aspect='equal', xlim=(-12, 12), ylim=(-12, 12))
    figure.suptitle(f'{label} sections · segmentation fill, STL rim and cut marker')
    figure.savefig(path, dpi=160)
    plt.close(figure)


def centreline_plot(path, wall, geom, *, label='Case 03'):
    figure, panels = plt.subplots(1, 2, figsize=(9, 4), layout='constrained')
    points = wall.vertices
    for ax, lateral in zip(panels, (0, 1), strict=True):
        ax.scatter(points[:, lateral], points[:, 2], s=1.4, color='#a9bac1', alpha=.40)
        for name, centreline in geom['centreline']['paths'].items():
            line = np.asarray(centreline)
            ax.plot(line[:, lateral], line[:, 2], lw=1.6, label=name.replace('_', ' '))
        for plane in geom['planes'].values():
            point, normal = [np.asarray(plane[k]) for k in ('point_ras_mm', 'outward_normal')]
            ax.quiver(point[lateral], point[2], normal[lateral], normal[2],
                      angles='xy', scale_units='xy', scale=.25, color='#812f14', width=.008)
        ridge = geom['centreline']['carina_ras_mm']
        ax.scatter(ridge[lateral], ridge[2], marker='x', s=50, color='#812f14', label='carinal ridge estimate')
        ax.set(xlabel=('RAS X (mm)' if lateral == 0 else 'RAS Y (mm)'),
               ylabel='RAS Z (mm)', aspect='equal')
    panels[1].legend(loc='upper left', fontsize=7)
    figure.suptitle(f'{label} medial paths and outward cut normals')
    figure.savefig(path, dpi=170)
    plt.close(figure)


def convergence_plot(directory):
    with (directory / 'residuals.csv').open(newline='', encoding='utf-8') as stream:
        rows = list(csv.DictReader(stream))
    if not rows:
        return
    figure, ax = plt.subplots(figsize=(7, 3.6), layout='constrained')
    for name in ('p', 'Ux', 'Uy', 'Uz'):
        entries = [(float(row['iteration']), float(row[name])) for row in rows if row[name]]
        if entries:
            iterations, values = np.asarray(entries).T
            ax.semilogy(iterations, np.where(values > 0, values, np.nan), label=name)
    ax.axhline(phase6.CONFIG.initial_residual_limit, color='#555555', ls=':', label='initial residual target')
    ax.set(xlabel='Iteration', ylabel='Initial residual', title=f'Case 03 {directory.name} benchmark')
    ax.legend(ncol=3)
    figure.savefig(directory / 'convergence.png', dpi=160)
    plt.close(figure)


def prepare_surface(case, raw_wall, raw_boundaries, planes, edge_mm, gmsh):
    case.mkdir(parents=True)
    raw_poly = write_off(case / 'raw-wall.off', raw_wall)
    poly = write_off(case / 'remeshed-wall.off', raw_wall)
    isotropic_remeshing(poly.facets(), edge_mm, poly, 5)
    poly.write_to_file(str(case / 'remeshed-wall.off'), 17)
    wall = trimesh.load_mesh(case / 'remeshed-wall.off', process=False)
    rims = section_rims(wall, planes)
    displacement = {'original_to_remeshed': surface_distance(samples(raw_wall), poly),
                    'remeshed_to_original': surface_distance(samples(wall), raw_poly)}
    if any(entry['max_mm'] > MAX_DISPLACEMENT_MM for entry in displacement.values()):
        raise ValueError(f'Remeshed wall exceeds the {MAX_DISPLACEMENT_MM} mm deviation limit: {displacement}')
    cap_planes = {name: (item['point_ras_mm'], item['outward_normal']) for name, item in planes.items()}
    points, groups = cap_geometry(case, wall, rims,
                                  lambda *args: phase6.run_gmsh(*args, gmsh),
                                  planes=cap_planes, edge_mm=edge_mm)
    domain = trimesh.Trimesh(points, np.vstack(list(groups.values())), process=False)
    audit = validate_domain(domain, case / 'domain-ras-mm.off')
    boundaries = {}
    for name in PORTS:
        xyz = points[groups[name]]
        unit_normal = np.asarray(planes[name]['outward_normal'])
        cross = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])
        twice_area = np.linalg.norm(cross, axis=1)
        area = float(twice_area.sum() / 2)
        area_change = 100 * (area / raw_boundaries[name]['area_mm2'] - 1)
        planarity = float(np.abs((xyz - planes[name]['point_ras_mm']) @ unit_normal).max())
        alignment = float(np.min((cross @ unit_normal) / twice_area))
        if abs(area_change) > MAX_AREA_CHANGE_PCT or planarity > RIM_TOL or alignment < .999999:
            raise ValueError(f'Remeshed {name} failed area, planarity or orientation checks')
        xy = wall.vertices[rims[name]]
        perimeter = float(np.linalg.norm(xy - np.roll(xy, 1, axis=0), axis=1).sum())
        boundaries[name] = {
            **planes[name], 'centroid_ras_mm': np.average(xyz.mean(1), weights=twice_area, axis=0).tolist(),
            'area_mm2': area, 'raw_area_mm2': raw_boundaries[name]['area_mm2'],
            'area_change_pct': area_change, 'perimeter_mm': perimeter,
            'equivalent_diameter_mm': float(np.sqrt(4 * area / np.pi)),
            'hydraulic_diameter_mm': 4 * area / perimeter,
            'max_plane_residual_mm': planarity, 'minimum_face_normal_alignment': alignment,
            'cap_faces': len(xyz),
        }
    write_surface(case / 'proximal-ras-mm.stl', points, groups)
    for name in PORTS:
        write_surface(case / f'{name}-ras-mm.stl', points, {name: groups[name]})
    write_surface(case / 'constant/geometry/proximal.stl', points * .001, groups)
    # Phase 6's tetrahedral mesher consumes this ordered OFF interchange in metres.
    write_off(case / 'domain.off', trimesh.Trimesh(points * .001, domain.faces, process=False))
    log, _ = run_tool(case, 'surfaceCheck', '-checkSelfIntersection', 'constant/geometry/proximal.stl')
    if not all(re.search(pattern, log) for pattern in (
            r'Surface is closed\.', r'Number of unconnected parts\s*:\s*1\b',
            r'Surface is not self-intersecting')):
        raise ValueError(f'Native surfaceCheck rejected the {case.name} surface')
    return {'wall_faces': len(wall.faces), 'audit': audit, 'boundaries': boundaries,
            'remesh_iterations': 5, 'target_edge_mm': edge_mm, 'wall_displacement_mm': displacement}


def refinement(geometry, carina, local_mm, far_mm):
    centres = [carina] + [port['centroid_ras_mm'] for port in geometry['boundaries'].values()]
    fields = []
    for index, centre in enumerate(centres, 1):
        fields += [f'Field[{index}] = Ball;',
                   *(f'Field[{index}].{axis}Center = {value*.001:.16g};'
                     for axis, value in zip('XYZ', centre, strict=True)),
                   f'Field[{index}].Radius = {(.004 if index == 1 else .0025):.16g};',
                   f'Field[{index}].Thickness = .002;', f'Field[{index}].VIn = {local_mm*.001:.16g};',
                   f'Field[{index}].VOut = {far_mm*.001:.16g};']
    fields.extend(('Field[10] = Min;', 'Field[10].FieldsList = {1,2,3,4};', 'Background Field = 10;'))
    return '\n'.join(fields)


def inspect_mesh(case, geometry):
    log, _ = run_tool(case, 'checkMesh', '-allTopology', '-allGeometry')
    mesh, patches = phase6.mesh_boundaries(case, geometry, frame='ras')
    mesh['frame'] = 'ras'
    boundary_ok = all(abs(entry['area_change_pct']) <= .01 and entry['aligned_area_fraction'] >= .999
                      for key, entry in patches.items() if key != 'wall')
    def value(pattern):
        match = re.search(pattern, log, re.I | re.M)
        if match is None:
            raise ValueError(f'Mesh statistic unavailable: {pattern}')
        return float(match[1])
    stats = {
        'cells': mesh['cells'], 'faces': len(mesh['owners']), 'patches': patches, 'patches_passed': boundary_ok,
        'regions': int(value(r'Number of regions:\s*(\d+)')),
        'minimum_cell_volume_m3': value(rf'Min volume\s*=\s*({NUMBER})'),
        'maximum_aspect_ratio': value(rf'Max aspect ratio\s*=\s*({NUMBER})'),
        'maximum_nonorthogonality_degrees': value(rf'non-orthogonality Max:\s*({NUMBER})'),
        'maximum_skewness': value(rf'Max skewness\s*=\s*({NUMBER})'),
        'native_failure_lines': [line.strip() for line in log.splitlines() if '***' in line or 'Failed' in line],
    }
    try:
        stats['native_quality_lines'] = mesh_quality(log)
        stats['accepted'] = bool(boundary_ok and stats['regions'] == 1 and stats['minimum_cell_volume_m3'] > 0)
    except RuntimeError:
        stats['accepted'] = False
    return mesh, stats


def benchmark(geometry):
    inlet = geometry['boundaries']['inlet']
    velocity = phase6.FLOW / (inlet['area_mm2'] * 1e-6)
    diameter = inlet['equivalent_diameter_mm'] * .001
    cfg = phase6.CONFIG
    return {'flow_l_min': 6., 'flow_m3_s': phase6.FLOW, 'density_kg_m3': cfg.density_kg_m3,
            'dynamic_viscosity_pa_s': cfg.dynamic_viscosity_pa_s,
            'kinematic_viscosity_m2_s': cfg.dynamic_viscosity_pa_s / cfg.density_kg_m3,
            'inlet_bulk_speed_m_s': velocity, 'inlet_area_based_diameter_mm': diameter * 1000,
            'inlet_bulk_reynolds_area_based': velocity * diameter * cfg.density_kg_m3 / cfg.dynamic_viscosity_pa_s,
            'inlet_bulk_reynolds_hydraulic': velocity * inlet['hydraulic_diameter_mm'] * .001
            * cfg.density_kg_m3 / cfg.dynamic_viscosity_pa_s}


def reports(directory, state):
    geom = state.get('geometry', {})
    source = geom.get('source_audit', {})
    markers = geom.get('markers', {})
    paths = geom.get('centreline', {})
    surfaces = state.get('surfaces', {})
    meshes = state.get('meshes', {})
    conditions = state.get('conditions', {})
    solutions = state.get('solutions', {})
    audit = [
        '# Phase 8 · AeroPath Case 03 geometry', '',
        'The marker JSON and derived geometry use RAS millimetres. The STL header and NRRD declare LPS. '
        'Coordinates are converted exactly once with (x, y, z) → (−x, −y, z), a proper rotation. '
        'Native OpenFOAM cases use RAS metres. Right is +RAS X.', '',
        '## Full STL audit', '',
        *(f'- {key}: {value}' for key, value in source.items()),
        '', 'The oriented triangle integral is an estimate when the full surface is non-manifold.', '',
        '| Marker | Inside by oriented winding | Label voxel inside | Triangle distance (mm) |',
        '| --- | --- | --- | ---: |',
        *(f'| {name} | {item["inside_by_winding"]} | {item["inside_segmentation"]} | '
          f'{item["surface_distance_mm"]:.4f} |' for name, item in markers.items()),
        '', 'The medial paths use a 26-neighbour graph of foreground voxels. Edge costs are physical lengths '
        'divided by the squared mean distance-to-background (0.5 mm floor). Starts and ends are chosen '
        'within 4 mm of each marker using distance minus twice the local radius. The tracheal fit is signed '
        'superiorly and averaged with the reference vector after a 35° agreement gate. Each outlet uses its '
        'own centreline fit (up to 7 mm on either side) signed away from the trachea. The endpoints '
        'come from each outlet component continued 4 mm inferiorly in the labelmap.', '',
        f'Estimated separating ridge in RAS mm: {paths.get("carina_ras_mm", "unavailable")}. '
        'The axial component merger locates it to the nearest slice interval. The path fork is recorded separately.', '',
        f'Native source intersection points inside all retained half-spaces: '
        f'{geom.get("native_intersection_points_in_kept_halfspaces", "unavailable")}. '
        'The raw and remeshed proximal geometry also receive independent triangle intersection tests.', '',
        'Each plane uses the supplied marker as its origin. The retained half-space is opposite the outward '
        'normal. A connected component must have one simple marker-containing rim per plane and no other open edges.',
    ]
    surface = [
        '# Phase 9 · Proximal surface', '',
        'Source vertex indexing merges exact STL coordinates. The clip weld uses eight decimal digits in mm. '
        'Rim membership tolerance is 1e-6 mm. The raw wall retains the original triangles away from the cuts. '
        'CGAL isotropic remeshing uses five iterations and is screened with two-way vertex, edge-midpoint and '
        f'face-centre distance samples (limit {MAX_DISPLACEMENT_MM} mm). Gmsh meshes each planar cap with the wall '
        f'rim fixed. Per-opening area change is limited to {MAX_AREA_CHANGE_PCT:g}%.', '',
        f'Raw capped surface audit: {geom.get("raw_domain_audit", "unavailable")}.', '',
        '| Surface | Faces | Intersections | Volume (mm³) |',
        '| --- | ---: | ---: | ---: |',
        *(f'| {name} | {item["audit"]["triangles"]} | {item["audit"]["self_intersection_pairs"]} | '
          f'{item["audit"]["oriented_triangle_integral_mm3"]:.3f} |' for name, item in surfaces.items()),
        '', '| Resolution | Patch | Area (mm²) | Centroid RAS (mm) | Outward unit normal RAS |',
        '| --- | --- | ---: | --- | --- |',
        *(f'| {name} | {patch} | {port["area_mm2"]:.3f} | '
          f'{", ".join(f"{x:.3f}" for x in port["centroid_ras_mm"])} | '
          f'{", ".join(f"{x:.5f}" for x in port["outward_normal"])} |'
          for name, item in surfaces.items() for patch, port in item['boundaries'].items()),
    ]
    mesh = [
        '# Phase 10 · Volume mesh and engineering condition', '',
        'Gmsh HXT preserves the audited boundary triangulation. Size fields refine the separating ridge, '
        'the three openings and their adjacent passages. OpenFOAM converts the physical regions and checks '
        'all topology and geometry. Positive cell volumes, one region, patch transfer and Mesh OK are required.', '',
        'Where the initial tetrahedra fail the determinant check, the Phase 6 subdivision method selects '
        'interior points with positive barycentric weights. Subdivision preserves all exterior triangles, '
        'patch names and surface coordinates. The original mesh and native check remain in the evidence. '
        'The conditioned mesh is installed as a complete replacement, so imported cell zones and sets '
        'from the original tetrahedron numbering remain with the original mesh.', '',
        '| Resolution | Accepted | Cells | Faces | Min volume (m³) | Max aspect | Max non-orthogonality (°) | Max skew |',
        '| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |',
        *(f'| {name} | {s["accepted"]} | {s["cells"]} | {s["faces"]} | {s["minimum_cell_volume_m3"]:.6g} | '
          f'{s["maximum_aspect_ratio"]:.4g} | {s["maximum_nonorthogonality_degrees"]:.4g} | '
          f'{s["maximum_skewness"]:.4g} |' for name, s in meshes.items()),
        '', *(f'- {name} patch face counts: ' + ', '.join(f'{p} {v["faces"]}' for p, v in s['patches'].items())
              for name, s in meshes.items()),
        '', 'The 6 L/min benchmark uses a uniform inward normal inlet velocity normalized to volumetric flow, '
        'equal zero kinematic gauge pressure at both outlets, pressureInletOutletVelocity for outlet velocity '
        'and rigid no-slip walls. The outlet split follows from the solution. Air density is 1.204 kg/m³ and '
        'dynamic viscosity is 1.81e-5 Pa·s. The low inlet bulk Reynolds number supports a steady laminar comparison. '
        'Junction separation and sensitivity to outlet pressure and inlet profile remain possible.', '',
        'Phase 6 incompressibleFluid settings use steadyState, SIMPLEC, one non-orthogonal correction, '
        'bounded linear-upwind momentum convection and 1e-7 initial residual targets for p and U. '
        'The iteration cap is 1500. Native pressure has units m²/s².', '',
        *(f'- {name}: inlet Reynolds {item["inlet_bulk_reynolds_area_based"]:.2f} (area diameter), '
          f'{item["inlet_bulk_reynolds_hydraulic"]:.2f} (hydraulic diameter).'
          for name, item in conditions.items()),
    ]
    ready = [
        '# Phase 11 · CFD readiness and verification', '',
        f'Execution state: **{state["status"]}**.', '',
        *(f'- {failure}' for failure in state.get('failures', [])), '',
        'This engineering benchmark is a computational research prototype. The imposed flow and outlet '
        'pressures supply no patient physiology measurements. Conservation and convergence establish numerical '
        'verification under these settings. Physical validation would require independent measurements. '
        'The two resolutions use separately remeshed surfaces within the stated tolerances. A future sensitivity '
        'study should account for surface discretization and compare additional resolutions.', '',
        'Conservation uses native signed face fluxes, including wall flux and cellwise continuity. '
        'The Phase 6 screens require global imbalance ≤0.5%, inlet flow error ≤0.01%, wall absolute flux ≤1e-10 '
        'of inlet flux, normalized cell-flux L1 ≤1e-5, positive net outlet flux, outlet backflow ≤5%, and '
        'converged terminal residuals.', '',
        '| Resolution | Iterations | Mass imbalance (%) | Wall flux (m³/s) | Pressure drop (Pa) | Right outlet (%) |',
        '| --- | ---: | ---: | ---: | ---: | ---: |',
        *(f'| {name} | {solution["iteration"]:.0f} | {solution["net_mass_imbalance_pct"]:.4g} | '
          f'{solution["wall_absolute_flux_m3_s"]:.4g} | {solution["outputs"]["static_pressure_drop_pa"]:.6f} | '
          f'{solution["outputs"]["outlet_split_pct"]["outlet_right"]:.4f} |'
          for name, solution in solutions.items() if solution['accepted']),
    ]
    if all(solutions.get(name, {}).get('accepted') for name in ('coarse', 'fine')):
        coarse, fine = (solutions[name]['outputs']['static_pressure_drop_pa'] for name in ('coarse', 'fine'))
        ready += ['', f'The fine case changed static pressure drop by {100 * (fine / coarse - 1):+.2f}% '
                  'relative to the coarse case. The benchmark supports further mesh-sensitivity study.']
    for filename, lines in zip(('phase8_geometry_report.md', 'phase9_surface_report.md',
                                'phase10_mesh_report.md', 'phase11_cfd_readiness_report.md'),
                               (audit, surface, mesh, ready), strict=True):
        (directory / filename).write_text('\n'.join(lines) + '\n', encoding='utf-8')


def run(source, output, gmsh, solve):
    configure_foam()
    prepared, results, report_dir = (output / name for name in ('prepared', 'results', 'reports'))
    for folder in (prepared, results, report_dir):
        folder.mkdir(parents=True, exist_ok=True)
    state = {'status': 'stopped', 'failures': [], 'geometry': {}, 'surfaces': {}, 'meshes': {},
             'conditions': {}, 'solutions': {}}
    geom = state['geometry']
    geom['python_dependencies'] = {name: version(name) for name in ('numpy', 'scipy', 'trimesh', 'cgal',
                                                                   'shapely', 'matplotlib', 'networkx')}
    before = hashes(source)
    phase6.save_json(prepared / 'source-hashes.json', before)
    try:
        original = load_stl(source / STL)
        geom['source_audit'] = surface_audit(original)
        geom['source_audit']['units'] = 'mm'
        native = prepared / 'source-audit'
        native.mkdir(exist_ok=True)
        geom['source_audit']['native_self_intersection'] = source_check(native, source)
        label, origin, spacing, geom['segmentation_grid'] = load_label(source / LABEL)
        raw = json.loads((source / MARKERS).read_text(encoding='utf-8-sig'))
        if (raw.get('coordinate_system'), raw.get('units')) != ('RAS', 'mm'):
            raise ValueError('Expected RAS millimetres in the marker file')
        keys = {'outlet_right': 'right_outlet', 'outlet_left': 'left_outlet'}
        markers = {key: np.array(raw[keys.get(key, key)], dtype=float) for key in NAMES}
        if any(point.shape != (3,) or not np.isfinite(point).all() for point in markers.values()):
            raise ValueError('The marker file must provide four finite 3D points')
        geom['markers'] = marker_checks(original, markers, label, origin, spacing)
        if not all(m['inside_by_winding'] and m['inside_segmentation'] for m in geom['markers'].values()):
            raise ValueError('A supplied marker failed the lumen gate')
        geom['centreline'] = medial_paths(label, origin, spacing, markers)
        geom['planes'] = planes = section_planes(markers, geom['centreline'], raw['inlet_direction'])
        wall, rims, geom['discarded_components'] = clip_surface(original, planes)
        domain, groups, boundaries = cap_surface(wall, rims, planes)
        geom['source_defects_outside_kept_halfspaces'] = [
            any(np.all((np.asarray(edge) - plane['point_ras_mm']) @ plane['outward_normal'] > RIM_TOL)
                for plane in planes.values()) for edge in geom['source_audit']['non_manifold_segments_ras_mm']]
        source_points = native / 'selfInterPoints.obj'
        if source_points.is_file():
            points = lps_ras([list(map(float, row.split()[1:4])) for row in
                              source_points.read_text().splitlines() if row.startswith('v ')])
            kept = np.logical_and.reduce([(points - plane['point_ras_mm']) @ plane['outward_normal'] <= RIM_TOL
                                          for plane in planes.values()])
            geom['native_intersection_points_in_kept_halfspaces'] = int(kept.sum())
        geom['raw_domain_audit'] = validate_domain(domain, prepared / 'raw-domain-ras-mm.off')
        geom['raw_boundaries'] = boundaries
        write_surface(prepared / 'raw-proximal-ras-mm.stl', domain.vertices, groups)
        section_plot(results / 'cut-plane-review.png', label, origin, spacing, wall, rims, planes)
        centreline_plot(results / 'centreline-review.png', wall, geom)
        for name, (edge, far) in RESOLUTIONS.items():
            case = prepared / name
            try:
                geometry = prepare_surface(case, wall, boundaries, planes, edge, gmsh)
                state['surfaces'][name] = geometry
                phase6.save_json(case / 'surface-audit.json', geometry)
                write_controls(case, phase6.CONFIG)
                phase6.tetrahedral_mesh(case, geometry, gmsh, min_size_m=edge*.001, max_size_m=far*.001,
                                        size_field=refinement(geometry, geom['centreline']['carina_ras_mm'], edge, far))
                mesh, stat = inspect_mesh(case, geometry)
                if not stat['accepted'] and stat['patches_passed'] and stat['regions'] == 1:
                    shutil.copyfile(case / 'checkMesh.log', case / 'checkMesh-initial.log')
                    phase6.save_json(case / 'mesh-quality-initial.json', stat)
                    conditioned = case / 'conditioning'
                    correction = condition_case(case / 'airway.msh', conditioned, case01=False)
                    phase6.save_json(case / 'mesh-conditioning.json', correction)
                    initial_mesh = (case / 'constant/polyMesh').resolve()
                    replacement = (conditioned / 'constant/polyMesh').resolve()
                    archived = (case / 'initial-polyMesh').resolve()
                    if not all(path.is_relative_to(case.resolve()) for path in (initial_mesh, replacement, archived)):
                        raise ValueError('Mesh installation paths must stay inside the case')
                    initial_mesh.rename(archived)
                    replacement.rename(initial_mesh)
                    mesh, stat = inspect_mesh(case, geometry)
                state['meshes'][name] = stat
                phase6.save_json(case / 'mesh-quality.json', stat)
                if not stat['accepted']:
                    raise ValueError('Mesh failed mandatory OpenFOAM acceptance checks')
                state['conditions'][name] = benchmark(geometry)
                phase6.save_json(case / 'engineering-condition.json', state['conditions'][name])
                phase6.write_fields(case)
                (case / 'airway.foam').touch()
                if solve:
                    log, duration, failure = phase6.solve(case)
                    solution = phase6.verify(case, mesh, log, True, duration, failure)
                    state['solutions'][name] = solution
                    destination = results / name
                    destination.mkdir(exist_ok=True)
                    phase6.save_json(destination / 'verification.json', solution)
                    for filename in ('foamRun.log', 'residuals.csv', 'continuity.csv', 'converged-fields.npz'):
                        if (case / filename).exists():
                            shutil.copyfile(case / filename, destination / filename)
                    convergence_plot(destination)
                    if not solution['accepted']:
                        raise ValueError('Solver output failed numerical verification')
            except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
                state['failures'].append(f'{name}: {exc}')
                logging.error('%s: %s', name, exc)
        if not state['failures']:
            state['status'] = 'numerically verified' if solve else 'mesh ready for simulation'
        elif any(entry['accepted'] for entry in state['meshes'].values()):
            state['status'] = 'at least one accepted mesh with unresolved checks'
        else:
            state['status'] = 'blocked at mesh or prepared-surface gate'
    except (OSError, RuntimeError, ValueError) as exc:
        state['status'] = 'blocked at geometry gate'
        state['failures'].append(str(exc))
        logging.error('%s', exc)
    finally:
        after = hashes(source)
        phase6.save_json(prepared / 'source-hashes-after.json', after)
        if before != after:
            state['status'] = 'source integrity failure'
            state['failures'].append('The source SHA-256 digests changed during the run')
        phase6.save_json(prepared / 'geometry-metadata.json', geom)
        phase6.save_json(results / 'pipeline-status.json', state)
        (prepared / 'reproduce.ps1').write_text(
            "param([Parameter(Mandatory=$true)][string]$Output, [switch]$MeshOnly)\n"
            "$case03Args = @('-m', 'respiraflow.phase8', '--output', $Output)\n"
            "if ($MeshOnly) { $case03Args += '--mesh-only' }\n"
            "& .\\.venv\\Scripts\\python.exe @case03Args\n"
            "exit $LASTEXITCODE\n", encoding='ascii')
        reports(report_dir, state)
        artifacts = sorted(x.relative_to(output).as_posix() for folder in (prepared, results, report_dir)
                           for x in folder.rglob('*') if x.is_file())
        (results / 'artifact-manifest.txt').write_text('\n'.join(sorted(
            [*artifacts, 'results/artifact-manifest.txt'])) + '\n', encoding='utf-8')
    return not state['failures']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=SOURCE)
    parser.add_argument('--output', type=Path, help='Fresh output root (defaults to the input directory)')
    parser.add_argument('--gmsh', type=Path, default=phase6.GMSH)
    parser.add_argument('--mesh-only', action='store_true')
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
    source = args.source.resolve()
    output = (args.output or source).resolve()
    if any((output / folder).exists() for folder in ('prepared', 'results', 'reports')):
        parser.error('Use a fresh output root to keep previous evidence intact')
    return 0 if run(source, output, args.gmsh, not args.mesh_only) else 2


if __name__ == '__main__':
    raise SystemExit(main())
