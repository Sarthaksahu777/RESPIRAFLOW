"""Export the verified AeroPath studies for the offline React exhibit."""
import argparse
from pathlib import Path
from shutil import copyfile
import sys

import matplotlib
matplotlib.use('Agg')
from matplotlib.colors import LinearSegmentedColormap
import nibabel as nib
import numpy as np
from PIL import Image
import trimesh

from prepare_assets import render

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from respiraflow import phase6, phase12, phase13, phase14, phase15, phase19, phase20
from respiraflow.phase8_geometry import load_stl

OUT = ROOT / 'web/public/assets/research-core'
RAMPS = {
    'speed': ['#18102d', '#742a81', '#dc5373', '#f69a62', '#fff0a2'],
    'pressure': ['#440154', '#3b528b', '#21918c', '#5ec962', '#fde725'],
}
PLANES = {'axial': 2, 'coronal': 1, 'sagittal': 0}
SECTION_HALF_WIDTH_MM = 13
SECTION_OFFSET_MM = 2


def verified(path):
    result = phase12.read_json(path)
    if not result['accepted'] or not all(result['checks'].values()):
        raise ValueError(f'No accepted CFD result in {path}')
    return result


def surface_assets(folder, mesh):
    points = phase14.display_transform(mesh.vertices, mesh.bounds.mean(0))
    display = trimesh.Trimesh(points, mesh.faces, process=False)
    display.export(folder / 'full.glb', include_normals=True)
    render(display, folder / 'full.png')


def ct_assets(folder, case, ridge):
    source = phase12.SOURCE.parent.parent / f'case{case}'
    ct = nib.load(source / f'{case}_CT_HR.nii.gz')
    label = nib.load(source / f'{case}_CT_HR_label_airways.nii.gz')
    if ct.shape != label.shape or not np.allclose(ct.affine, label.affine, atol=1e-5, rtol=0):
        raise ValueError(f'Case {case} CT/label registration differs')
    ct, label = map(nib.as_closest_canonical, (ct, label))
    spacing = np.array(ct.header.get_zooms()[:3])
    centre = np.rint(nib.affines.apply_affine(np.linalg.inv(ct.affine), ridge)).astype(int)
    volume, mask = np.asanyarray(ct.dataobj), np.asanyarray(label.dataobj)
    views = {}
    for plane, axis in PLANES.items():
        horizontal, vertical = [other for other in range(3) if other != axis]
        selection = []
        for dim in range(3):
            half = round(73 / spacing[dim])
            selection.append(int(centre[dim]) if dim == axis else
                             slice(max(0, centre[dim] - half), min(ct.shape[dim], centre[dim] + half)))
        image = volume[tuple(selection)].T[::-1]
        airway = mask[tuple(selection)].T[::-1] > 0
        if not airway.any():
            raise ValueError(f'Case {case} {plane} CT view has no annotated lumen')
        dimensions = (image.shape[1], round(image.shape[0] * spacing[vertical] / spacing[horizontal]))
        gray = np.uint8(np.rint(np.clip((image.astype(float) + 1000) / 1300, 0, 1) * 255))
        Image.fromarray(gray).resize(dimensions, Image.Resampling.BILINEAR).save(folder / f'{plane}-ct.png')
        overlay = Image.new('RGBA', dimensions, (77, 236, 209, 0))
        overlay.putalpha(Image.fromarray(np.uint8(airway) * 255).resize(dimensions, Image.Resampling.NEAREST))
        overlay.save(folder / f'{plane}-mask.png')
        views[plane] = int(centre[axis])
    return {'spacing_mm': spacing.tolist(), 'views': views}


def sections(folder, rate, field, geometry, scales):
    width = SECTION_HALF_WIDTH_MM
    x, y = np.meshgrid(np.linspace(-width, width, 143), np.linspace(width, -width, 143))
    local = np.column_stack((x.ravel(), y.ravel(), np.zeros(x.size)))
    for port, info in geometry['boundaries'].items():
        normal = np.asarray(info['outward_normal'])
        center = np.asarray(info['centroid_ras_mm']) - SECTION_OFFSET_MM * normal
        transform = trimesh.geometry.plane_transform(center, normal)
        values = field.evaluate(trimesh.transform_points(local, np.linalg.inv(transform)))
        pixels = {'speed': np.linalg.norm(values[:, :3], axis=1), 'pressure': values[:, 3]}
        for kind, values in pixels.items():
            low, high = scales[kind]
            cmap = LinearSegmentedColormap.from_list(kind, RAMPS[kind])
            rgba = cmap((values - low) / (high - low), bytes=True).reshape(*x.shape, 4)
            if not np.isfinite(values).any():
                raise ValueError(f'Empty section {folder.name} {rate} {port}')
            Image.fromarray(rgba).save(folder / f'{rate}-{port}-{kind}.png')


def case_metadata(geometry, cfd, ct, runs, full):
    return {
        'flow_rates': runs,
        'full_triangles': len(full.faces),
        'domain_triangles': geometry['audit']['triangles'],
        'domain_volume_mm3': geometry['audit']['oriented_triangle_integral_mm3'],
        'ports_mm2': {name: port['area_mm2'] for name, port in geometry['boundaries'].items()},
        'cells': cfd['cells'],
        'ct': ct,
    }


def comparison_geometry(catalog):
    baseline, domain3, _, origin, axis, _, _ = phase19.baseline_geometry()
    study = phase12.read_json(phase19.OUT / 'summary.json')
    if not study['stage1_closed']:
        raise ValueError('Phase 19 must be documented before export')
    archive = phase12.read_json(phase19.OUT.parent / 'artifact-manifest.json')
    comparison = phase12.read_json(phase20.OUT / 'comparison.json')
    field_dir = OUT / 'comparison'
    field_dir.mkdir(exist_ok=True)

    def field_section(name, native, geometry, point, normal):
        verification = verified(native / 'verification.json')
        time = f'{verification["iteration"]:g}'
        for file in [native / 'verification.json', *(native / time / item for item in ('U', 'p', 'phi'))]:
            record = archive[file.relative_to(ROOT).as_posix()]
            if phase12.digest(file) != record['sha256']:
                raise ValueError(f'Archived field or verification digest differs for {file}')
        native_data = phase13.read_case(native, geometry, field_time=time)
        size = 97
        width = SECTION_HALF_WIDTH_MM
        spacing = 2 * width / size
        coordinates = np.linspace(-width + spacing / 2, width - spacing / 2, size)
        x, y = np.meshgrid(coordinates, coordinates[::-1])
        samples = np.column_stack((x.ravel(), y.ravel()))
        values = phase14.TetraField(native_data).evaluate(point + samples @ phase19.basis(normal).T)
        valid = np.flatnonzero(np.isfinite(values).all(axis=1))
        if not len(valid):
            raise ValueError(f'Empty comparison section {name}')
        speed = np.linalg.norm(values[valid, :3], axis=1)
        pressure = values[valid, 3]
        filename = f'comparison/{name}.json'
        phase14.save_asset(OUT / filename, {'size': size, 'index': valid.tolist(),
                                          'speed': speed.round(6).tolist(), 'pressure': pressure.round(6).tolist()})
        print(f'Exported comparison section {name}', flush=True)
        return filename

    def loops(mesh, point, normal):
        sections = phase19.contours(mesh, point, normal)
        if not sections or any(not polygon.is_valid or polygon.area <= 0 for polygon in sections):
            raise ValueError('Expected a valid airway section')
        return [np.round(polygon.exterior.coords, 4).tolist() for polygon in sections]

    station = origin + phase19.CENTER * axis
    variants = {'baseline': {'outline_mm': loops(baseline, station, axis)}}
    for row in study['results']:
        name = row['geometry']
        if row['flow_l_min'] != 6 or name == 'baseline':
            continue
        accepted = Path(row['case_path'])
        verified(accepted / 'verification.json')
        folder = phase19.OUT / name
        if folder / 'local-wall-mesh' in accepted.parents:
            folder /= 'local-wall-mesh'
        mesh = trimesh.load_mesh(folder / 'domain-ras-mm.off', process=False)
        metadata = phase12.read_json(folder / 'geometry.json')
        variants[name] = {
            'outline_mm': loops(mesh, station, axis),
            'minimum_area_mm2': metadata['minimum_area_mm2'],
            'area_reduction_pct': metadata['matched_station_max_reduction_pct'],
        }
    stage2 = phase12.read_json(phase20.OUT / 'geometry-and-run-status.json')
    case2 = Path(stage2['case_path'])
    verified(case2 / 'verification.json')
    case_meshes = {'02': (trimesh.load_mesh(case2 / 'domain-ras-mm.off', process=False),
                          stage2['prepared_surface']), '03': (baseline, domain3)}
    for key, (mesh, geometry) in case_meshes.items():
        inlet = geometry['boundaries']['inlet']
        normal = -np.array(inlet['outward_normal'])
        inside = np.array(inlet['centroid_ras_mm']) + SECTION_OFFSET_MM * normal
        catalog['cases'][key]['inlet_outline_mm'] = loops(mesh, inside, normal)
        catalog['cases'][key]['minimum_pre_outlet_mm2'] = comparison[f'Case {key}']['minimum_sampled_pre_outlet_area_mm2']
        native = case2 if key == '02' else phase12.DEFAULT / 'refined'
        catalog['cases'][key]['comparison_field'] = field_section(f'case{key}-6', native, geometry, inside, normal)
    catalog['narrowing']['geometry'] = variants
    catalog['narrowing']['section_from_inlet_mm'] = phase19.CENTER
    keys = ('geometry', 'flow_l_min', 'static', 'total', 'right', 'peak', 'mean', 'throat_bulk')
    catalog['narrowing']['verified'] = [
        {**{key: row[key] for key in keys},
         'comparison_field': field_section(f'{row["geometry"]}-{row["flow_l_min"]}',
                                           Path(row['case_path']), domain3, station, axis)}
        for row in study['results']
    ]


def save_catalog(catalog):
    phase14.save_asset(OUT / 'catalog.json', catalog)
    phase14.save_asset(OUT / 'manifest.json', {
        file.relative_to(OUT).as_posix(): phase12.digest(file) for file in sorted(OUT.rglob('*'))
        if file.is_file() and file.name != 'manifest.json'
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--comparison-only', action='store_true', help='Refresh the verified comparison geometry and fields')
    if parser.parse_args().comparison_only:
        catalog = phase12.read_json(OUT / 'catalog.json')
        comparison_geometry(catalog)
        save_catalog(catalog)
        return
    OUT.mkdir(exist_ok=True)
    stage2 = phase12.read_json(phase20.OUT / 'geometry-and-run-status.json')
    if stage2['status'] != 'numerically verified':
        raise ValueError('Phase 20 numerical verification has not passed')
    phase12.baseline_audit(phase12.SOURCE)
    study = phase12.read_json(phase12.DEFAULT / 'web-assets/study.json')
    reference3 = phase12.read_json(phase12.SOURCE / 'prepared/geometry-metadata.json')
    domain3 = phase12.read_json(phase12.SOURCE / 'prepared/fine/surface-audit.json')
    case2 = Path(stage2['case_path'])
    verified(case2 / 'verification.json')
    data2 = phase13.read_case(case2, stage2['prepared_surface'])
    scales = study['scale']
    scales['pressure'] = [min(scales['pressure'][0], float(data2['pressure'].min())),
                          max(scales['pressure'][1], float(data2['pressure'].max()))]
    catalog = {
        'scale': scales, 'cases': {}, 'section_offset_mm': SECTION_OFFSET_MM,
        'section_width_mm': 2 * SECTION_HALF_WIDTH_MM,
        'mesh_study': {'meshes': study['meshes'], 'changes': study['mesh_changes']},
        'conditions': {'density_kg_m3': phase6.CONFIG.density_kg_m3,
                       'dynamic_viscosity_pa_s': phase6.CONFIG.dynamic_viscosity_pa_s},
    }
    for case in (2, 3):
        folder = OUT / f'case0{case}'
        folder.mkdir(exist_ok=True)
        reference = stage2 if case == 2 else reference3
        geometry = stage2['prepared_surface'] if case == 2 else domain3
        mesh_quality = stage2['mesh'] if case == 2 else phase12.read_json(phase12.DEFAULT / 'refined/mesh-quality.json')
        if case == 2:
            with np.load(phase20.OUT / 'dominant-reconstructed-surface.npz', allow_pickle=False) as raw:
                full = trimesh.Trimesh(raw['vertices'], raw['faces'], process=False)
        else:
            full = load_stl(phase12.SOURCE / 'case03_airway_original.stl')
        surface_assets(folder, full)
        ct = ct_assets(folder, case, reference['centreline']['carina_ras_mm'])
        runs = [{'rate': 6, 'accepted': True, **phase15.compact_metrics(stage2['metrics'])}] if case == 2 else study['flows']
        catalog['cases'][f'02' if case == 2 else '03'] = case_metadata(geometry, mesh_quality, ct, runs, full)
        domain_mesh = trimesh.load_mesh((case2 if case == 2 else phase12.SOURCE / 'prepared/fine') / 'domain-ras-mm.off',
                                       process=False)
        display_vertices = phase14.display_transform(domain_mesh.vertices, domain_mesh.bounds.mean(0))
        render(trimesh.Trimesh(display_vertices, domain_mesh.faces, process=False), folder / 'domain.png')
        for run in runs:
            if not run['accepted']:
                continue
            rate = run['rate']
            native = case2 if case == 2 else phase12.DEFAULT / ('refined' if rate == 6 else f'flow-{rate}')
            result = verified(native / 'verification.json')
            run['checks'] = result['checks']
            run['residuals'] = {key: value for key, value in result['last_initial_residuals'].items() if key != 'iteration'}
            data = data2 if case == 2 else phase13.read_case(native, geometry)
            run['scale'] = {
                'speed': [0., run['peak_m_s']],
                'pressure': [float(data['pressure'].min()), float(data['pressure'].max())],
            }
            field = phase14.TetraField(data)
            sections(folder, rate, field, geometry, run['scale'])
            if case == 2:
                origin = phase14.web_geometry(folder, data, geometry, reference)
                tracks, audit = phase14.trajectories(field, data, geometry)
                if not all(audit['terminations'].get(port) for port in phase6.OUTLETS):
                    raise ValueError('Case 02 trajectories do not reach both outlet ports')
                phase14.web_flow(folder / f'flow-{rate}.json', data, tracks, origin)
                phase14.save_asset(folder / 'trajectory-audit.json', audit)
            print(f'Case 0{case} · {rate} L/min exported', flush=True)

    study19 = phase12.read_json(phase19.OUT / 'summary.json')
    if not study19['stage1_closed']:
        raise ValueError('Phase 19 must be documented before export')
    catalog['narrowing'] = {
        'verified': [{k: row[k] for k in ('geometry', 'flow_l_min', 'static', 'total', 'right')}
                     for row in study19['results']],
        'infeasible_lengths_mm': list(map(int, study19['length_gate'])),
        'unaccepted': study19['unaccepted_runs'],
    }
    for name in ('lesion-sections.png',):
        copyfile(phase19.OUT / name, OUT / name)
    for phase, name in [(19, 'stenosis_experiments'), (20, 'multicase_analysis')]:
        file = f'phase{phase}_{name}.md'
        copyfile(ROOT / 'reports' / file, OUT / file)
    comparison_geometry(catalog)
    save_catalog(catalog)


if __name__ == '__main__':
    main()
