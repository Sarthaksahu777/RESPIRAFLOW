# RespiraFlow exhibition site

This static single-page exhibit presents RespiraFlow Phases 1–6. It includes the full AeroPath Case 01 reconstruction, the proximal CFD domain, recorded comparisons and a nine-slide guided presentation. The web application reads bundled assets and verified data. The scientific engine and its solver cases remain in the parent repository.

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

Choose **Start guided presentation**. Use Right and Left or Page Down and Page Up to move between nine slides, Home or End to jump, and Escape to leave the presentation. The fullscreen control uses browser fullscreen where supported. The presenter drives the pace. In the airway viewer, drag to orbit, scroll or pinch to zoom and right-drag or use two fingers to pan. Keyboard equivalents are shown below the anatomy viewer. Phase 6 charts and fields can be selected independently.

## Evidence and assets

- `src/data/projectData.ts` holds typed, sourced measurements, caveats and explicit failure records. Charts select archived cases and preserve the report units. Phase 2 uses the 77,000-cell comparison. The Phase 4 medium case uses 69,300 cells and a different axial distribution, which accounts for its distinct pressure-drop result.
- `public/assets/airway-full.glb` is the Phase 5 repaired Case 01 STL represented as an indexed GLB with display normals. The later Phase 6 intersection check found global intersections in the full surface. The viewer presents that surface as the anatomical reconstruction, with separate selection of the accepted proximal model.
- `public/assets/airway-proximal.glb` comes from `results/phase6-proximal-run/constant/geometry/proximal.stl`. Both exports preserve the input triangles and apply a rigid axis conversion, centring and SI scaling for display. The static PNGs were rendered from the same triangles.
- `public/assets/phase6-fields.png` is copied from the accepted case. Its figure shows actual cell-centre pressure and speed in the recorded oblique band. Phase 2 figures are labelled as synthetic-study examples. Bundled text copies of the reports allow offline reading. Links within those copies refer to the original repository or to external sources.
- `public/assets/ATTRIBUTION.txt` credits AeroPath Case 01 and records the display transformations. The bundle excludes raw CT, annotation volumes, source STLs and solver field archives. Font licences and dependency notices accompany the production build.

The geometry and figures are already included for normal builds. To refresh them from the local evidence on a development machine, install the project Python and Phase 6 requirements in the existing virtual environment and run this from the repository root.

```powershell
.\.venv\Scripts\python.exe web/scripts/prepare_assets.py
```

The full Phase 5 STL is checked against its recorded SHA-256 before conversion. This command regenerates display assets from existing files. It does not run a simulation.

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

The smoke test blocks external requests and exercises desktop WebGL, camera reset on the same canvas, fallback after WebGL context loss, and mobile layouts at 320 and 390 px. It also checks chart and table controls, the pipeline and Judge Mode. The desktop 3D check used Chrome's software-backed WebGL. The exhibit lazy-loads 3D and plotting code. The viewer's roughly 1 MB JavaScript chunk triggers Vite's size warning.
