# Phase 5 AeroPath Case 01 geometry repair

**Result.** `AeroPath_Airway_Case01_repaired.stl` meets all five acceptance criteria. It has one connected surface component, zero boundary edges, zero non-manifold edges, zero duplicate triangles, and zero degenerate triangles. The original STL's SHA-256 matched before and after the repair.

The output sits alongside the original in `local_data/phase5_demo/aeropath_case_01/`. The repair discarded 56 original records, including all 12 zero-area triangles and all excess duplicate records. It removed thin overlapping facets in the two defect regions and added four triangles using existing vertex coordinates. The other 311,148 triangle records were retained byte for byte. The original STL header and its `SPACE=LPS` declaration were preserved.

## Repeat geometry audit

The CT and airway annotation have the same 512 × 512 × 767 grid, 0.684 × 0.684 × 0.500 mm voxel spacing, and identical voxel-to-world transforms. The grid is axis-aligned in LPS, with the centre of voxel (0, 0, 0) at (−173.658, −334.658, −428.500) mm. The airway mask has 451,530 foreground voxels with value 1. All three NIfTI payloads decoded to their expected lengths, and the lung label transform also matched the CT.

The original and repaired STL bounds are identical at stored coordinate precision. The table uses the CT's millimetre scale. The maximum difference from the airway mask voxel-centre bounds is 0.266 mm at minimum Z.

| LPS axis | Minimum (mm) | Maximum (mm) | Extent (mm) |
| --- | ---: | ---: | ---: |
| X | −85.969 | 97.108 | 183.077 |
| Y | −215.201 | −88.322 | 126.879 |
| Z | −316.234 | −68.938 | 247.296 |

| STL check | Original | Repaired |
| --- | ---: | ---: |
| Triangle records | 311,204 | 311,152 |
| Stored vertex entries | 933,612 | 933,456 |
| Unique vertices | 155,574 | 155,560 |
| Connected components by shared edges | 1 | 1 |
| Connected components by shared vertices | 1 | 1 |
| Boundary edges | 0 | 0 |
| Non-manifold edges | 25 | 0 |
| Watertight manifold edge check | Fail | Pass |
| Excess duplicate triangles | 10 | 0 |
| Zero-area triangles | 12 | 0 |

The repeat audit matched vertices by exact coordinates and counted duplicates regardless of vertex order. All 466,728 repaired edges have two incident triangles with opposite winding along the edge, and each vertex has one connected face fan. The saved binary was reopened and matched the audited bytes.

## Local geometry comparison

The removed nonzero-area triangles on the positive-X side occupy a narrow region with principal spans of 1.544 × 0.0148 × 0.00128 mm. On the negative-X side, the corresponding spans are 0.460 × 0.00194 × 0.0000173 mm. Both regions are much narrower than a CT voxel. Their measured widths, unchanged bounds, and exact retention of the surrounding triangles supported treating the removed facets as sub-voxel slivers.

On the edited regions, sampling nonzero-area triangles on a grid with steps no greater than 0.020 mm gave a maximum original-to-repaired distance of 1.544 mm at the removed sliver. The maximum repaired-to-original distance on the added facets was approximately 0.0000010 mm. Samples on removed zero-area records reached 1.603 mm from the repaired surface. The raw triangle area sum fell by 0.00624 mm², approximately 0.000019% of the original sum, which included duplicate records.

The repaired surface passes the requested topology checks and is suitable for further CFD surface preparation. Global geometric self-intersection falls outside this audit's scope.

| File | SHA-256 |
| --- | --- |
| Original STL | `9e8d391e48eae803ce5aec10cbd4368c918f491b9a6a19d80104baefe9e6fb6f` |
| Repaired STL | `92d79ad0ba64e837ee8637ccfe36d89ea8780c46e58c7149d77c088ce76229cc` |
