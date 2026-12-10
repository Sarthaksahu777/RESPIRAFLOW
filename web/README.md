# RespiraFlow exhibition site

The exhibit reads bundled assets and verified results through Phase 20. The landing page opens into the Case 02 and Case 03 airway explorer, CFD laboratory and research results. The Case 01 CT explorer, numerical studies, evidence matrix and Judge Mode remain available. The scientific engine and native solver archives stay in the parent repository.

## Install and run

Use Node.js 22.18 or newer. The exhibition build was checked with the Windows x64 Node.js 24 runtime. From the repository root in PowerShell, run the following.

```powershell
cd web
npm.cmd ci
npm.cmd run dev -- --host 127.0.0.1
```

For the exhibition, build while dependencies are available. Serve the resulting static directory locally with Node or Python. Copy the entire `dist` directory to the exhibition laptop, including its assets and licence files.

```powershell
npm.cmd run build
npm.cmd run preview -- --host 127.0.0.1 --port 4177
```

```powershell
python -m http.server 4177 --bind 127.0.0.1 --directory dist
```

Open `http://127.0.0.1:4177/` using the production server. No internet access, CFD solver, patient input, external API or database is required at exhibition time. Optional DOI and reference links open external sites. If WebGL 2 is unavailable, the site shows a rendering of the corresponding real surface. Confirm that the laptop renders the live airway and that the presentation is legible on the exhibition display.

### Presenter controls

Choose **Presentation** in the header to begin Judge Mode. Use Left and Right or Page Up and Page Down to change chapters, Home and End to jump to either end, or the chapter selector to go directly to a topic. **Open exhibit section** takes you to the corresponding interactive material. **Return to guided presentation** resumes the current chapter. Escape exits and the fullscreen control uses browser fullscreen where supported.

In **How RespiraFlow works**, use **Launch guided walkthrough**, select a stage directly or navigate with Previous and Next. In **AeroPath Case 01**, choose a plane and one of its two representative slices. Switch between the original CT and the airway overlay or adjust the opacity. Plane changes can reorient the 3D camera to an approximately corresponding view of the whole reconstruction. In 3D, drag to orbit, scroll or pinch to zoom and right-drag or use two fingers to pan. The controls include camera reset and keyboard navigation.

Under **Scientific Analysis & Evidence**, select a Phase 1–6 study or open the Phase 6 CFD case directly. Phase 6 views include the original pressure and speed fields, the outlet-flow chart, the prepared domain and volume mesh cut, and the numerical checks. Exact values and offline evidence links accompany the charts.

## Evidence and assets

- `src/data/projectData.ts` holds typed, sourced measurements, caveats and explicit failure records. `src/data/exhibitData.ts` identifies the source slices, workflow artifacts and verification outcomes. Charts select archived cases and preserve the report units. Phase 2 uses the 77,000-cell comparison. The Phase 4 medium case uses 69,300 cells and a different axial distribution, which accounts for its distinct pressure-drop result.
- `public/assets/airway-full.glb` is the Phase 5 repaired Case 01 STL represented as an indexed GLB with display normals. The later Phase 6 intersection check found global intersections in the full surface. The viewer presents that surface as the anatomical reconstruction, with separate selection of the accepted proximal model.
- `public/assets/airway-proximal.glb` comes from `results/phase6-proximal-run/constant/geometry/proximal.stl`. Both exports preserve the input triangles and apply a rigid axis conversion, centring and SI scaling for display. The static PNGs were rendered from the same triangles.
- `public/assets/phase6-fields.png` is copied from the accepted case. Its figure shows actual cell-centre pressure and speed in the recorded oblique band. Phase 2 figures are labelled as synthetic-study examples. Bundled text copies of the reports allow offline reading. Links within those copies refer to the original repository or to external sources.
- `public/assets/case01/` contains six windowed CT slices and six corresponding transparent mask layers from the source NIfTI volumes. The export checks the shared LPS grid and uses physical voxel spacing to preserve in-plane aspect. The explorer displays orientation markers, with patient right on image left in axial and coronal views. The sagittal views show anterior on image left.
- `public/assets/phase6-mesh-cut.png` plots actual native mesh-face intersections with the central plane of the archived field figure. `public/assets/reports/phase6-verification.json` is an offline copy of the exact Phase 6 verification record. The Phase 4 eccentric diagnostic figure shows recorded residuals from unsuccessful runs.
- The AeroPath record is [Zenodo v1](https://doi.org/10.5281/zenodo.10069289) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). `public/assets/ATTRIBUTION.txt` credits the creators and records the display transformations. The bundle excludes raw CT, annotation volumes, source STLs and solver field archives. Font licences and dependency notices accompany the production build.

The geometry and figures are already included for normal builds. To refresh them from the local evidence on a development machine, install the project Python and Phase 6 requirements in the existing virtual environment and run this from the repository root.

```powershell
.\.venv\Scripts\python.exe web/scripts/prepare_assets.py
.\.venv\Scripts\python.exe web/scripts/prepare_case_study.py
```

The full Phase 5 STL is checked against its recorded SHA-256 before conversion. The second script uses NumPy, NiBabel, Pillow and Matplotlib to regenerate the Case 01 slices and mesh cut and copy the archived evidence. Both scripts work from existing evidence and require the corresponding local source files.

## Verification

Run the data and asset checks inside `web`.

```powershell
npm.cmd test
npm.cmd run build
```

With the production preview running on port 4177, run the browser smoke test. It uses installed Chrome and Playwright Core. Set `CHROME_PATH` for a different Chrome or Chromium location and `EXHIBIT_URL` for a different local server. Screenshots are written under the ignored `.playwright/` directory.

```powershell
npm.cmd run test:browser
```

The smoke test blocks external requests and exercises desktop WebGL, camera reset on the same canvas, fallback after WebGL context loss, and mobile layouts at 320 and 390 px. It also checks CT plane changes and camera synchronization, overlay opacity, workflow navigation, the comparison controls, exact tables, the Phase 6 domain and residual chart, and Judge Mode chapter resumption. The desktop 3D check used Chrome's software-backed WebGL. The exhibit lazy-loads 3D and plotting code. Vite reports size warnings for the lazy 3D and chart chunks.

## Airway explorer and CFD laboratory

Case 02 and Case 03 offer full and proximal geometry, named ports and registered CT/segmentation derivatives. Both tools share the case selection. Case 03 offers the verified 3, 6 and 9 L/min baseline runs. Case 02 offers its verified 6 L/min run. Each field request loads only the selected run. The lab displays sampled native cell fields, cap-relative field sections and inlet-seeded trajectories with play/pause and speed controls. The animation traces steady computed flow.

The offline catalog and SHA-256 manifest are in `public/assets/research-core`. That folder also holds the Case 02 field, both full airway models and the section and CT derivatives. The laboratory reuses the existing `public/assets/case03` geometry, sampled cells and trajectories. Run this from the repository root to regenerate the additions from the local verified cases.

```powershell
.\.venv\Scripts\python.exe web/scripts/prepare_research_core.py
```

The smoke test blocks requests outside the local server and checks navigation, both cases, all four verified flows, registered masking, field switching, sections, playback speed and high-flow static fallback without WebGL.

The final research section links the printable poster, five-minute presentation, Case 03 boundary-sensitivity figure and the Bates comparison. It describes numerical verification, external numerical benchmarking and physical validation in separate evidence cards. The research downloads are served locally by the production build.
