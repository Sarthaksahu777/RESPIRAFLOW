# Phase 5 AeroPath Case 01 geometry audit

**Verdict.** The STL is suitable as source geometry for corrective CFD surface preparation. It fails the watertight manifold check. Correct the non-manifold edges, duplicate triangles, and zero-area triangles, then recheck the derived surface before CFD meshing.

The audit read the three NIfTI volumes and the binary STL in `local_data/phase5_demo/aeropath_case_01/` using Python and NumPy. The source files were opened read-only.

## CT geometry and airway annotation

| Check | Finding |
| --- | --- |
| CT dimensions (I × J × K) | 512 × 512 × 767 voxels |
| CT voxel spacing (I × J × K) | 0.684 × 0.684 × 0.500 mm |
| CT orientation | LPS. Increasing I points left, J posterior, and K superior. The grid is axis-aligned. |
| CT voxel (0, 0, 0) centre in LPS | (−173.658, −334.658, −428.500) mm |
| Airway annotation alignment | CT and airway dimensions and spacing match exactly. The stored qform and sform resolve to the same voxel-to-world transform in both files. Maximum affine element difference is 0. The airway label occupies 451,530 voxels with value 1 on the CT grid. |

All three volume payloads decoded to their expected lengths. The lung label was readable, and its qform matched the CT transform. Airway alignment here refers to exact voxel-grid correspondence.

## STL bounds and size

The binary STL header records `SPACE=LPS`. The STL format has no unit field. When interpreted in the CT's millimetre scale, the maximum difference between corresponding STL and airway mask voxel-centre bounds is 0.266 mm at the minimum Z bound. The table uses that scale.

| LPS axis | Minimum (mm) | Maximum (mm) | Extent (mm) |
| --- | ---: | ---: | ---: |
| X | −85.969 | 97.108 | 183.077 |
| Y | −215.201 | −88.322 | 126.879 |
| Z | −316.234 | −68.938 | 247.296 |

## STL counts and topology

| Check | Finding |
| --- | --- |
| Triangles | 311,204 binary triangle records |
| Vertices | 155,574 unique coordinate triples across 933,612 stored vertex entries |
| Connected surface components | 1 by shared edges, containing all 311,204 triangles. Shared-vertex connectivity also gives 1 component. |
| Boundary edges | 0 nonzero-length edges incident to exactly one triangle record |
| Non-manifold edges | 25 nonzero-length edges incident to more than two distinct triangle records. Of these, 8 meet three records and 17 meet four. |
| Watertightness | Fails the closed two-manifold edge criterion. There are no boundary edges, and 25 edges have excess incidence. |
| Duplicate triangles | 10 excess records across 8 repeated vertex triples. Seven triples occur twice and one occurs four times. |
| Degenerate triangles | 12 triangles have exactly zero area. All 12 have a repeated vertex. |

Vertex identity used exact stored coordinates. Duplicate triangles were counted regardless of vertex order. Edge incidence counted each triangle record at most once per edge and excluded edges whose endpoints coincide.
