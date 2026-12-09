# Phase 5 · CT-to-3D airway reconstruction

**Status as of 9 December 2026.** Phase 5 is complete as a CT-to-surface reconstruction demonstration. The accepted output is `local_data/phase5_demo/aeropath_case_01/AeroPath_Airway_Case01_repaired.stl`. It passes the topology audit and still requires CFD surface preparation. Global self-intersection has not been checked.

## AeroPath Case 01

AeroPath is a contrast-enhanced chest CT airway segmentation benchmark. Case 01 uses the supplied `1_CT_HR.nii.gz`, `1_CT_HR_label_airways.nii.gz`, and `1_CT_HR_label_lungs.nii.gz`. The dataset is licensed CC BY 4.0. Attribute the dataset creators and identify the locally reconstructed and repaired surface as a derivative when sharing it. [AeroPath dataset and licence](https://zenodo.org/records/10069289)

- **CT and labels.** The CT and airway label occupy the same 512 × 512 × 767 grid with 0.684 × 0.684 × 0.500 mm spacing. The LPS origin is (−173.658, −334.658, −428.500) mm. Increasing I, J and K point left, posterior and superior. The airway label has 451,530 foreground voxels and the lung label shares the CT transform. All three NIfTI payloads decoded successfully.
- **Segmentation provenance.** The local `1_CT_HR_label_airways.nii.seg.nrrd` contains the segment `AeroPath_Airway_Case01`. Its decoded signed 16-bit label array exactly matches the supplied airway NIfTI. Its saved Slicer conversion uses Discrete Flying Edges, smoothing 0.5, zero decimation, oversampling 1 and computed normals. The original STL header records a Slicer LPS export. The STL bounds and corresponding mask voxel-centre bounds differ by at most 0.266 mm in the CT's millimetre scale. A byte-for-byte AeroPath re-export has not been established.
- **Repair and verification.** The original had 311,204 triangles, 155,574 unique vertices, one component, zero boundary edges, 25 non-manifold edges, 10 excess duplicates and 12 zero-area triangles. The repair retained 311,148 original records byte for byte and added four local triangles using existing coordinates. The accepted STL has 311,152 triangles, 155,560 unique vertices, one component and zero boundary edges, non-manifold edges, duplicates or zero-area triangles. Its LPS bounds and 183.077 × 126.879 × 247.296 mm extents match the original. The largest removed sliver occupied a region 1.544 mm long and 0.0148 mm wide. The original STL hash matched before and after repair. The CT and annotations were read only. [Original geometry audit](aeropath_case01_geometry_audit.md) · [Repeat audit and repair comparison](aeropath_case01_geometry_repair.md)
- **Visual inspection.** Equal-aspect projections of the original and repaired STL vertices in the LPS X–Z, Y–Z and X–Y planes show the same gross central airway, bilateral branching pattern and distal outline at whole-model scale. The projections support preservation of gross shape. Detailed CT-to-surface overlay review, branch completeness and global self-intersection remain open.

### Reproduction and handoff

Load the Case 01 CT and saved segmentation in 3D Slicer. Use the CT as the reference volume, display the closed surface with the recorded conversion settings, and export the airway segment separately at scale 1.0 in LPS. Preserve the supplied files. Use the original binary STL and the accepted derivative to repeat the audits with Python and NumPy. Compare NIfTI dimensions, spacing and transforms, then check exact-coordinate vertices, connected components, edge incidence, duplicate faces and zero-area faces. Matplotlib can reproduce the visual comparison by plotting vertex coordinates in the three LPS projections with equal axis aspect. The repair record documents the method and hashes. A versioned automated repair replay is unavailable.

Before CFD meshing, review the CT overlay and retained anatomy, test global self-intersection, define inlet and outlet truncation planes and named boundary patches, apply and verify the millimetre-to-metre conversion, and audit the resulting CFD surface. Record meshing checks and boundary assumptions before a solve. The [Phase 4–5 checkpoint](../../RespiraFlow_PROGRESS_PHASE_4-5.md) records the remaining Phase 6 prerequisites.

## Earlier CTChest demonstration

The following evidence concerns Slicer's CTChest sample, reviewed on 2 December 2026. Its dataset, threshold workflow and unresolved geometry issues belong to that earlier demonstration.

## Dataset and spatial metadata

The supplied files are in `local_data/phase5_demo/`. The scene names the source volume `CTChest`, the chest CT distributed by Slicer's Sample Data module. The workspace NRRD has a different file digest from the upstream Sample Data entry. This audit verified the identity and geometry of the **saved local volume** used for the segmentation. Voxel-by-voxel identity with the upstream download and acquisition details were unavailable. The data were processed locally under the project's demo-data handling rules. [Slicer Sample Data catalog](https://github.com/Slicer/Slicer/blob/main/Modules/Scripted/SampleData/SampleData.py) · [CTChest sample provenance](https://discourse.slicer.org/t/origin-of-ct-chest-sample-data/37731/3)

| Property | CT volume | Saved segmentation |
|---|---|---|
| Dimensions in I, J, K order | 512 × 512 × 139 | 512 × 512 × 139 |
| Spacing in mm | 0.761719 × 0.761719 × 2.5 | Same |
| Origin in LPS mm | (−195.0000, −171.7000, −347.7500) | Same |
| Image directions | I toward left, J toward posterior, K toward superior, with no off-diagonal terms | Same |
| Stored type | Signed 32-bit integer | Unsigned 8-bit labelmap |
| Values | Stored extrema −3024 to 3071. Threshold values interpreted as HU in the Slicer workflow | Background 0. Airway_Lumen has label 1 in layer 0 |

The complete NRRD payloads decoded successfully. Sizes, direction vectors, and origins match directly. The segmentation extent offset is (0, 0, 0). MRML links the segmentation reference geometry and Segment Editor source to the CTChest volume node and maps that node to `CTChest.nrrd`. The scene points to `../Segmentation.seg.nrrd`, which was absent at that relative path. The separately supplied labelmap in the scene directory was loaded directly with the CT for the export check. Save any repaired scene under a new name.

File coordinates and the STL export use LPS. Slicer works internally in RAS. Convert between LPS and RAS in the same units by negating the first two coordinates and retaining the third. The STL stores unitless coordinates. The intended millimetre convention follows from the Slicer export at scale 1.0 in the CT coordinate frame. To express this LPS geometry in metres, multiply all three coordinates by 0.001. [Slicer coordinate conventions](https://slicer.readthedocs.io/en/latest/user_guide/data_loading_and_saving.html)

## Segmentation and export

The recorded procedure was Threshold at −1024 to −900 HU, followed by Islands → Keep selected island on the airway and naming the segment `Airway_Lumen`. A local test confirmed all 19,776 foreground voxels are within that interval and are exactly one complete face-connected component of the thresholded CT. This supports the recorded threshold and island selection. The occupied volume is 28,686 mm³ by voxel count. One component was also found using 26-neighbour connectivity.

The saved segmentation's closed-surface conversion uses smoothing factor 0.5, decimation 0, oversampling 1, computed normals, and the default Flying Edges conversion. Re-exporting only Airway_Lumen as STL in LPS at 1.0 in Slicer 5.12.4 produced the same SHA-256 as the supplied STL, `a1cae6e7894ad5130f41875061ab3aef610db6e420522e4c6406177689732228`. The verification export was written separately to the ignored `audit-reexport/` subdirectory. [Segment Editor effects](https://slicer.readthedocs.io/en/latest/user_guide/modules/segmenteditor.html) · [Segmentations export](https://slicer.readthedocs.io/en/latest/user_guide/modules/segmentations.html)

## Segmentation quality and regions to review

- On aligned axial CT and mask arrays, the superior portion is consistent with a continuous central air column. It leads into a split near K = 96–95, followed inferiorly by two large paths diverging in opposite left/right directions. This supports inclusion of the tracheal lumen and both main bronchial paths in the demonstration. Completeness of named distal branches remains unverified.
- The mask reaches the superior limit of the scan. The last axial slice, K = 138, contains 119 selected voxels at z = −2.75 mm. The exported surface closes there, but the CT supplies no samples above that slice. A reconstruction beyond this limit would require different image coverage.
- Two broad branch regions at K = 83 and 90 span about 33.5 mm in-plane in the left–right direction, compared with 16.8–18.3 mm for the neighbouring largest regions around K = 83. The lower flares and the superior flare near K = 135–136 are candidates for the rounded appearance. Examine those slices in the CT-to-mask overlay to identify which surface feature is present. Distal narrow offshoots near K = 60–75 include groups only a few in-plane voxels wide. They could represent small branches, partial-volume connections or threshold leakage. The exact threshold match confirms they are selected low-intensity structures and leaves their anatomical identity unresolved.
- The inspected slice measurements establish continuity, local shape changes, and truncation. A manual three-plane review is still needed to distinguish connected leakage from the intended airway and to choose the retained extent. There is no evidence here for a stenosis diagnosis or clinical validation.

## STL quality and CFD compatibility

Slicer's bundled VTK 9.6.2 read the binary STL. With identical vertex coordinates merged, it has 15,103 vertices and 30,158 triangles. The LPS bounds in mm are X [−42.239, 64.048], Y [−32.077, 57.132], Z [−197.647, −1.299]. The extents are **106.287 × 89.210 × 196.347 mm**.

| Check | Result |
|---|---|
| Connected surface components by shared vertices | 14. Largest 29,936 triangles. The other 13 total 222 triangles |
| Boundary edges | 0 by undirected edge incidence |
| Non-manifold edges | 12 edges with more than two incident triangles |
| Duplicate triangles | 23 excess copies with identical vertex triples regardless of orientation |
| Degenerate triangles | 0 with exactly zero geometric area |
| Surface normals | 130 zero normals in the binary records. All nonzero stored normals agree in sign with the triangle winding. No winding conflict was found at edges with exactly two incident triangles |
| Surface area and volume | Raw triangle area sum 11,243 mm², including all components and repeats. The signed triangle sum is 27,499 mm³, but the topology defects prevent treating it as a verified enclosed volume |

The STL loaded and has no boundary edges, yet it fails the manifold-surface check. Self-intersection and anatomical accuracy were not established. The superior closure and distal closures have no designated inlet or outlet patches. A CFD candidate would first need an anatomically reviewed region, documented truncation planes with explicit boundary labels, and a derived surface that passes topology checks. This audit preserved the supplied STL and did not trim, cap, smooth, or prepare it for simulation.

## Reproduce and resolve the blocker in Slicer

1. Load `CTChest.nrrd` as a volume and `Segmentation.seg.nrrd` as a segmentation directly in Slicer 5.12.4. Set CTChest as the Segment Editor source volume. For a reconstruction from scratch, apply Threshold −1024 to −900 HU, then use Islands → Keep selected island and click within the intended central lumen. Save the result separately.
2. In Segment Editor, duplicate Airway_Lumen before editing. Review K = 83 and 90 (LPS z = −140.25 and −122.75 mm), K = 135–138 (−10.25 to −2.75 mm), and the small distal offshoots at K = 60–75 (−197.75 to −160.25 mm), using all three planes. If the overlay confirms leakage, use **Erase** on the affected slices or **Scissors** with a deliberately bounded region on the duplicate only. Use **Islands → Remove selected island** for a confirmed detached labelmap fragment. This saved mask is one component, so a connected leak requires local editing. Keep the superior coverage limit recorded.
3. Export the selected segment through **Segmentations → Export to files**. Use STL, LPS and scale 1.0. Save any revised labelmap, scene and surface with separate names in `local_data/`. To reproduce the supplied STL from the unchanged mask, use the saved conversion settings above.
4. Recheck the revised surface against its CT overlay and repeat the topology inspection. For numerical checks, Slicer's existing **PythonSlicer** includes NumPy, SciPy and VTK. The local audit used a gzip NRRD payload read, `scipy.ndimage.label` with face connectivity, `vtkSTLReader` with point merging, `vtkPolyDataConnectivityFilter`, and triangle edge-incidence and winding counts. The byte-identical baseline re-export was verified with SHA-256.

The supplied CT, segmentation, export, scene and preview retained their original hashes. Git tracks no files in `local_data/`, and the root ignore rule covers local input and verification files. The CTChest overlay and topology issues remain recorded for that demonstration.
