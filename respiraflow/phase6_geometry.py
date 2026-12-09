"""Prepare and audit the clipped AeroPath Case 01 surface in the CT LPS frame."""

from hashlib import file_digest
from pathlib import Path

from CGAL.CGAL_Polygon_mesh_processing import self_intersections
from CGAL.CGAL_Polyhedron_3 import Polyhedron_3
import networkx as nx
import nibabel as nib
import numpy as np
from shapely import Polygon, constrained_delaunay_triangles
import trimesh

from .foam import run_tool

STL = 'AeroPath_Airway_Case01_repaired.stl'
INPUTS = (STL, 'AeroPath_Airway_Case01.stl', '1_CT_HR.nii.gz',
          '1_CT_HR_label_airways.nii.gz', '1_CT_HR_label_lungs.nii.gz')
SOURCE_HASH = '92d79ad0ba64e837ee8637ccfe36d89ea8780c46e58c7149d77c088ce76229cc'
# Each plane keeps the half-space opposite its outward normal.
PLANES = (
    (2, -114.75, 1, ('inlet',)),
    (2, -205.75, -1, ('outlet_right_inferior', 'outlet_left_inferior')),
    (0, -31.0, -1, ('outlet_right_lateral_inferior', 'outlet_right_lateral_superior')),
)
OUTLETS = tuple(name for _, _, _, names in PLANES for name in names if name != 'inlet')
INSIDE_MM = (0.23, -159.67, -143.31)


def source_hashes(source: Path) -> dict:
    hashes = {}
    for name in INPUTS:
        with (source / name).open('rb') as stream:
            hashes[name] = file_digest(stream, 'sha256').hexdigest()
    return hashes


def intersections(mesh, off: Path) -> int:
    # Round-trip doubles so the independent geometric predicate sees our vertices.
    with off.open('w', encoding='ascii') as stream:
        stream.write(f'OFF\n{len(mesh.vertices)} {len(mesh.faces)} 0\n')
        np.savetxt(stream, mesh.vertices, fmt='%.17g')
        np.savetxt(stream, mesh.faces, fmt='3 %d %d %d')
    polyhedron = Polyhedron_3(str(off))
    if polyhedron.size_of_facets() != len(mesh.faces) or not polyhedron.is_closed():
        raise ValueError(f'CGAL could not load the closed triangle mesh {off}')
    pairs = []
    self_intersections(polyhedron, pairs)
    return len(pairs)


def cap_openings(wall):
    edges = wall.edges_sorted[trimesh.grouping.group_rows(wall.edges_sorted, require_count=1)]
    groups = {'wall': wall.faces}
    info = {}
    for axis, coordinate, sign, names in PLANES:
        on_plane = np.abs(wall.vertices[:, axis] - coordinate) < 1e-7
        selected = on_plane[edges].all(axis=1)
        graph = nx.Graph()
        graph.add_edges_from(edges[selected])
        edges = edges[~selected]
        loops = list(nx.connected_components(graph))
        if len(loops) != len(names) or any(degree != 2 for _, degree in graph.degree()):
            raise ValueError(f'Unexpected opening topology at axis {axis}, {coordinate:g} mm')
        sort_axis = 0 if axis == 2 else 2
        loops.sort(key=lambda loop: wall.vertices[sorted(loop), sort_axis].mean())
        # Axis ordering makes a counterclockwise 2-D triangle point in +axis.
        axes = [(axis + 1) % 3, (axis + 2) % 3]
        outward = np.eye(3)[axis] * sign
        for name, loop in zip(names, loops, strict=True):
            cycle, = nx.cycle_basis(graph.subgraph(sorted(loop)), root=min(loop))
            xy = wall.vertices[cycle][:, axes]
            polygon = Polygon(xy)
            if not polygon.is_valid or polygon.area <= 0:
                raise ValueError(f'Invalid cap polygon for {name}')
            triangles = constrained_delaunay_triangles(polygon).geoms
            vertex_id = dict(zip(map(tuple, xy), cycle, strict=True))
            faces = np.array([[vertex_id[tuple(point)] for point in tri.exterior.coords[:3]]
                              for tri in triangles])
            xyz = wall.vertices[faces]
            cross = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])
            flip = cross @ outward < 0
            faces[flip] = faces[flip][:, [0, 2, 1]]
            area = np.linalg.norm(cross, axis=1) / 2
            groups[name] = faces
            info[name] = {
                'centroid_lps_mm': np.average(xyz.mean(axis=1), weights=area, axis=0).tolist(),
                'outward_normal': outward.tolist(),
                'area_mm2': float(area.sum()),
                'equivalent_diameter_mm': float(np.sqrt(4 * area.sum() / np.pi)),
                'cap_faces': len(faces),
            }
    if edges.size:
        raise ValueError('The retained wall has uncapped edges away from the defined planes')
    return groups, info


def write_surface(path: Path, vertices: np.ndarray, groups: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='ascii') as stream:
        for name, faces in groups.items():
            stream.write(f'solid {name}\n')
            for triangle in vertices[faces]:
                normal = np.cross(triangle[1] - triangle[0], triangle[2] - triangle[0])
                normal /= np.linalg.norm(normal)
                stream.write('facet normal %.17g %.17g %.17g\nouter loop\n' % tuple(normal))
                for point in triangle:
                    stream.write('vertex %.17g %.17g %.17g\n' % tuple(point))
                stream.write('endloop\nendfacet\n')
            stream.write(f'endsolid {name}\n')


def reference_grid(source: Path) -> dict:
    ct, airway, lungs = (nib.load(source / name) for name in INPUTS[2:])
    if any(im.shape != ct.shape or not np.array_equal(im.affine, ct.affine)
           for im in (airway, lungs)):
        raise ValueError('CT and label grids must match')
    # NIfTI world coordinates are RAS. Apply the RAS-to-LPS sign change once.
    affine = np.diag([-1, -1, 1, 1]) @ ct.affine
    ijk = np.rint(nib.affines.apply_affine(np.linalg.inv(affine), INSIDE_MM)).astype(int)
    if airway.dataobj[tuple(ijk)] != 1:
        raise ValueError('The CFD seed is outside the annotated airway')
    return {'shape': ct.shape, 'lps_affine_mm': affine.tolist(), 'inside_voxel_ijk': ijk.tolist()}


def prepare(source: Path, case: Path) -> dict:
    path = source / STL
    original = trimesh.load_mesh(path, process=False)
    original.merge_vertices()
    source_pairs = intersections(original, case / 'source.off')
    source_log, _ = run_tool(case, 'surfaceCheck', '-checkSelfIntersection', path.as_posix())
    if 'Checking self-intersection.' not in source_log:
        raise ValueError('OpenFOAM did not run the source self-intersection check')
    (case / 'surfaceCheck.log').rename(case / 'source-surfaceCheck.log')
    if (case / 'selfInterPoints.obj').is_file():
        (case / 'selfInterPoints.obj').rename(case / 'source-intersection-points.obj')

    clipped = original
    for axis, coordinate, sign, _ in PLANES:
        vector = np.eye(3)[axis]
        clipped = clipped.slice_plane(coordinate * vector, -sign * vector, process=True)
    components = sorted(clipped.split(only_watertight=False, repair=False),
                        key=lambda mesh: mesh.area, reverse=True)
    wall = components[0]
    groups, boundaries = cap_openings(wall)
    domain = trimesh.Trimesh(vertices=wall.vertices * 0.001, faces=np.vstack(list(groups.values())),
                             process=False)
    if (not domain.is_volume or domain.body_count != 1 or not domain.unique_faces().all()
            or np.any(domain.area_faces <= 0)):
        raise ValueError(f'Invalid closed CFD domain (Euler characteristic {domain.euler_number})')
    domain_pairs = intersections(domain, case / 'domain.off')
    if domain_pairs:
        raise ValueError(f'The capped CFD surface has {domain_pairs} self-intersecting face pairs')
    surface = case / 'constant/geometry/airway.stl'
    write_surface(surface, domain.vertices, groups)
    check, _ = run_tool(case, 'surfaceCheck', '-checkSelfIntersection',
                        'constant/geometry/airway.stl')
    if ('Surface is closed.' not in check or 'Number of unconnected parts : 1' not in check
            or 'Surface is self-intersecting' in check or 'Checking self-intersection.' not in check):
        raise ValueError('Native surface check failed')
    return {
        'reference_grid': reference_grid(source), 'source_facets': len(original.faces),
        'source_bounds_lps_mm': original.bounds.tolist(), 'source_cgal_pairs': source_pairs,
        'clipped_component_face_counts': [len(mesh.faces) for mesh in components],
        'domain_facets': len(domain.faces), 'domain_vertices': len(domain.vertices),
        'domain_bounds_lps_mm': (domain.bounds * 1000).tolist(),
        'domain_cgal_pairs': domain_pairs, 'domain_euler_characteristic': domain.euler_number,
        'domain_volume_mm3': domain.volume * 1e9,
        'wall_faces': len(wall.faces), 'wall_area_mm2': wall.area, 'boundaries': boundaries,
    }
