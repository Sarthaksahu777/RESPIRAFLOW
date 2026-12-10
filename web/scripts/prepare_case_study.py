"""Export Case 01 slice pairs and a cut through the accepted native volume mesh."""
from pathlib import Path
import re
from shutil import copyfile

import matplotlib
matplotlib.use("Agg")
from matplotlib.collections import LineCollection
import matplotlib.pyplot as plt
import nibabel as nib
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "local_data/phase5_demo/aeropath_case_01"
ASSETS = ROOT / "web/public/assets"
SLICES = ASSETS / "case01"
MESH = ROOT / "results/phase6-proximal-corrected/constant/polyMesh"

# Zero-based indices along the source LPS grid. The crops keep the central airway
# and neighbouring anatomy. Horizontal and vertical spacing are restored below.
PLANES = {
    "axial": (2, (560, 490), (slice(86, 426), slice(110, 400))),
    "coronal": (1, (256, 275), (slice(93, 419), slice(210, 680))),
    "sagittal": (0, (260, 240), (slice(135, 418), slice(210, 680))),
}


def export_slices():
    ct = nib.load(SOURCE / "1_CT_HR.nii.gz")
    labels = nib.load(SOURCE / "1_CT_HR_label_airways.nii.gz")
    if ct.shape != labels.shape or not np.allclose(ct.affine, labels.affine):
        raise ValueError("The CT and label grids differ")
    if nib.aff2axcodes(ct.affine) != ("L", "P", "S") or not np.allclose(
        ct.affine[:3, :3], np.diag(np.diag(ct.affine[:3, :3]))
    ):
        raise ValueError("Expected an axis-aligned LPS voxel grid")
    # Decode gzip once. Keep the original scanner grid for both layers.
    volume, mask = np.asanyarray(ct.dataobj), np.asanyarray(labels.dataobj)
    SLICES.mkdir(parents=True, exist_ok=True)
    spacing = ct.header.get_zooms()
    for plane, (fixed_axis, indices, crop) in PLANES.items():
        horizontal, vertical = [axis for axis in range(3) if axis != fixed_axis]
        flip = slice(None, None, 1 if plane == "axial" else -1)
        for index in indices:
            selection = list(crop)
            selection.insert(fixed_axis, index)
            values = volume[tuple(selection)].T[flip]
            selected = mask[tuple(selection)].T[flip] > 0
            if not selected.any():
                raise ValueError(f"{plane} {index} contains no annotated lumen")
            size = (values.shape[1], round(values.shape[0] * spacing[vertical] / spacing[horizontal]))
            # Linear display window from -1000 to 300 HU.
            gray = np.uint8(np.rint(np.clip((values.astype(float) + 1000) / 1300, 0, 1) * 255))
            Image.fromarray(gray).resize(size, Image.Resampling.BILINEAR).save(
                SLICES / f"{plane}-{index}-ct.png", optimize=True
            )
            overlay = Image.new("RGBA", size, (76, 255, 210, 0))
            alpha = Image.fromarray(np.uint8(selected) * 255).resize(size, Image.Resampling.NEAREST)
            overlay.putalpha(alpha)
            overlay.save(SLICES / f"{plane}-{index}-mask.png", optimize=True)


def export_mesh_cut():
    # Intersect the actual native mesh faces with the central plane of the
    # archived field plot, then draw the intersection segments in LPS x-z.
    triple = r"\(([-+\deE.]+) ([-+\deE.]+) ([-+\deE.]+)\)"
    points = np.array(re.findall(triple, (MESH / "points").read_text()), dtype=float) * 1000
    distance = points[:, 1] + 148 + .30 * (points[:, 2] + 190)
    segments = []
    for row in re.findall(r"^\d+\(([\d ]+)\)$", (MESH / "faces").read_text(), flags=re.M):
        face = np.fromstring(row, dtype=int, sep=" ")
        signed = distance[face]
        if signed.min() >= 0 or signed.max() <= 0:
            continue
        crossings = []
        for a, b in zip(face, np.roll(face, -1)):
            if distance[a] * distance[b] < 0:
                weight = distance[a] / (distance[a] - distance[b])
                crossings.append((points[a] + weight * (points[b] - points[a]))[[0, 2]])
        if len(crossings) == 2:
            segments.append(crossings)
    if not segments:
        raise ValueError("No mesh faces intersected the cut plane")
    fig, ax = plt.subplots(figsize=(5.4, 6.0), layout="constrained")
    fig.patch.set_facecolor("#0b1722")
    ax.set_facecolor("#0b1722")
    ax.add_collection(LineCollection(segments, colors="#72dfdd", linewidths=.32, alpha=.82))
    ax.autoscale()
    ax.set_aspect("equal")
    ax.set(xlabel="LPS x (mm) · leftward", ylabel="LPS z (mm) · superior")
    ax.tick_params(colors="#aac3d1", labelsize=8)
    ax.xaxis.label.set_color("#aac3d1")
    ax.yaxis.label.set_color("#aac3d1")
    for spine in ax.spines.values():
        spine.set_color("#385261")
    fig.savefig(ASSETS / "phase6-mesh-cut.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    export_slices()
    export_mesh_cut()
    for source, target in [
        ("reports/phase2/geometry.png", "phase2-geometry.png"),
        ("reports/phase4/eccentric-residuals.png", "phase4-eccentric-residuals.png"),
        ("results/phase6-proximal-corrected/verification.json", "reports/phase6-verification.json"),
    ]:
        copyfile(ROOT / source, ASSETS / target)
