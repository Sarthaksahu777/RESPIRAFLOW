"""Generate an extruded five-block circular O-grid in SI metres."""

import math
from pathlib import Path

from .benchmark import Config


def header(name: str, kind: str = 'dictionary') -> str:
    return f"""FoamFile
{{
    version 2.0;
    format ascii;
    class {kind};
    object {name};
}}
"""


def write_dictionary(path: Path, body: str, kind: str = 'dictionary') -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(header(path.name, kind) + body, encoding='ascii')


def block_mesh(case: Path, config: Config, label: str, *, axial_grading: str = '1') -> None:
    core, radial, axial = config.meshes[label]
    radius = config.radius_m
    signs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    section = [(x * scale, y * scale)
               for scale in (0.45 * radius, radius / math.sqrt(2))
               for x, y in signs]
    vertices = '\n'.join(f'    ({x:.16g} {y:.16g} {z:.16g})'
                         for z in (0, config.length_m) for x, y in section)
    quads = [(0, 1, 2, 3)]
    arcs = []
    midpoints = [(0, -radius), (radius, 0), (0, radius), (-radius, 0)]
    for i, (x, y) in enumerate(midpoints):
        j = (i + 1) % 4
        quads.append((j, i, 4 + i, 4 + j))
        for offset, z in ((0, 0), (8, config.length_m)):
            arcs.append(f'    arc {4+i+offset} {4+j+offset} ({x:.16g} {y:.16g} {z:.16g})')
    blocks = []
    patches: dict[str, list[tuple[int, ...]]] = {'inlet': [], 'outlet': [], 'wall': []}
    for index, quad in enumerate(quads):
        top = tuple(i + 8 for i in quad)
        points = ' '.join(map(str, (*quad, *top)))
        blocks.append(f'    hex ({points}) ({core} {radial if index else core} {axial}) '
                      f'simpleGrading (1 1 {axial_grading})')
        patches['inlet'].append(tuple(reversed(quad)))
        patches['outlet'].append(top)
        if index:
            patches['wall'].append((quad[3], top[3], top[2], quad[2]))
    boundary = []
    for name, faces in patches.items():
        surface = '\n'.join('        (' + ' '.join(map(str, f)) + ')' for f in faces)
        kind = 'wall' if name == 'wall' else 'patch'
        boundary.append(f'    {name}\n    {{\n        type {kind};\n        faces\n        (\n{surface}\n        );\n    }}')

    def section_text(name: str, content: str) -> str:
        return f'{name}\n(\n{content}\n);\n'

    write_dictionary(case / 'system/blockMeshDict',
                     'convertToMeters 1;\n' + section_text('vertices', vertices)
                     + section_text('blocks', '\n'.join(blocks))
                     + section_text('edges', '\n'.join(arcs))
                     + section_text('boundary', '\n'.join(boundary)))
