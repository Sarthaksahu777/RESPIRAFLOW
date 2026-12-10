export type Status = 'verified' | 'illustrative' | 'unsuccessful'
export type Phase = 1 | 2 | 3 | 4 | 5 | 6

export type Metric = { id: string; label: string; unit: string; digits: number; reference?: number }
export type Sample = { label: string; values: Record<string, number>; detail?: string }
export type Experiment = {
  id: string
  phase: Phase
  title: string
  axis: string
  description: string
  caveat: string
  status: Status
  metrics: readonly Metric[]
  samples: readonly Sample[]
}

export const asset = (name: string) => `${import.meta.env?.BASE_URL ?? './'}assets/${name}`
export const source = (phase: Phase) => asset(`reports/phase${phase}.txt`)
export const reportFiles: Record<Phase, string> = {
  1: 'reports/phase1/review.md',
  2: 'reports/phase2/report.md',
  3: 'reports/phase3/report.md',
  4: 'reports/phase4/report.md',
  5: 'reports/phase5/report.md',
  6: 'reports/phase6/report.md',
}
export const number = (value: number, digits: number) => value.toLocaleString('en-US', {
  minimumFractionDigits: digits,
  maximumFractionDigits: digits,
})

const pressure = { id: 'pressure', label: 'Pressure drop', unit: 'Pa', digits: 5 }
const speed = { id: 'peak', label: 'Peak cell-centre speed', unit: 'm/s', digits: 3 }
const throat = { id: 'throat', label: 'Mean axial speed at throat', unit: 'm/s', digits: 3 }
const resistance = { id: 'resistance', label: 'Estimated resistance', unit: 'Pa·s/m³', digits: 1 }
const pressureError = { id: 'error', label: 'Error versus analytical pressure', unit: '%', digits: 3 }

const pipeAnalytical = 0.217200
const pipeFine = 0.21835147
export const benchmarkError = 100 * (pipeFine / pipeAnalytical - 1)

export const experiments: readonly Experiment[] = [
  {
    id: 'pipe', phase: 1, title: 'Straight-pipe benchmark', axis: 'Reference or CFD mesh',
    description: 'Compare the computed pressure drop with the Hagen–Poiseuille analytical solution.',
    caveat: 'The benchmark uses a rigid circular pipe at prescribed laminar flow. The analytical relation is Δp = 8μQΔz/(πR⁴). Agreement quantifies numerical error for this known solution before moving to complex geometries.',
    status: 'verified', metrics: [{...pressure, digits: 8, reference: pipeAnalytical}, pressureError],
    samples: [
      { label: 'Analytical', values: { pressure: pipeAnalytical, error: 0 } },
      { label: 'Coarse', values: { pressure: .22152511, error: 100 * (.22152511 / pipeAnalytical - 1) }, detail: '6,440 cells' },
      { label: 'Medium', values: { pressure: .21927693, error: 100 * (.21927693 / pipeAnalytical - 1) }, detail: '23,100 cells' },
      { label: 'Fine', values: { pressure: pipeFine, error: benchmarkError }, detail: '72,080 cells' },
    ],
  },
  {
    id: 'paired', phase: 2, title: 'Normal vs. narrowed', axis: 'Idealised airway',
    description: 'At the same inlet flow, the symmetric narrowing doubles the mean throat speed and produces a larger pressure drop.',
    caveat: 'The narrowing reduces area by 50%. Δp is the difference in area-weighted static gauge pressure between z = 70 and 140 mm. Mean axial speed is plane flow divided by mesh area. Resistance is Δp divided by inlet flow at this operating point.',
    status: 'verified', metrics: [pressure, throat, speed, resistance],
    samples: [
      { label: 'Normal', values: { pressure: .051137711, throat: .50170336, peak: .99977941, resistance: 325.55278 } },
      { label: '50% narrowing', values: { pressure: .36110281, throat: 1.0034067, peak: 1.3111815, resistance: 2298.8519 } },
    ],
  },
  {
    id: 'area', phase: 3, title: 'Area reduction', axis: 'Area reduction (%)',
    description: 'Compare the normal reference and three recorded symmetric reductions in lumen area.',
    caveat: 'The narrower cases share a 20 mm narrowing length and a prescribed flow of 1.5708 × 10⁻⁴ m³/s.',
    status: 'verified', metrics: [pressure, throat, speed, resistance],
    samples: [
      { label: '0', values: { pressure: .0511377, throat: .501703, peak: .999779, resistance: 325.553 } },
      { label: '25', values: { pressure: .0833691, throat: .668938, peak: 1.06437, resistance: 530.744 } },
      { label: '50', values: { pressure: .361103, throat: 1.00341, peak: 1.31118, resistance: 2298.85 } },
      { label: '65', values: { pressure: 1.14119, throat: 1.43344, peak: 1.724, resistance: 7265.06 } },
    ],
  },
  {
    id: 'length', phase: 3, title: 'Narrowing length', axis: 'Narrowed length (mm)',
    description: 'The three solved lengths have a non-monotonic pressure-drop response over the measurement interval.',
    caveat: 'Area reduction is 50% and inlet flow is fixed. The sparse set does not establish a general length trend.',
    status: 'verified', metrics: [pressure, throat, speed, resistance],
    samples: [
      { label: '10', values: { pressure: .395063, throat: 1.00341, peak: 1.32871, resistance: 2515.05 } },
      { label: '20', values: { pressure: .361103, throat: 1.00341, peak: 1.31118, resistance: 2298.85 } },
      { label: '30', values: { pressure: .381858, throat: 1.00341, peak: 1.32788, resistance: 2430.98 } },
    ],
  },
  {
    id: 'flow', phase: 3, title: 'Prescribed flow', axis: 'Inlet flow (× 10⁻⁴ m³/s)',
    description: 'Three prescribed flows through the same synthetic narrowing produce different pressure drops and resistance estimates.',
    caveat: 'The 50% area reduction and 20 mm length are held fixed. All flow inputs are engineering conditions.',
    status: 'verified', metrics: [pressure, throat, speed, resistance],
    samples: [
      { label: '0.785398', values: { pressure: .0979868, throat: .501703, peak: .670558, resistance: 1247.61 } },
      { label: '1.5708', values: { pressure: .361103, throat: 1.00341, peak: 1.31118, resistance: 2298.85 } },
      { label: '2.35619', values: { pressure: .798262, throat: 1.50511, peak: 1.94247, resistance: 3387.93 } },
    ],
  },
  {
    id: 'mesh', phase: 4, title: 'Mesh refinement', axis: 'Geometry and mesh resolution',
    description: 'The stenotic pressure drop changes by +9.110% from coarse to medium and +1.299% from medium to fine.',
    caveat: 'Mesh sensitivity was measured across these three grids. Formal mesh independence was not established.',
    status: 'verified', metrics: [pressure, throat, speed],
    samples: [
      { label: 'Normal coarse', values: { pressure: .0517773, throat: .504221, peak: .999996 }, detail: '19,320 cells' },
      { label: 'Normal medium', values: { pressure: .0511377, throat: .501703, peak: .999782 }, detail: '69,300 cells' },
      { label: 'Normal fine', values: { pressure: .0508998, throat: .500712, peak: .999826 }, detail: '243,270 cells' },
      { label: 'Narrowed coarse', values: { pressure: .3294705, throat: 1.008442, peak: 1.284975 }, detail: '19,320 cells' },
      { label: 'Narrowed medium', values: { pressure: .3594844, throat: 1.003407, peak: 1.309244 }, detail: '69,300 cells' },
      { label: 'Narrowed fine', values: { pressure: .3641529, throat: 1.001424, peak: 1.316621 }, detail: '243,270 cells' },
    ],
  },
  {
    id: 'profile', phase: 4, title: 'Inlet profile', axis: 'Prescribed velocity profile',
    description: 'The quartic profile increases the predicted pressure drop by 8.491% compared with the parabolic profile.',
    caveat: 'Both inlet profiles are normalised to the same total flow on the Phase 4 medium stenotic mesh.',
    status: 'verified', metrics: [pressure, throat, speed, resistance],
    samples: [
      { label: 'Parabolic', values: { pressure: .3594844, throat: 1.003407, peak: 1.309244, resistance: 2288.549 } },
      { label: 'Quartic', values: { pressure: .3900069, throat: 1.003407, peak: 1.220502, resistance: 2482.861 } },
    ],
  },
  {
    id: 'radius', phase: 4, title: 'Throat radius', axis: 'Radius change from reference',
    description: 'A 1% smaller radius raises pressure drop by 7.774%. A 1% larger radius lowers it by 7.237%.',
    caveat: 'This is a local sensitivity of the controlled synthetic geometry at matched flow.',
    status: 'verified', metrics: [pressure, throat, speed, resistance],
    samples: [
      { label: '−1%', values: { pressure: .3874294, throat: 1.023780, peak: 1.327145, resistance: 2466.452 } },
      { label: 'Reference', values: { pressure: .3594844, throat: 1.003407, peak: 1.309244, resistance: 2288.549 } },
      { label: '+1%', values: { pressure: .3334675, throat: .983636, peak: 1.292080, resistance: 2122.920 } },
    ],
  },
]

export const findings = {
  eccentric: {
    status: 'unsuccessful' as const, phase: 4 as const, title: 'Eccentric stenosis did not converge',
    detail: 'The residual criteria failed. Quantitative pressure and velocity comparisons were withheld, even where terminal conservation checks passed.',
  },
  pilot: {
    status: 'unsuccessful' as const, phase: 6 as const, title: 'Four-outlet pilot rejected',
    detail: 'The original domain failed mesh acceptance. Its diagnostic solver run reached non-finite pressure residuals at iteration 4.',
    link: asset('reports/four-outlet-pilot.txt'),
  },
}

export const proximal = {
  phase: 6 as const, status: 'verified' as const, title: 'AeroPath Case 01',
  description: 'Trachea, carina and the proximal right and left main bronchi.',
  caveat: 'The 6 L/min inlet flow and equal outlet pressures are prescribed engineering conditions. The geometry comes from CT. Independent physiological measurements were unavailable.',
  cells: 190570, flow: 6, drop: .08201922110516029, peak: .41296603603060145,
  right: 59.88104156646292, left: 40.11895843353709, resistance: 820.1922110516032,
  imbalance: 9.81001168970028e-8, iterations: 199, residual: 9.47289500620494e-8,
  residualLimit: 1e-7, imbalanceLimit: .5,
  residuals: { p: 9.47289500620494e-8, Ux: 7.69735497054599e-8, Uy: 5.1204467970301e-8, Uz: 4.77248089869165e-8 },
  verificationFile: 'results/phase6-proximal-corrected/verification.json',
  verificationAsset: 'reports/phase6-verification.json',
  meshFile: 'results/phase6-proximal-corrected/checkMesh.log',
  mesh: { regions: 1, maxSkewness: 3.82, minDeterminant: .001534 },
  capPressure: 0, inlets: 1, outlets: 2,
  inputs: { density: 1.204, viscosity: 1.81e-5, temperature: 20 },
}

export const splitExperiment: Experiment = {
  id: 'split', phase: 6, title: 'Bronchial flow split', axis: 'Outlet',
  description: 'Percentage of the computed total outlet flow through each main bronchus.',
  caveat: proximal.caveat, status: 'verified',
  metrics: [{ id: 'split', label: 'Share of outlet flow', unit: '%', digits: 2 }],
  samples: [
    { label: 'Right main', values: { split: proximal.right } },
    { label: 'Left main', values: { split: proximal.left } },
  ],
}

export const residualExperiment: Experiment = {
  id: 'residual', phase: 6, title: 'Steady solver convergence', axis: 'Solved field',
  description: 'All four terminal initial residuals are below the Phase 6 limit.',
  caveat: 'Residual convergence measures iterative convergence on the accepted mesh. It gives no estimate of discretisation error.',
  status: 'verified',
  metrics: [{ id: 'residual', label: 'Terminal initial residual', unit: 'dimensionless', digits: 10, reference: proximal.residualLimit }],
  samples: Object.entries(proximal.residuals).map(([label, residual]) => ({ label, values: { residual } })),
}

export const anatomy = {
  phase: 5 as const, status: 'verified' as const, triangles: 311152,
  spacing: '0.684 × 0.684 × 0.500 mm',
  doi: 'https://doi.org/10.5281/zenodo.10069289',
  license: 'https://creativecommons.org/licenses/by/4.0/',
  creators: 'Erlend Hofstad, David Bouget, Andre Pedersen, Karen-Helene Støverud, Thomas Langø and Håkon Olav Leira',
  title: 'AeroPath: An airway segmentation benchmark dataset with challenging pathology',
}

export const flowSchematic = {
  status: 'illustrative' as const,
  caption: 'Conceptual longitudinal section showing the same prescribed flow through a wider and a narrower lumen.',
}

export const pipeline = [
  ['CT acquisition', 'AeroPath Case 01', 'The chest CT provides a volumetric anatomical reference with known voxel spacing.'],
  ['Segmentation', '3D Slicer', 'The airway annotation identifies the lumen on the CT grid.'],
  ['3D reconstruction', '3D Slicer', 'Voxel labels become a continuous triangulated surface that can be inspected in 3D.'],
  ['Surface preparation', 'CGAL and Python', 'Repair the surface, inspect topology, cut the proximal branches and cap the three openings.'],
  ['Computational meshing', 'Gmsh 4.15.2', 'Generate volume cells, preserve the boundary patches and correct defects before solving.'],
  ['Boundary conditions', 'OpenFOAM case dictionaries', 'Prescribe engineering inflow and equal outlet gauge pressure. Rigid stationary walls impose no slip.'],
  ['CFD solve', 'OpenFOAM Foundation 14', 'Solve the steady incompressible equations and examine pressure and velocity residuals.'],
  ['Post-processing', 'OpenFOAM and Python', 'Extract face fluxes, cell-centre velocities and area-weighted boundary pressure.'],
  ['Interpretation', 'RespiraFlow', 'Check mass conservation, then report the computed values with their geometry and assumptions.'],
] as const
