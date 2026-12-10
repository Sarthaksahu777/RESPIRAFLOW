# RespiraFlow Phase 6–7 checkpoint

**10 December 2026.** Phase 6 completed accepted proximal airway CFD. Phase 7 completed the repo-local RSBVP exhibition site. The existing Git head is the Phase 6 commit. Phase 7 changes are still in the developer working tree for review.

## Scientific baseline

Phase 6 at commit `b5f8ed6` used the repaired AeroPath Case 01 reconstruction to derive a proximal trachea and two-main-bronchus model. The 190,570-cell mesh passed the OpenFOAM 14 checks. The steady calculation at a prescribed 6 L/min converged after 199 iterations with a terminal mass imbalance of 9.81 × 10⁻⁸%. Static pressure drop was 0.08202 Pa, peak cell-centre speed 0.4130 m/s, estimated resistance 820.2 Pa·s/m³, and right-to-left outlet share 59.88% to 40.12%. The numerical checks apply to the stated engineering conditions and mesh. Independent measurements are needed for physical validation. [Phase 6 report](reports/phase6/report.md)

The earlier full-surface audit found intersections. The four-outlet pilot failed mesh acceptance and its diagnostic solve diverged. The Phase 3–4 eccentric stenosis also failed the convergence criteria. The exhibit preserves those outcomes alongside accepted cases. The Phase 4 medium synthetic mesh uses 69,300 cells, while the Phase 2 comparison uses 77,000, so the two pressure-drop values belong to distinct mesh setups. [Four-outlet pilot](reports/phase6/four_outlet_pilot.md) · [Phase 4 report](reports/phase4/report.md)

## Phase 7 implementation

| Location | Contents |
| --- | --- |
| `web/src/App.tsx` and `web/src/styles.css` | Responsive single-page exhibit, sticky navigation, pipeline, evidence, future research and credits. |
| `web/src/components/AirwayViewer.tsx` and `AirwayCanvas.tsx` | Lazy Three.js and React Three Fiber view with orbit, pan, zoom, in-place camera reset and optional rotation. An actual surface rendering covers unavailable or lost WebGL contexts. |
| `web/src/components/Experiments.tsx` and `Chart.tsx` | Apache ECharts comparisons, exact-value tables, the Phase 6 field image and outlet chart, and discrete exploration of archived experiments. |
| `web/src/data/projectData.ts` | Typed phase, source, value, unit, status and caveat records. |
| `web/src/components/Presentation.tsx` | Nine-slide Judge Mode with keyboard navigation, progress controls, fullscreen support and presenter cues. |
| `web/public/assets/` | Two indexed AeroPath GLBs, their static renderings, the actual Phase 6 field image, two Phase 2 figures, local report text, dataset attribution and font licences. |
| `web/scripts/` | Display-asset regeneration from local scientific evidence, three data and bundle checks, and a production browser smoke test. |

The client uses React 19, TypeScript, Vite 8, Three.js, React Three Fiber, Drei, Apache ECharts, Motion, Lucide and custom CSS. Package versions are pinned in `web/package-lock.json`. Fonts are bundled locally. The site loads recorded results. Its experiment controls select existing cases, and no solver is invoked by the site. Raw CT, label files, solver fields and private runtime artifacts are excluded.

## Verification and local exhibition run

- Windows x64 Node.js 24.24.0 installed the lockfile with `npm ci`. All three `npm test` checks passed. `npm run build` passed TypeScript checks and generated 40 production files totalling 13.86 MB in `web/dist/`.
- The initial Vite preview and final Python static server loaded the site in Chrome 158. Production smoke testing blocked all external requests and observed no browser console errors. It exercised the actual desktop WebGL geometry with software rendering, camera reset without replacing the canvas, context-loss fallback, navigation and layouts at 320 and 390 px, chart controls, exact tables, the pipeline and Judge Mode.
- Vite reports a larger lazy Three.js viewer chunk. The live 3D view depends on browser WebGL 2 and graphics support. A rendering from the corresponding GLB geometry is available on systems without it. The physical exhibition laptop and display still need an on-site rehearsal.
- The distributable is the complete `web/dist/` folder. For a rehearsal, serve it with `python -m http.server 4177 --bind 127.0.0.1 --directory web/dist` from the repository root. Browse to `http://127.0.0.1:4177/`. [Install, build and exercise the exhibit](web/README.md)

## Git state

At the checkpoint, `main` and the local `origin/main` tracking ref point to `b5f8ed6` (Complete Phase 6: proximal airway CFD feasibility). Phase 5 remains at `4ea5044` in history. The index is empty. The root README and Phase Plan are modified, and `web/` plus this checkpoint are untracked. Earlier phase source, reports and native evidence were preserved. Tooling, original local data, dependency folders, browser screenshots and the production build are ignored. Phase 7 was neither committed nor pushed.

## Phase 7 exhibition enhancement

**10 December 2026.** The baseline for this update is Phase 7 commit `8f0fbe2`, tracked locally by `origin/main`. The earlier Git-state notes record the state before that commit.

- Added a nine-stage guided walkthrough with Case 01 imaging, the reconstructed and prepared surfaces, a cut through the accepted native volume mesh, recorded CFD fields and numerical checks. The boundary diagram is labelled as illustrative.
- Added six registered CT and mask slice pairs with anatomical direction markers and an approximately plane-linked 3D camera. The PNGs are cropped, windowed, aspect-corrected derivatives of the public Case 01 files. [AeroPath v1 and CC BY 4.0](https://doi.org/10.5281/zenodo.10069289)
- Added five interactive comparisons, a Phase 1?6 verification matrix with partial and unsuccessful outcomes, and direct access to the Phase 6 native verification record. The case review found anatomical imaging and engineering results. Paired independent physiological measurements remain unavailable.
- Expanded Judge Mode to ten chapters with direct exhibit links and chapter resumption. [Exhibition setup, controls and asset provenance](web/README.md)
- All five data and asset tests and the TypeScript production build passed. The production Chrome smoke test passed with external requests blocked. It checked desktop WebGL, camera reset and context loss, the CT overlay and camera linkage, all five comparisons, Judge Mode resumption, and mobile layouts at 320 and 390 px. The build contains 56 files totalling 14.67 MB. The physical exhibition display remains to be checked on site.

## Phase 8 handoff

Phase 8 begins with the evidence already checked in the Phase 1–6 reports and the exhibit. Review that evidence before choosing the final report, poster or manuscript scope.

1. Build the literature matrix from the proposal references. Verify exact citations and distinguish benchmark reproduction, controlled sensitivity experiments and the CT-derived feasibility demonstration.
2. Carry forward accepted results with their units, pressure-sampling definitions, prescribed flows and mesh provenance. Keep the eccentric and four-outlet failures in the record. Review the small retained carinal connection and the missing physiological validation with a supervisor.
3. Audit claims of novelty and select figures that support only the demonstrated findings. Preserve dataset attribution and license conditions on any display derivatives.
4. Seek domain review before making clinical or generalizability claims. Use the exhibit for scientific communication and capture any questions that need a follow-up analysis.

The later AeroPath Case 03 geometry, numerical studies and exhibit work have a separate [Phase 8–15 checkpoint](RespiraFlow_PROGRESS_PHASE_8-15.md).
