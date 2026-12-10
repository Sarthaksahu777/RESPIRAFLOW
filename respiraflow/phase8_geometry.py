"""Audit and cut the Case 03 proximal lumen in Slicer RAS millimetres."""
import gzip
from itertools import product
from pathlib import Path
import re

import networkx as nx
import numpy as np
from scipy import ndimage, sparse
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
from shapely import Point, Polygon, constrained_delaunay_triangles
import trimesh

from .phase6_geometry import intersections

NAMES = ('inlet', 'inlet_axis_reference', 'outlet_right', 'outlet_left')
PORTS = ('inlet', 'outlet_right', 'outlet_left')
RIM_TOL = 1e-6  # mm
SECTION_FIT = 7.0  # mm of centreline on either side when available


def lps_ras(points):
    """The LPS ↔ RAS mapping is a proper rotation and its own inverse."""
    return np.asarray(points) * [-1, -1, 1]


def unit(vector):
    vector = np.asarray(vector, dtype=float)
    length = np.linalg.norm(vector)
    if not np.isfinite(length) or length == 0:
        raise ValueError('Expected a finite nonzero direction')
    return vector / length


def load_stl(path):
    if b'SPACE=LPS' not in path.read_bytes()[:80]:
        raise ValueError('Expected the original Slicer STL with explicit SPACE=LPS')
    # Weld identical STL coordinates only. Disable automatic repair and rounded welding.
    original = trimesh.load_mesh(path, process=False)
    points, index = np.unique(original.vertices, axis=0, return_inverse=True)
    return trimesh.Trimesh(lps_ras(points), index[original.faces], process=False)


def load_label(path):
    header, payload = re.split(br'\r?\n\r?\n', path.read_bytes(), maxsplit=1)
    fields = dict(line.split(':', 1) for line in header.decode('ascii').splitlines()
                  if ':' in line and not line.startswith('#'))
    fields = {key: value.strip() for key, value in fields.items()}
    expected = {'type': 'short', 'dimension': '3', 'space': 'left-posterior-superior',
                'endian': 'little', 'encoding': 'gzip', 'Segment0_LabelValue': '=1'}
    if any(fields.get(key) != value for key, value in expected.items()):
        raise ValueError('Expected the Case 03 single-segment, embedded Slicer labelmap format')
    sizes = tuple(map(int, fields['sizes'].split()))
    directions = np.array([[float(x) for x in row.split(',')]
                           for row in re.findall(r'\(([^()]+)\)', fields['space directions'])])
    origin = np.fromstring(fields['space origin'].strip('()'), sep=',')
    if directions.shape != (3, 3) or not np.array_equal(directions, np.diag(directions.diagonal())):
        raise ValueError('Expected an axis-aligned labelmap')
    label = np.frombuffer(gzip.decompress(payload), dtype='<i2').reshape(sizes, order='F')
    bounds = ndimage.find_objects(label, max_label=1)[0]
    # Keep a background voxel on each side for the distance transform.
    slices = tuple(slice(max(0, part.start - 1), min(size, part.stop + 1))
                   for part, size in zip(bounds, sizes, strict=True))
    offset = np.array([part.start for part in slices])
    spacing = lps_ras(directions.diagonal())
    return label[slices] == 1, lps_ras(origin) + spacing * offset, spacing, {
        'full_shape_ijk': sizes, 'crop_start_ijk': offset.tolist(),
        'lps_origin_mm': origin.tolist(), 'lps_voxel_directions_mm': directions.tolist(),
    }


def surface_audit(mesh):
    edges, counts = np.unique(mesh.edges_sorted, axis=0, return_counts=True)
    lengths = mesh.vertices[mesh.faces] - mesh.vertices[np.roll(mesh.faces, 1, axis=1)]
    # 1 for equilateral triangles and 0 for zero area.
    quality = 4 * np.sqrt(3) * mesh.area_faces / np.maximum((lengths**2).sum((1, 2)), 1e-300)
    return {
        'vertices': len(mesh.vertices), 'triangles': len(mesh.faces), 'bounds_ras_mm': mesh.bounds.tolist(),
        'components': int(mesh.body_count), 'boundary_edges': int(np.sum(counts == 1)),
        'non_manifold_edges': int(np.sum(counts > 2)),
        'non_manifold_segments_ras_mm': mesh.vertices[edges[counts > 2]].tolist(),
        'duplicate_triangles': int(np.sum(~mesh.unique_faces())),
        'degenerate_triangles': int(np.sum(mesh.area_faces <= 1e-12)),
        'minimum_triangle_area_mm2': float(mesh.area_faces.min()),
        'triangle_quality_min_p01_median': np.quantile(quality, [0, .01, .5]).tolist(),
        'winding_consistent': bool(mesh.is_winding_consistent),
        'oriented_triangle_integral_mm3': float(mesh.volume),
        'enclosed_volume_certified': bool(mesh.is_volume),
    }


def marker_checks(mesh, markers, mask, origin, spacing):
    result = {}
    for name, point in markers.items():
        point = np.asarray(point, dtype=float)
        _, distance, _ = trimesh.proximity.closest_point_naive(mesh, point[None, :])
        # Generalized winding number remains informative for a triangle soup with defects.
        vectors = mesh.triangles - point
        a, b, c = vectors.transpose(1, 0, 2)
        la, lb, lc = np.linalg.norm(vectors, axis=2).T
        dot = lambda x, y: np.einsum('ij,ij->i', x, y)
        angle = 2 * np.arctan2(dot(a, np.cross(b, c)),
                               la * lb * lc + dot(a, b)*lc + dot(b, c)*la + dot(c, a)*lb)
        winding = float(angle.sum() / (4 * np.pi))
        voxel = np.rint((point - origin) / spacing).astype(int)
        in_bounds = np.all((voxel >= 0) & (voxel < mask.shape))
        result[name] = {
            'point_ras_mm': point.tolist(), 'surface_distance_mm': float(distance[0]),
            'winding_number': winding,
            'inside_by_winding': bool(abs(winding - 1) <= .01 and distance[0] > RIM_TOL),
            'inside_segmentation': bool(in_bounds and mask[tuple(voxel)]),
        }
    return result


def bronchial_sections(mask, origin, spacing, markers):
    """Track both axial lumen components to their merger and slightly downstream."""
    outlets = np.array([markers[name] for name in PORTS[1:]])
    indices = np.rint((outlets - origin) / spacing).astype(int)
    z = int(indices[0, 2])
    if z != indices[1, 2]:
        raise ValueError('The Case 03 outlet markers must select the same axial slice')
    section, _ = ndimage.label(mask[:, :, z])
    ids = section[tuple(indices[:, :2].T)]
    if 0 in ids or len(set(ids)) != 2:
        raise ValueError('The outlets do not occupy distinct lumen components on their common axial slice')
    components = [section == i for i in ids]
    superior = int(np.sign(spacing[2]))

    def step(previous, k):
        current, count = ndimage.label(mask[:, :, k])
        selected = []
        for region in previous:
            overlap = np.bincount(current[region], minlength=count + 1)
            overlap[0] = 0
            if not overlap.max():
                raise ValueError('An outlet axial component could not be tracked')
            selected.append(int(overlap.argmax()))
        return selected, [current == index for index in selected]

    previous = components
    for n in range(1, int(15 / abs(spacing[2]))):
        current_ids, current = step(previous, z + n * superior)
        if current_ids[0] == current_ids[1]:
            first, second = [np.argwhere(part) * spacing[:2] + origin[:2] for part in previous]
            distances, nearest = cKDTree(second).query(first)
            pick = int(distances.argmin())
            carina = [*((first[pick] + second[nearest[pick]]) / 2),
                      origin[2] + spacing[2] * (z + (n - .5) * superior)]
            break
        previous = current
    else:
        raise ValueError('No proximal merger of the two outlet lumen components was located')
    downstream = components
    for n in range(1, int(4 / abs(spacing[2])) + 1):
        _, downstream = step(downstream, z - n * superior)
    ends = []
    for region in downstream:
        radius = ndimage.distance_transform_edt(region, sampling=abs(spacing[:2]))
        xy = np.unravel_index(radius.argmax(), region.shape)
        ends.append(origin + spacing * [*xy, z - n * superior])
    return carina, ends


def medial_paths(mask, origin, spacing, markers):
    carina, distal_anchors = bronchial_sections(mask, origin, spacing, markers)
    radius = ndimage.distance_transform_edt(mask, sampling=abs(spacing))[mask]
    index = np.full(mask.shape, -1, dtype=np.int32)
    ijk = np.argwhere(mask)
    index[mask] = np.arange(len(ijk))
    xyz = origin + ijk * spacing
    nodes = {}
    for name, point in markers.items():
        distance = np.linalg.norm(xyz - point, axis=1)
        # Snap within 4 mm of each marker to the locally medial part of its passage.
        score = np.where(distance <= 4., distance - 2 * radius, np.inf)
        node = int(score.argmin())
        if not np.isfinite(score[node]):
            raise ValueError(f'No local medial voxel for {name}')
        nodes[name] = node
    for name, point in zip(PORTS[1:], distal_anchors, strict=True):
        nodes[f'{name}_distal'] = int(index[tuple(np.rint((point - origin) / spacing).astype(int))])

    rows, cols, weights = [], [], []
    for delta in product((-1, 0, 1), repeat=3):
        if delta <= (0, 0, 0):
            continue
        target = ijk + delta
        in_bounds = ((target >= 0) & (target < mask.shape)).all(axis=1)
        first = np.flatnonzero(in_bounds)
        second = index[tuple(target[in_bounds].T)]
        hit = second >= 0
        first, second = first[hit], second[hit]
        rows.append(first)
        cols.append(second)
        # Penalize wall proximity. A small floor bounds the cost in one-voxel passages.
        mean_radius = (radius[first] + radius[second]) / 2
        weights.append(np.linalg.norm(spacing * np.array(delta)) / np.maximum(mean_radius, .5)**2)
    graph = sparse.coo_matrix((np.concatenate(weights), (np.concatenate(rows), np.concatenate(cols))),
                              shape=(len(ijk), len(ijk))).tocsr()
    start = nodes['inlet']
    _, predecessor = dijkstra(graph, directed=False, indices=start, return_predecessors=True)
    routes = {}
    for name in ('inlet_axis_reference', *PORTS[1:]):
        route = [nodes.get(f'{name}_distal', nodes[name])]
        while route[-1] != start:
            cursor = int(predecessor[route[-1]])
            if cursor < 0:
                raise ValueError(f'{name} is disconnected in the segmentation')
            route.append(cursor)
        routes[name] = np.array(route[::-1])
    upstream = routes.pop('inlet_axis_reference')[::-1]
    right, left = routes.values()
    shared = next((i for i, (a, b) in enumerate(zip(right, left)) if a != b), min(len(right), len(left)))
    if shared == min(len(right), len(left)):
        raise ValueError('The labelmap paths do not form two distinct main bronchi')
    trachea = np.r_[upstream[:-1], right[:shared]]
    inlet_gap = np.linalg.norm(xyz[trachea] - markers['inlet'], axis=1)
    if inlet_gap.min() > 4:
        raise ValueError('The inlet marker does not adjoin the common tracheal path')
    for name, route in routes.items():
        if np.linalg.norm(xyz[route] - markers[name], axis=1).min() > 4:
            raise ValueError(f'The derived {name} centreline bypasses its supplied marker')
    return {
        'paths': {'trachea': xyz[trachea].tolist(),
                  **{name: xyz[route[shared - 1:]].tolist() for name, route in routes.items()}},
        'carina_ras_mm': carina,
        'graph_path_divergence_ras_mm': xyz[trachea[-1]].tolist(),
        'carina_method': 'Nearest points of the distinct outlet axial components immediately below their merger',
        'snapped_markers_ras_mm': {name: xyz[node].tolist() for name, node in nodes.items()},
    }


def local_tangent(path, marker):
    path = np.asarray(path)
    arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    nearest = int(np.argmin(np.linalg.norm(path - marker, axis=1)))
    lo, hi = max(arc[0], arc[nearest] - SECTION_FIT), min(arc[-1], arc[nearest] + SECTION_FIT)
    if hi - lo < 4.:
        raise ValueError('Insufficient medial path length to fit a section tangent')
    sample = np.linspace(lo, hi, 29)
    smooth = np.array([np.interp(sample, arc, axis) for axis in path.T]).T
    tangent = unit((sample - sample.mean()) @ smooth)
    return tangent, [float(lo - arc[nearest]), float(hi - arc[nearest])]


def section_planes(markers, centreline, inlet_hint):
    result = {}
    for name in PORTS:
        marker = np.asarray(markers[name])
        path = centreline['paths']['trachea' if name == 'inlet' else name]
        tangent, support = local_tangent(path, marker)
        outward = -tangent if name == 'inlet' else tangent
        result[name] = {'point_ras_mm': marker.tolist(), 'path_outward_tangent': outward.tolist(),
                        'fit_support_mm': support, 'outward_normal': outward.tolist()}
    supplied = unit(np.asarray(markers['inlet_axis_reference']) - markers['inlet'])
    if supplied @ unit(inlet_hint) < .99999:
        raise ValueError('Inlet reference and supplied direction disagree')
    geometric = np.asarray(result['inlet']['outward_normal'])
    alignment = float(geometric @ supplied)
    result['inlet']['reference_angle_degrees'] = float(np.degrees(np.arccos(np.clip(alignment, -1, 1))))
    if alignment < np.cos(np.radians(35)):
        raise ValueError('Inlet reference differs from the geometric tangent by more than 35 degrees')
    result['inlet']['outward_normal'] = unit(geometric + supplied).tolist()
    for name, plane in result.items():
        if (np.asarray(centreline['carina_ras_mm']) - plane['point_ras_mm']) @ plane['outward_normal'] >= 0:
            raise ValueError(f'{name} plane does not keep the carina')
    return result


def section_rims(wall, planes):
    edges = wall.edges_sorted[trimesh.grouping.group_rows(wall.edges_sorted, require_count=1)]
    loops = {}
    for name, plane in planes.items():
        point = plane['point_ras_mm']
        normal = plane['outward_normal']
        on = np.abs((wall.vertices - point) @ normal) <= RIM_TOL
        selected = on[edges].all(axis=1)
        graph = nx.Graph()
        graph.add_edges_from(edges[selected])
        edges = edges[~selected]
        cycles = nx.cycle_basis(graph, root=min(graph) if graph else None)
        if len(cycles) != 1 or any(degree != 2 for _, degree in graph.degree()):
            raise ValueError(f'{name} has {len(cycles)} rim cycles and {len(graph)} rim vertices')
        xy = trimesh.transform_points(wall.vertices[cycles[0]],
                                      trimesh.geometry.plane_transform(point, normal))[:, :2]
        polygon = Polygon(xy)
        if not polygon.is_valid or polygon.area <= 0 or not polygon.contains(Point(0, 0)):
            raise ValueError(f'{name} section is invalid or fails to enclose the marker')
        loops[name] = cycles[0]
    if edges.size:
        raise ValueError(f'Retained wall has {len(edges)} open edges away from the sections')
    return loops


def clip_surface(original, planes):
    clipped = original
    for plane in planes.values():
        clipped = clipped.slice_plane(plane['point_ras_mm'], -np.asarray(plane['outward_normal']),
                                      process=False)
        # Slice intersections on shared edges can differ by roundoff only.
        clipped.merge_vertices(digits_vertex=8)
        clipped.remove_unreferenced_vertices()
    parts = sorted(clipped.split(only_watertight=False, repair=False), key=lambda part: -part.area)
    accepted, rejected = [], []
    for part in parts:
        try:
            accepted.append((part, section_rims(part, planes)))
        except ValueError as exc:
            rejected.append({'triangles': len(part.faces), 'area_mm2': float(part.area), 'reason': str(exc)})
    if len(accepted) != 1:
        raise ValueError(f'Expected one connected wall with three marker-containing sections, found '
                         f'{len(accepted)}. Largest candidate diagnostics: {rejected[:5]}')
    (wall, rims), = accepted
    return wall, rims, rejected


def cap_surface(wall, rims, planes):
    groups, boundaries = {'wall': wall.faces}, {}
    for name, rim in rims.items():
        point, normal = (np.asarray(planes[name][key]) for key in ('point_ras_mm', 'outward_normal'))
        xy = trimesh.transform_points(wall.vertices[rim],
                                      trimesh.geometry.plane_transform(point, normal))[:, :2]
        vertex_index = dict(zip(map(tuple, xy), rim, strict=True))
        faces = np.array([[vertex_index[tuple(x)] for x in tri.exterior.coords[:3]]
                          for tri in constrained_delaunay_triangles(Polygon(xy)).geoms])
        groups[name] = faces
        tri = wall.vertices[faces]
        cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        flip = cross @ normal < 0
        faces[flip] = faces[flip][:, [0, 2, 1]]
        area = np.linalg.norm(cross, axis=1) / 2
        boundaries[name] = {
            **planes[name], 'centroid_ras_mm': np.average(tri.mean(1), weights=area, axis=0).tolist(),
            'area_mm2': float(sum(area)), 'perimeter_mm': float(Polygon(xy).length),
            'equivalent_diameter_mm': float(np.sqrt(4 * sum(area) / np.pi)),
            'hydraulic_diameter_mm': float(4 * sum(area) / Polygon(xy).length),
            'max_plane_residual_mm': float(np.abs((tri - point) @ normal).max()),
            'minimum_face_normal_alignment': float(np.min(np.abs(cross @ normal) / (2 * area))),
            'cap_faces': len(faces),
        }
    domain = trimesh.Trimesh(wall.vertices, np.vstack(list(groups.values())), process=False)
    return domain, groups, boundaries


def validate_domain(domain, off_path: Path):
    audit = surface_audit(domain)
    if not domain.is_volume or domain.body_count != 1 or domain.euler_number != 2 or any(
            audit[key] for key in ('boundary_edges', 'non_manifold_edges', 'duplicate_triangles',
                                   'degenerate_triangles')):
        raise ValueError(f'Capped surface failed topology checks: {audit}')
    audit['self_intersection_pairs'] = intersections(domain, off_path)
    if audit['self_intersection_pairs']:
        raise ValueError(f'Capped surface has {audit["self_intersection_pairs"]} intersecting face pairs')
    return audit
