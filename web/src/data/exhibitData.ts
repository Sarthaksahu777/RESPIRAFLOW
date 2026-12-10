import type { Phase } from './projectData'

export type Plane = 'axial' | 'coronal' | 'sagittal'
type Slice = { index: number; label: string; detail: string }
type SlicePlane = {
  id: Plane
  label: string
  directions: readonly [top: string, right: string, bottom: string, left: string]
  slices: readonly Slice[]
}

export const ctPlanes: readonly SlicePlane[] = [
  { id: 'axial', label: 'Axial', directions: ['A', 'L', 'P', 'R'], slices: [
    { index: 560, label: 'Tracheal level', detail: 'The tracheal lumen appears as a central dark opening on this cross-section.' },
    { index: 490, label: 'Bronchial level', detail: 'Farther down the chest, the mask follows separate airway openings.' },
  ] },
  { id: 'coronal', label: 'Coronal', directions: ['S', 'L', 'I', 'R'], slices: [
    { index: 275, label: 'Central bifurcation', detail: 'Follow the labelled trachea down to the main bronchi. Teal marks the airway lumen.' },
    { index: 256, label: 'Anterior slice', detail: 'A slice farther forward captures more of the upper airway and different branch segments.' },
  ] },
  { id: 'sagittal', label: 'Sagittal', directions: ['S', 'P', 'I', 'A'], slices: [
    { index: 260, label: 'Near midline', detail: 'A side view through the central airway column.' },
    { index: 240, label: 'Right of midline', detail: 'This nearby side slice intersects a different path through the branching lumen.' },
  ] },
]

export const ctAsset = (plane: Plane, index: number, layer: 'ct' | 'mask') =>
  `case01/${plane}-${index}-${layer}.png`

export const workflowEvidence: readonly { why: string; output: string; phase: Phase }[] = [
  { why: 'The CT provides the spatial reference used to locate the lumen and keep the reconstruction at anatomical scale.', output: 'Windowed axial CT slice from the supplied Case 01 volume.', phase: 5 },
  { why: 'The label identifies which voxels belong to the airway lumen so the reconstruction follows its boundary.', output: 'The supplied airway annotation on the same CT slice. The project inspected it in 3D Slicer.', phase: 5 },
  { why: 'A continuous surface makes the shape and branching pattern available for inspection and later domain preparation.', output: 'Actual Phase 5 repaired surface exported for display.', phase: 5 },
  { why: 'A bounded domain with named openings gives the solver a closed region with well-defined inlet, outlets and wall.', output: 'Actual Phase 6 trachea and proximal main bronchi after clipping, remeshing and capping.', phase: 6 },
  { why: 'Volume cells let the solver approximate the flow equations locally and exchange flux across shared faces.', output: 'Oblique cut through the accepted native Phase 6 volume mesh. Lines show intersections with actual mesh faces.', phase: 6 },
  { why: 'The solver needs explicit conditions at every opening and at the wall. These choices affect the resulting pressure and flow split.', output: 'Illustrative boundary diagram. The labels describe the prescribed Phase 6 engineering conditions.', phase: 6 },
  { why: 'Iterative residual checks track how well the discretised equations are satisfied before fields are interpreted.', output: 'Recorded terminal solver residuals and Phase 6 convergence criterion.', phase: 6 },
  { why: 'Field samples and patch summaries turn the solution into quantities that can be compared and audited.', output: 'Recorded cell-centre static gauge pressure and speed in the Phase 6 oblique band.', phase: 6 },
  { why: 'Reference solutions, sensitivity tests and conservation checks establish the scope of the numerical evidence.', output: 'Phase 1 analytical and computed pressure drops. Later phases add controlled tests and a separate Case 01 conservation check.', phase: 1 },
]

export const evidenceMatrix: readonly {
  phase: Phase
  test: string
  state: 'Completed' | 'Partial' | 'Unsuccessful'
  result: string
  meaning: string
  limit: string
  report?: 'pilot'
}[] = [
  { phase: 1, test: 'Analytical benchmark', state: 'Completed', result: 'Fine-mesh pressure drop within 0.53% of Hagen–Poiseuille.', meaning: 'Numerical agreement with a known solution.', limit: 'Applies to the straight circular benchmark at its specified flow.' },
  { phase: 2, test: 'Normal and stenotic pair', state: 'Completed', result: 'With matched flow, the narrowed throat doubled mean axial speed and increased sampled pressure drop.', meaning: 'A controlled computational comparison.', limit: 'The pressure drop applies to the stated measurement interval and operating point.' },
  { phase: 3, test: 'Geometry and flow sweeps', state: 'Partial', result: 'Eight of nine cases passed. The eccentric case failed to converge.', meaning: 'Recorded responses to area reduction, length and prescribed flow.', limit: 'Eccentric pressure and velocity were withheld. The length sweep was sparse.' },
  { phase: 4, test: 'Numerical and parameter sensitivity', state: 'Partial', result: 'Pressure changed with mesh, profile and radius. The eccentric diagnostic still failed the convergence gate.', meaning: 'Sensitivity to selected numerical and model inputs.', limit: 'Formal mesh independence remains unestablished.' },
  { phase: 5, test: 'CT-to-surface reconstruction', state: 'Completed', result: 'The repaired STL passed the Phase 5 topology audit.', meaning: 'Imaging-to-geometry feasibility on Case 01.', limit: 'The later audit found intersections in the full surface. Distal branch completeness remains unverified.' },
  { phase: 6, test: 'Proximal airway CFD', state: 'Completed', result: 'Accepted mesh, residual convergence and terminal conservation all passed.', meaning: 'One converged CT-derived engineering case.', limit: 'One mesh, prescribed flow, equal outlet pressures and no paired physiological measurements.' },
  { phase: 6, test: 'Four-outlet pilot', state: 'Unsuccessful', result: 'Mesh acceptance failed. The diagnostic run diverged.', meaning: 'A documented failed attempt that motivated the proximal revision.', limit: 'Its fields are excluded from quantitative comparison.', report: 'pilot' },
]

export const validation = [
  { title: 'Numerical verification', text: 'Check that the discretised model solves the stated equations with acceptable error, residuals and conservation.' },
  { title: 'Physical validation', text: 'Compare computed outputs with independent measurements taken under matching geometry and flow conditions.' },
  { title: 'Clinical validation', text: 'Evaluate performance for a defined clinical use in an appropriate study population with suitable clinical evidence.' },
] as const
