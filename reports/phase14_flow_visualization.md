# Phase 14 · Actual CFD visualizations

The figure pack contains 3D native cell-centre speed and pressure samples, cross-sections with velocity vectors, inlet-seeded paths, pressure versus flow, outlet split and the three-resolution comparison. Velocity and pressure scales are shared with the web viewer across the accepted rates. Cross-section planes are parallel to the caps and offset 2 mm inward from the corresponding cap centroids. The NPZ profiles include plane coordinates and sampled velocity and pressure.

For field sampling, inverse-distance weighting reconstructs cell-centre values at tetrahedron vertices. Cap velocity, outlet pressure and no-slip wall velocity come from the native boundary values. The sampler gates points with native tetrahedron barycentric coordinates. Inlet seeds start 0.04 mm inward with 0.55 mm rim clearance. Midpoint integration limits steps to 0.0006 s or 0.25 mm. Exported VTP paths carry RAS millimetres, speed and advection time. The playback animates this steady field. Track counts are not a measure of branch flow split.

- 3 L/min used 107 seeds and rendered 107 trajectories. Termination counts {'outlet_left': 52, 'outlet_right': 54, 'time_limit': 1}.
- 6 L/min used 107 seeds and rendered 107 trajectories. Termination counts {'outlet_left': 52, 'outlet_right': 52, 'time_limit': 3}.
- 9 L/min used 107 seeds and rendered 107 trajectories. Termination counts {'outlet_left': 52, 'outlet_right': 52, 'time_limit': 3}.

Unconfirmed endpoints can reflect near-wall slow flow, time limits or numerical point location. The native fluxes supply the quantitative outlet balance.
