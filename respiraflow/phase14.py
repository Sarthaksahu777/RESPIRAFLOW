"""Sample and trace the computed Case 03 field on its actual tetrahedra."""
from pathlib import Path
import json
from xml.etree.ElementTree import Element, SubElement, ElementTree

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
import numpy as np
from scipy.spatial import cKDTree
from shapely import Polygon, Point, union_all
import trimesh

from . import phase6, phase8


class TetraField:
    """Linear display reconstruction with point location confined to native tetrahedra."""

    def __init__(self, data):
        self.points = data['points'] * 1000
        self.tets = data['tetrahedra']
        self.centres = data['centres'] * 1000
        vertices = self.points[self.tets]
        self.origins = vertices[:, 0]
        self.inverse = np.linalg.inv((vertices[:, 1:] - vertices[:, :1]).transpose(0, 2, 1))
        self.tree = cKDTree(self.centres)
        self.bounds = np.array([self.points.min(0), self.points.max(0)])
        cell_values = np.column_stack((data['velocity'], data['pressure']))
        distance = np.linalg.norm(vertices - self.centres[:, None, :], axis=-1)
        weights = 1 / np.maximum(distance, 1e-9)
        labels = self.tets.ravel()
        totals = np.bincount(labels, weights.ravel(), minlength=len(self.points))
        self.values = np.column_stack([
            np.bincount(labels, (weights * column[:, None]).ravel(), minlength=len(self.points)) / totals
            for column in cell_values.T])
        # Area-average written boundary values onto patch points. Wall no-slip takes precedence at rims.
        for name in (*phase8.PORTS, 'wall'):
            patch = data['patches'][name]
            idx = data['faces'][patch['slice']].ravel()
            area = np.repeat(patch['area'], 3)
            volume = np.bincount(idx, area, minlength=len(self.points))
            active = volume > 0
            values = np.column_stack((patch['u'], patch['p']))
            for component, column in enumerate(values.T):
                if name == 'wall' and component == 3:
                    continue
                if name == 'inlet' and component == 3:
                    continue
                self.values[active, component] = np.bincount(
                    idx, area * np.repeat(column, 3), minlength=len(self.points))[active] / volume[active]

    def evaluate(self, samples):
        samples = np.atleast_2d(samples)
        values = np.full((len(samples), 4), np.nan)
        pending = np.flatnonzero(((samples >= self.bounds[0] - 1e-9)
                                  & (samples <= self.bounds[1] + 1e-9)).all(axis=1))
        for count in (16, 72):
            if len(pending) == 0:
                break
            _, candidate = self.tree.query(samples[pending], k=np.arange(1, min(count, len(self.tets)) + 1))
            local = samples[pending, None, :] - self.origins[candidate]
            xyz = np.einsum('nkij,nkj->nki', self.inverse[candidate], local)
            bary = np.concatenate((1 - xyz.sum(2, keepdims=True), xyz), axis=2)
            good = (bary >= -1e-8).all(2)
            found = good.any(1)
            choice = good.argmax(1)[found]
            tet = self.tets[candidate[found, choice]]
            values[pending[found]] = np.einsum('nv,nvc->nc', bary[found, choice], self.values[tet])
            pending = pending[~found]
        return values


def trajectories(field, data, geometry):
    inlet = data['patches']['inlet']
    normal = np.asarray(geometry['boundaries']['inlet']['outward_normal'])
    centre = np.asarray(geometry['boundaries']['inlet']['centroid_ras_mm'])
    basis = trimesh.geometry.plane_transform(centre, normal)
    tri = inlet['tri'] * 1000
    cap = union_all([Polygon(x[:, :2]) for x in trimesh.transform_points(tri.reshape(-1, 3), basis).reshape(-1, 3, 3)])
    grid = np.linspace(-8, 8, 14)
    local = np.array([(x, y, 0.) for x in grid for y in grid if cap.contains(Point(x, y))
                      and cap.boundary.distance(Point(x, y)) > .55])
    seeds = trimesh.transform_points(local, np.linalg.inv(basis)) - .04 * normal
    seeded = field.evaluate(seeds)
    starts = np.column_stack((np.zeros(len(seeds)), seeds, np.linalg.norm(seeded[:, :3], axis=1)))
    active = np.flatnonzero(np.isfinite(seeded).all(1))
    xy = seeds.copy()
    time = np.zeros(len(seeds))
    paths = [[item] for item in starts]
    outcome = np.full(len(seeds), 'invalid_seed', dtype=object)
    outlet = {}
    for name in phase6.OUTLETS:
        port = geometry['boundaries'][name]
        direction, point = np.asarray(port['outward_normal']), np.asarray(port['point_ras_mm'])
        transform = trimesh.geometry.plane_transform(point, direction)
        triangles = data['patches'][name]['tri'] * 1000
        polygons = trimesh.transform_points(triangles.reshape(-1, 3), transform).reshape(-1, 3, 3)
        outlet[name] = point, direction, transform, union_all([Polygon(t[:, :2]) for t in polygons])
    outcome[active] = 'time_limit'
    for _ in range(1100):
        if not len(active):
            break
        old = xy[active]
        u = field.evaluate(old)[:, :3]
        speed = np.linalg.norm(u, axis=1)
        dt = np.minimum(.0006, .25 / np.maximum(1000 * speed, 1e-6))
        middle = field.evaluate(old + u * (500 * dt[:, None]))[:, :3]
        if np.any(~np.isfinite(middle)):
            middle = np.where(np.isfinite(middle), middle, u)
        new = old + middle * (1000 * dt[:, None])
        latest = field.evaluate(new)
        new_speed = np.linalg.norm(latest[:, :3], axis=1)
        good = np.isfinite(new_speed)
        for idx, old_point, end_point in zip(active[~good], old[~good], new[~good], strict=True):
            outcome[idx] = 'ended_inside_or_unlocated'
            for name, (point, direction, transform, poly) in outlet.items():
                a, b = (old_point - point) @ direction, (end_point - point) @ direction
                if a <= 0 < b:
                    crossing = old_point + (end_point - old_point) * (-a / (b - a))
                    plane = trimesh.transform_points(crossing[None], transform)[0]
                    if poly.covers(Point(*plane[:2])):
                        outcome[idx] = name
                        break
        kept = active[good]
        xy[kept] = new[good]
        time[kept] += dt[good]
        for idx, row in zip(kept, np.column_stack((time[kept], xy[kept], new_speed[good])), strict=True):
            paths[idx].append(row)
        active = kept[(time[kept] < .45) & (new_speed[good] > .001)]
    kept = [i for i, path in enumerate(paths) if len(path) >= 8]
    return [(np.asarray(paths[i]), str(outcome[i])) for i in kept], {
        'seeds': len(seeds), 'rendered': len(kept),
        'terminations': {str(key): int(np.sum(outcome == key)) for key in np.unique(outcome)},
    }


def slices(field, geometry):
    output = []
    coordinates = np.linspace(-10, 10, 111)
    x, y = np.meshgrid(coordinates, coordinates)
    local = np.column_stack((x.ravel(), y.ravel(), np.zeros(x.size)))
    for name in phase8.PORTS:
        info = geometry['boundaries'][name]
        n = np.asarray(info['outward_normal'])
        centre = np.asarray(info['centroid_ras_mm']) - 2 * n
        transform = trimesh.geometry.plane_transform(centre, n)
        values = field.evaluate(trimesh.transform_points(local, np.linalg.inv(transform)))
        u = values[:, :3] @ transform[:3, :3].T
        output.append((name, centre, x, y, u.reshape(*x.shape, 3), values[:, 3].reshape(x.shape)))
    return output


def vtp(path, traces):
    all_points = np.concatenate([track for track, _ in traces])
    root = Element('VTKFile', type='PolyData', version='1.0', byte_order='LittleEndian')
    poly = SubElement(root, 'PolyData')
    piece = SubElement(poly, 'Piece', NumberOfPoints=str(len(all_points)), NumberOfVerts='0',
                       NumberOfLines=str(len(traces)), NumberOfStrips='0', NumberOfPolys='0')
    data = SubElement(piece, 'PointData', Scalars='speed_m_s')
    for col, name in ((0, 'advection_time_s'), (4, 'speed_m_s')):
        SubElement(data, 'DataArray', type='Float32', Name=name, format='ascii').text = ' '.join(
            f'{x:.7g}' for x in all_points[:, col])
    points = SubElement(piece, 'Points')
    SubElement(points, 'DataArray', type='Float32', Name='RAS_mm', NumberOfComponents='3', format='ascii').text = (
        ' '.join(f'{x:.7g}' for x in all_points[:, 1:4].ravel()))
    lines = SubElement(piece, 'Lines')
    for name, labels in (('connectivity', np.arange(len(all_points))),
                         ('offsets', np.cumsum([len(track) for track, _ in traces]))):
        SubElement(lines, 'DataArray', type='Int32', Name=name, format='ascii').text = ' '.join(map(str, labels))
    ElementTree(root).write(path, encoding='utf-8', xml_declaration=True)


def display_transform(points, centre):
    offset = np.asarray(points) - centre
    return .12 * offset[..., [0, 2, 1]] * [1, 1, -1]


def web_geometry(out, data, geometry, source_geometry):
    points = data['points'] * 1000
    surface = data['faces'][len(data['neighbours']):]
    nodes, index = np.unique(surface.ravel(), return_inverse=True)
    surface_points = points[nodes]
    ref = (surface_points.min(0) + surface_points.max(0)) / 2
    markers = {key: marker['centroid_ras_mm'] for key, marker in geometry['boundaries'].items()}
    markers['carina'] = source_geometry['centreline']['carina_ras_mm']
    save_asset(out / 'geometry.json', {
        'positions': display_transform(surface_points, ref).round(5).ravel().tolist(),
        'indices': index.tolist(), 'markers': {name: display_transform(point, ref).round(5).tolist()
                                               for name, point in markers.items()},
        'ras_origin_mm': ref.tolist(), 'display_units_per_mm': .12,
    })
    return ref


def samples(data, count, seed=197):
    rng = np.random.default_rng(seed)
    probability = data['volumes'] / data['volumes'].sum()
    return rng.choice(len(probability), min(count, len(probability)), replace=False, p=probability)


def web_flow(path, data, traces, reference):
    chosen = samples(data, 5500)
    points = display_transform(data['centres'][chosen] * 1000, reference)
    velocities = np.linalg.norm(data['velocity'][chosen], axis=1)
    rows = np.column_stack((points, velocities, data['pressure'][chosen])).round(5).tolist()
    tracks = [np.column_stack((track[:, 0], display_transform(track[:, 1:4], reference), track[:, 4])).round(6).tolist()
              for track, _ in traces]
    save_asset(path, {'samples': rows, 'tracks': tracks})


def save_asset(path, content):
    path.write_text(json.dumps(content, allow_nan=False, separators=(',', ':')) + '\n', encoding='utf-8')


def _save(figure, directory, name):
    figure.savefig(directory / f'{name}.png', dpi=165, facecolor='white')
    plt.close(figure)


def figures(directory: Path, data, sections, traces, study, geometry, source_geometry):
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    figure = plt.figure(figsize=(7.4, 4.8), layout='constrained')
    view = figure.add_subplot(projection='3d')
    wall = data['patches']['wall']['tri'] * 1000
    view.add_collection3d(Poly3DCollection(wall, facecolors='#5e9da8', alpha=.69, linewidth=0))
    for name, color in zip(phase8.PORTS, ('#e6a74d', '#4979a8', '#44a287'), strict=True):
        cap = data['patches'][name]['tri'] * 1000
        view.add_collection3d(Poly3DCollection(cap, facecolors=color, linewidth=0))
        view.text(*geometry['boundaries'][name]['centroid_ras_mm'], name.replace('_', ' ').title())
    ridge = source_geometry['centreline']['carina_ras_mm']
    view.scatter(*ridge, marker='x', color='#802d17', zorder=5)
    view.text(*ridge, 'Carina')
    extent = wall.reshape(-1, 3)
    view.auto_scale_xyz(*extent.T)
    view.set_box_aspect(np.ptp(extent, axis=0))
    view.view_init(elev=14, azim=-78)
    view.set(xlabel='RAS X (mm)', ylabel='RAS Y (mm)', zlabel='RAS Z (mm)',
             title='AeroPath Case 03 · prepared proximal lumen')
    _save(figure, directory, 'geometry')
    chosen = samples(data, 12000)
    xyz = data['centres'][chosen] * 1000
    speed = np.linalg.norm(data['velocity'][chosen], axis=1)
    pressure = data['pressure'][chosen]
    scale = {'speed': Normalize(*study['scale']['speed']), 'pressure': Normalize(*study['scale']['pressure'])}
    for key, values, label, palette in (
        ('speed', speed, 'Speed (m/s)', 'magma'), ('pressure', pressure, 'Static gauge pressure (Pa)', 'viridis')):
        fig = plt.figure(figsize=(7.4, 5), layout='constrained')
        ax = fig.add_subplot(projection='3d')
        cloud = ax.scatter(*xyz.T, c=values, norm=scale[key], cmap=palette, s=2, depthshade=False)
        ax.view_init(elev=14, azim=-73)
        ax.set(xlabel='RAS X (mm)', ylabel='RAS Y (mm)', zlabel='RAS Z (mm)',
               title=f'Case 03 · {label} at 6 L/min')
        ax.set_box_aspect(np.ptp(xyz, axis=0))
        fig.colorbar(cloud, ax=ax, label=label, shrink=.7)
        _save(fig, directory, f'{key}-3d')
        fig, panels = plt.subplots(1, 3, figsize=(10.2, 3.65), layout='constrained')
        for ax, (name, _, x, y, u, p) in zip(panels, sections, strict=True):
            field = np.linalg.norm(u, axis=2) if key == 'speed' else p
            image = ax.pcolormesh(x, y, field, norm=scale[key], cmap=palette, shading='auto')
            if key == 'speed':
                step = (slice(4, -4, 10), slice(4, -4, 10))
                ax.quiver(x[step], y[step], u[:, :, 0][step], u[:, :, 1][step], color='white',
                          scale=3.5, width=.004)
            ax.set(title=name.replace('_', ' ').title(), xlabel='In-plane mm', aspect='equal')
        panels[0].set_ylabel('In-plane mm')
        fig.colorbar(image, ax=panels, label=label, shrink=.78)
        fig.suptitle('Case 03 sections at 6 L/min · planes 2 mm inside each boundary')
        _save(fig, directory, f'{key}-sections')
    fig, ax = plt.subplots(figsize=(7.4, 5), layout='constrained')
    wall = data['patches']['wall']['tri'].mean(1) * 1000
    ax.scatter(wall[:, 0], wall[:, 2], color='#bacbd4', s=1, alpha=.2)
    from matplotlib.collections import LineCollection
    for track, _ in traces:
        xy = track[:, [1, 3]]
        segment = np.stack((xy[:-1], xy[1:]), axis=1)
        curve = LineCollection(segment, cmap='magma', norm=scale['speed'], linewidth=1., alpha=.87)
        curve.set_array(track[:-1, 4])
        ax.add_collection(curve)
    for name, info in geometry['boundaries'].items():
        x, _, z = info['centroid_ras_mm']
        ax.annotate(name.replace('_', ' ').title(), (x, z), xytext=(6, 8), textcoords='offset points')
    x, _, z = source_geometry['centreline']['carina_ras_mm']
    ax.plot(x, z, '+', ms=9, color='#184c70')
    ax.set(title='Inlet-seeded trajectories · Case 03 at 6 L/min', xlabel='RAS X (mm)',
           ylabel='RAS Z (mm)', aspect='equal')
    fig.colorbar(plt.cm.ScalarMappable(norm=scale['speed'], cmap='magma'), ax=ax, label='Speed (m/s)')
    _save(fig, directory, 'streamlines')
    fig, ax = plt.subplots(figsize=(7.2, 3.8), layout='constrained')
    volume = study['meshes']
    ax.plot([item['cells'] for item in volume], [item['drop_pa'] for item in volume], 'o-', color='#286892')
    for item in volume:
        ax.annotate(item['label'], (item['cells'], item['drop_pa']), xytext=(4, 8), textcoords='offset points')
    ax.set(xlabel='Cells', ylabel='Static pressure drop (Pa)', title='Three-resolution comparison · 6 L/min')
    ax.grid(alpha=.22)
    _save(fig, directory, 'mesh-convergence')
    flow = [row for row in study['flows'] if row['accepted']]
    fig, ax = plt.subplots(figsize=(7.2, 3.8), layout='constrained')
    ax.plot([item['rate'] for item in flow], [item['drop_pa'] for item in flow], 'o-', color='#286892')
    ax.set(xlabel='Prescribed inlet flow (L/min)', ylabel='Static pressure drop (Pa)',
           title='Steady engineering flow sensitivity', xticks=[3, 6, 9])
    ax.grid(alpha=.22)
    _save(fig, directory, 'pressure-flow')
    fig, ax = plt.subplots(figsize=(7.2, 3.8), layout='constrained')
    y = np.arange(len(flow))
    right = np.array([item['right_pct'] for item in flow])
    ax.barh(y, right, color='#337ca3', label='Right outlet')
    ax.barh(y, 100 - right, left=right, color='#43a68d', label='Left outlet')
    ax.set(yticks=y, yticklabels=[f'{item["rate"]} L/min' for item in flow], xlim=(0, 100),
           xlabel='Fraction of net outlet flow (%)', title='Distribution between the two main bronchi')
    ax.legend(loc='lower center', bbox_to_anchor=(.5, -.32), ncol=2)
    _save(fig, directory, 'outlet-split')
    fig = plt.figure(figsize=(7.4, 4.8), layout='constrained')
    ax = fig.add_subplot(projection='3d')
    wall = data['patches']['wall']['tri'].mean(1) * 1000
    cloud = ax.scatter(*wall.T, c=data['wall_proxy'], cmap='cividis', s=2, depthshade=False)
    ax.set(title='First-cell wall shear diagnostic · 6 L/min', xlabel='RAS X (mm)',
           ylabel='RAS Y (mm)', zlabel='RAS Z (mm)')
    ax.view_init(elev=14, azim=-73)
    ax.set_box_aspect(np.ptp(wall, axis=0))
    fig.colorbar(cloud, ax=ax, label='Tangential shear proxy (Pa)', shrink=.7)
    _save(fig, directory, 'wall-gradient-diagnostic')
