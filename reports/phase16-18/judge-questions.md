# Judge questions and answers

**What problem did you investigate?**  
How does patient-derived airway geometry influence airflow distribution and pressure losses, and what additional functional information can CFD provide beyond anatomical imaging?

**What can you see in CT, and what needs a simulation?**  
CT records anatomy. A segmentation turns air voxels into an estimated lumen. Pressure, flow split and velocity require equations and boundary conditions. The simulation adds those conditional quantities.

**Why is the flow split close to 50:50?**  
For Case 03 at 6 L/min with both outlets fixed at the same static pressure, the right share was 48.84%. It follows from the two branches and their imposed pressure conditions. Raising right-outlet pressure by 0.050 Pa decreased the right share to 47.14%.

**Why is total pressure different from static pressure?**  
Total pressure includes the local kinetic contribution. The static drop and total loss use explicitly stated averaging conventions. At the same flow, the center-weighted inlet decreased the static drop and increased total loss by changing the entering velocity distribution.

**How did you check the calculations?**  
The pipe benchmark tested an analytical limit. The airway cases passed mesh, residual and mass-balance checks. The three tested grids disagree in pressure by a measurable amount. The fine-to-refined change was 1.75% for static loss and total loss was non-monotonic.

**What was externally compared?**  
The Bates near-DNS and LES represent published numerical evidence at 30 L/min in a separate geometry. Our screen and figure comparisons are documented separately, including the unresolved pressure registration. Mylavarapu's physical replica experiment demonstrates how to validate with matched measurements under its own conditions.

**Is this patient diagnosis or a breathing animation?**  
It is a computational research study of a public anatomical case. The colours and paths derive from a steady velocity field. Clinical diagnosis, time-varying physiology and outcome prediction require different evidence.

**What would strengthen your answer?**  
A same-geometry physical mock-up with flow meters and calibrated pressure taps, alternative segmentations, a systematically refined family and measured distal boundary conditions would each test a specific unresolved assumption.
