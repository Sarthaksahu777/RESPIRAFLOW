"""Build licensed, display-only assets from the local RespiraFlow evidence."""
from hashlib import file_digest
from pathlib import Path
import shutil

import matplotlib
matplotlib.use("Agg")
from matplotlib.collections import PolyCollection
import matplotlib.pyplot as plt
import numpy as np
import trimesh


ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "web/public/assets"
SOURCE = ROOT / "local_data/phase5_demo/aeropath_case_01/AeroPath_Airway_Case01_repaired.stl"
SOURCE_HASH = "92d79ad0ba64e837ee8637ccfe36d89ea8780c46e58c7149d77c088ce76229cc"


def model(source, name, unit_scale):
    mesh = trimesh.load_mesh(source)
    vertices = mesh.vertices[:, [0, 2, 1]].copy() * unit_scale
    vertices[:, 2] *= -1
    vertices -= (vertices.min(axis=0) + vertices.max(axis=0)) / 2
    mesh = trimesh.Trimesh(vertices=vertices, faces=mesh.faces, process=False)
    mesh.export(ASSETS / f"{name}.glb", include_normals=True)
    return mesh


def render(mesh, filename):
    # Orthographic image of the same triangles for browsers without WebGL.
    azimuth, pitch = 0.14, 0.035
    direction = np.array([np.sin(azimuth), pitch, np.cos(azimuth)])
    direction /= np.linalg.norm(direction)
    right = np.cross([0, 1, 0], direction)
    right /= np.linalg.norm(right)
    up = np.cross(direction, right)
    projection = mesh.vertices @ np.array([right, up, direction]).T
    tris = projection[mesh.faces]
    normals = mesh.face_normals
    front = normals @ direction > 0
    tris, norms = tris[front], normals[front]
    order = np.argsort(tris[:, :, 2].mean(axis=1))
    key = np.array([-.53, .59, .62])
    direct = np.clip(norms @ key, 0, 1)[:, None]
    rim = (1 - (norms @ direction))[:, None] ** 2
    color = np.clip(np.array([.022, .18, .225]) + direct * [.25, .69, .69]
                    + rim * [.03, .26, .36], 0, 1)
    fig = plt.figure(figsize=(5, 5.3))
    ax = fig.add_axes([0, 0, 1, 1], frameon=False)
    ax.add_collection(PolyCollection(tris[order, :, :2], facecolors=color[order],
                                     edgecolors='face', linewidths=.24))
    scale = np.ptp(projection[:, 1]) / 2
    ax.set(xlim=(-scale * .94, scale * .94), ylim=(-scale * 1.05, scale * 1.05), aspect='equal')
    ax.axis("off")
    fig.savefig(ASSETS / filename, dpi=160, transparent=True)
    plt.close(fig)


def main():
    with SOURCE.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != SOURCE_HASH:
            raise ValueError("The source does not match the accepted Phase 5 surface")
    ASSETS.mkdir(parents=True, exist_ok=True)
    render(model(SOURCE, "airway-full", .001), "airway-full.png")
    proximal = ROOT / "results/phase6-proximal-run/constant/geometry/proximal.stl"
    render(model(proximal, "airway-proximal", 1), "airway-proximal.png")
    for source, target in [
        ("results/phase6-proximal-corrected/field-slice.png", "phase6-fields.png"),
        ("reports/phase2/velocity.png", "phase2-velocity.png"),
        ("reports/phase2/mesh.png", "phase2-mesh.png"),
    ]:
        shutil.copyfile(ROOT / source, ASSETS / target)
    reports = ASSETS / "reports"
    reports.mkdir(exist_ok=True)
    for phase in range(1, 7):
        filename = "review.md" if phase == 1 else "report.md"
        shutil.copyfile(ROOT / "reports" / f"phase{phase}" / filename, reports / f"phase{phase}.txt")
    shutil.copyfile(ROOT / "reports/phase6/four_outlet_pilot.md", reports / "four-outlet-pilot.txt")


if __name__ == "__main__":
    main()
