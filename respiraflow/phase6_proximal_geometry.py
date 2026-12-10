"""Clip and remesh the trachea and proximal main bronchi in AeroPath Case 01."""
from pathlib import Path

from CGAL.CGAL_AABB_tree import AABB_tree_Polyhedron_3_Facet_handle
from CGAL.CGAL_Kernel import Point_3
from CGAL.CGAL_Polygon_mesh_processing import does_self_intersect, isotropic_remeshing
from CGAL.CGAL_Polyhedron_3 import Polyhedron_3
import networkx as nx
import nibabel as nib
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree
from shapely import Polygon
import trimesh

from .foam import run_tool
from .phase6_geometry import STL, intersections, write_surface

# Points and outward directions in LPS, in mm and dimensionless, respectively.
PLANES = {
    'inlet': ((4, -172, -116), (.20, -.61, .77)),
    'outlet_right': ((-19, -147, -191), (-.80, .04, -.60)),
    'outlet_left': ((10, -144, -208), (.44, .10, -.89)),
}
# Sampled two-way distance screen, below one in-plane CT voxel.
SURFACE_TOLERANCE_MM = .50
EDGE_MM = .50


def write_off(path: Path, mesh) -> Polyhedron_3:
    with path.open('w', encoding='ascii') as stream:
        stream.write(f'OFF\n{len(mesh.vertices)} {len(mesh.faces)} 0\n')
        np.savetxt(stream, mesh.vertices, fmt='%.17g')
        np.savetxt(stream, mesh.faces, fmt='3 %d %d %d')
    poly = Polyhedron_3(str(path))
    if poly.size_of_facets() != len(mesh.faces):
        raise ValueError(f'Could not load all facets from {path}')
    return poly


def openings(wall) -> dict:
    edges = wall.edges_sorted[trimesh.grouping.group_rows(wall.edges_sorted, require_count=1)]
    loops = {}
    for name, (point, direction) in PLANES.items():
        n = np.asarray(direction) / np.linalg.norm(direction)
        on_plane = np.abs((wall.vertices - point) @ n) < 1e-5
        selected = on_plane[edges].all(axis=1)
        graph = nx.Graph()
        graph.add_edges_from(edges[selected])
        edges = edges[~selected]
        cycles = nx.cycle_basis(graph, root=min(graph) if graph else None)
        if len(cycles) != 1 or any(d != 2 for _, d in graph.degree()):
            raise ValueError(f'{name} must have exactly one simple rim')
        loops[name] = cycles[0]
    if edges.size:
        raise ValueError('The wall has unassigned open edges')
    return loops


def samples(wall) -> np.ndarray:
    return np.vstack((wall.vertices, wall.triangles_center, wall.vertices[wall.edges_unique].mean(axis=1)))


def surface_distance(points: np.ndarray, target: Polyhedron_3) -> dict:
    tree = AABB_tree_Polyhedron_3_Facet_handle(target.facets())
    tree.accelerate_distance_queries()
    d = np.sqrt(np.fromiter((tree.squared_distance(Point_3(*point)) for point in points),
                           dtype=float, count=len(points)))
    return {'samples': len(d), 'max_mm': float(d.max()), 'p95_mm': float(np.quantile(d, .95))}


def read_msh2(path: Path) -> tuple[np.ndarray, list[tuple[int, int, list[int]]]]:
    """Read the planar cap elements from the ASCII MSH2 interchange."""
    with path.open(encoding='ascii') as stream:
        for line in stream:
            if line.strip() == '$Nodes':
                break
        nodes = {}
        for _ in range(int(next(stream))):
            index, *xyz = next(stream).split()
            nodes[int(index)] = tuple(map(float, xyz))
        for line in stream:
            if line.strip() == '$Elements':
                break
        labels = {node: index for index, node in enumerate(nodes)}
        elements = []
        for _ in range(int(next(stream))):
            _, kind, tags, *row = map(int, next(stream).split())
            if kind == 2:
                elements.append((kind, row[0], [labels[node] for node in row[tags:]]))
    return np.asarray(list(nodes.values())), elements


def cap_geometry(case: Path, wall, loops: dict, gmsh_run, *, planes=PLANES, edge_mm=EDGE_MM) -> tuple[np.ndarray, dict]:
    commands = [
        'Mesh.MshFileVersion = 2.2;',
        'Mesh.Algorithm = 6;',
        f'Mesh.MeshSizeMin = {edge_mm};',
        f'Mesh.MeshSizeMax = {edge_mm};',
    ]
    # Planar cap meshing in millimetres keeps the wall's rim nodes and inserts interior nodes.
    for patch_id, (name, loop) in enumerate(loops.items(), 1):
        point, direction = planes[name]
        transform = trimesh.geometry.plane_transform(point, direction)
        xy = trimesh.transform_points(wall.vertices[loop], transform)[:, :2]
        if not Polygon(xy).is_valid:
            raise ValueError(f'Invalid projected rim polygon on {name}')
        ids = np.arange(1, len(loop) + 1) + 1000 * patch_id
        for node, xyz in zip(ids, wall.vertices[loop], strict=True):
            commands.append(f'Point({node}) = {{{xyz[0]:.17g},{xyz[1]:.17g},{xyz[2]:.17g},{edge_mm}}};')
        for node, successor in zip(ids, np.roll(ids, -1), strict=True):
            commands.append(f'Line({node}) = {{{node},{successor}}};')
        lines = ','.join(map(str, ids))
        commands.extend((f'Transfinite Curve {{{lines}}} = 2;', f'Curve Loop({patch_id}) = {{{lines}}};',
                         f'Plane Surface({patch_id}) = {{{patch_id}}};',
                         f'Physical Surface("{name}", {patch_id}) = {{{patch_id}}};'))
    (case / 'caps.geo').write_text('\n'.join(commands) + '\n', encoding='ascii')
    gmsh_run(case, 'caps', '2')
    points, elements = read_msh2(case / 'caps.msh')
    allowed = np.concatenate([np.asarray(loop) for loop in loops.values()])
    distance, nearest = cKDTree(wall.vertices[allowed]).query(points)
    rim = distance < 1e-7
    labels = np.empty(len(points), dtype=int)
    labels[rim] = allowed[nearest[rim]]
    labels[~rim] = np.arange(len(wall.vertices), len(wall.vertices) + (~rim).sum())
    all_points = np.vstack((wall.vertices, points[~rim]))
    groups = {'wall': wall.faces}
    for patch_id, (name, (_, direction)) in enumerate(planes.items(), 1):
        faces = labels[np.asarray([face for _, patch, face in elements if patch == patch_id])]
        xyz = all_points[faces]
        backwards = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0]) @ direction < 0
        faces[backwards] = faces[backwards][:, [0, 2, 1]]
        groups[name] = faces
    return all_points, groups


def plot_cut_planes(case: Path, ct, label, affine, wall, rims: dict) -> None:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    grid = np.linspace(-18, 18, 145)
    u, v = np.meshgrid(grid, grid)
    local = np.column_stack((u.ravel(), v.ravel(), np.zeros(u.size)))
    inverse_affine = np.linalg.inv(affine)
    figure, panels = plt.subplots(1, 3, figsize=(10.3, 3.7), layout='constrained')
    for ax, (name, rim) in zip(panels, rims.items(), strict=True):
        _, direction = PLANES[name]
        rim_lps = wall.vertices[rim]
        transform = trimesh.geometry.plane_transform(rim_lps.mean(axis=0), direction)
        outline = trimesh.transform_points(rim_lps, transform)
        world = trimesh.transform_points(local, np.linalg.inv(transform))
        ijk = nib.affines.apply_affine(inverse_affine, world)
        lower = np.floor(ijk.min(axis=0)).astype(int) - 1
        upper = np.ceil(ijk.max(axis=0)).astype(int) + 2
        region = tuple(slice(lo, hi) for lo, hi in zip(lower, upper, strict=True))
        coordinates = (ijk - lower).T
        image = map_coordinates(np.asarray(ct.dataobj[region]), coordinates, order=1).reshape(u.shape)
        mask = map_coordinates(np.asarray(label.dataobj[region]), coordinates, order=0).reshape(u.shape)
        ax.imshow(image, origin='lower', extent=(-18, 18, -18, 18), vmin=-1000, vmax=100, cmap='gray')
        ax.contour(u, v, mask, levels=[.5], colors='orange', linewidths=.7)
        outline = np.vstack((outline, outline[0]))
        ax.plot(outline[:, 0], outline[:, 1], color='#38dff0', lw=.8)
        ax.set(title=name.replace('_', ' ').capitalize(), xlabel='In-plane mm', ylabel='In-plane mm')
    figure.suptitle('AeroPath Case 01 cut planes. Airway annotation (orange), STL rim (cyan)')
    figure.savefig(case / 'cut-plane-review.png', dpi=180)
    plt.close(figure)



def prepare_proximal(source: Path, case: Path, gmsh_run) -> dict:
    ct, label = (nib.load(source / name) for name in ('1_CT_HR.nii.gz', '1_CT_HR_label_airways.nii.gz'))
    if ct.shape != label.shape or not np.array_equal(ct.affine, label.affine):
        raise ValueError('CT and airway annotation affines differ')
    affine = np.diag([-1, -1, 1, 1]) @ ct.affine
    original = trimesh.load_mesh(source / STL)
    clipped = original
    for point, direction in PLANES.values():
        clipped = clipped.slice_plane(point, -np.asarray(direction) / np.linalg.norm(direction), process=True)
    parts = sorted(clipped.split(only_watertight=False, repair=False), key=lambda mesh: -mesh.area)
    wall = parts[0]
    raw_rims = openings(wall)
    raw = write_off(case / 'clipped-wall-mm.off', wall)
    if does_self_intersect(raw) or not wall.is_winding_consistent:
        raise ValueError('The clipped wall must have consistent winding and no self-intersections')
    poly = Polyhedron_3(str(case / 'clipped-wall-mm.off'))
    isotropic_remeshing(poly.facets(), EDGE_MM, poly, 5)
    poly.write_to_file(str(case / 'remeshed-wall-mm.off'), 17)
    if does_self_intersect(poly):
        raise ValueError('Isotropic remeshing created wall intersections')
    remeshed = trimesh.load_mesh(case / 'remeshed-wall-mm.off', process=False)
    remeshed.remove_unreferenced_vertices()
    rims = openings(remeshed)
    displacement = {'original_to_remeshed': surface_distance(samples(wall), poly),
                    'remeshed_to_original': surface_distance(samples(remeshed), raw)}
    if any(stats['max_mm'] > SURFACE_TOLERANCE_MM for stats in displacement.values()):
        raise ValueError(f'Wall deviation exceeded {SURFACE_TOLERANCE_MM} mm: {displacement}')
    xyz, groups = cap_geometry(case, remeshed, rims, gmsh_run)
    domain = trimesh.Trimesh(vertices=xyz * .001, faces=np.vstack(list(groups.values())), process=False)
    if (not domain.is_volume or domain.body_count != 1 or domain.euler_number != wall.euler_number + len(rims)
            or np.any(domain.area_faces <= 0) or not domain.unique_faces().all()):
        raise ValueError('The capped remeshed surface failed topology, orientation or area checks')
    if intersections(domain, case / 'domain.off'):
        raise ValueError('The remeshed domain self-intersects')
    write_surface(case / 'constant/geometry/proximal.stl', domain.vertices, groups)
    check, _ = run_tool(case, 'surfaceCheck', '-checkSelfIntersection', 'constant/geometry/proximal.stl')
    if not all(message in check for message in ('Surface is closed.', 'Number of unconnected parts : 1',
                                                'Surface is not self-intersecting')):
        raise ValueError('The native surface check did not verify the closed, intersection-free surface')
    boundaries = {}
    for name, (point, direction) in PLANES.items():
        tri = xyz[groups[name]]
        areas = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) / 2
        rim = wall.vertices[raw_rims[name]]
        transform = trimesh.geometry.plane_transform(point, direction)
        raw_area = Polygon(trimesh.transform_points(rim, transform)[:, :2]).area
        area_change = 100 * (areas.sum() / raw_area - 1)
        if abs(area_change) > 3:
            raise ValueError(f'Remeshing changed {name} area by {area_change:.2f}%')
        boundaries[name] = {
            'plane_point_lps_mm': list(point),
            'outward_normal': (np.asarray(direction) / np.linalg.norm(direction)).tolist(),
            'centroid_lps_mm': np.average(tri.mean(axis=1), weights=areas, axis=0).tolist(),
            'area_mm2': float(areas.sum()), 'raw_area_mm2': raw_area, 'remesh_area_change_pct': area_change,
            'cap_faces': len(tri),
        }
    plot_cut_planes(case, ct, label, affine, wall, raw_rims)
    return {'lps_affine_mm': affine.tolist(), 'retained_raw_wall_faces': len(wall.faces),
            'discarded_wall_components': len(parts) - 1, 'wall_faces': len(remeshed.faces),
            'vertices': len(domain.vertices), 'euler_characteristic': domain.euler_number, 'volume_mm3': domain.volume * 1e9,
            'min_surface_edge_mm': float(domain.edges_unique_length.min() * 1000),
            'remesh_distances': displacement, 'boundaries': boundaries}
