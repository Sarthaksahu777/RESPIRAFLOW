# Five-minute science-fair talk

Use the exhibition presentation PDF. The times total 5:00.

## 0:00–0:35 · The question

Look at this airway and imagine a fixed volume of air entering from the top. How much goes to each lung branch, and how much pressure is needed to drive it? Our research question is: How does patient-derived airway geometry influence airflow distribution and pressure losses, and what additional functional information can CFD provide beyond anatomical imaging? A CT image shows the passage. It does not supply those flow measurements. Our aim was to calculate them for a clearly documented engineering condition.

## 0:35–1:15 · From scan to model

We used a public AeroPath airway. The CT provides anatomical detail, and the segmentation lets us reconstruct an estimate of the air-filled lumen. This is the tracheal inlet, this ridge is the carina, and these are the two main bronchi. We cropped the lumen and capped each of those openings. The mesh divides the fluid into cells, where the solver balances volume flux and momentum. For this comparison the wall is rigid, the inlet flow is prescribed, and the baseline outlet gauge pressures are equal.

## 1:15–2:00 · Inspect what CFD calculated

At six litres per minute, this is the computed velocity field. The coloured paths start at the real inlet of the reconstructed domain and reach both bronchi. Colour gives speed. The moving particles advance through one steady solution, so playback does not represent a breathing cycle. Under the equal-pressure setup, 48.84 percent of the flow went to the right branch. The static drop was 0.24384 pascals. The total-pressure loss was 0.12531 pascals. Total pressure includes the contribution of local speed, which matters because the two outlets have different velocity distributions.

## 2:00–2:55 · Compare flow and resolution

The left plot compares three, six and nine litres per minute. Both pressure measures rise, even though the geometry and mesh stay fixed. The right plot asks a different question. It keeps the flow at six litres per minute and changes the grid. The static drop rose by 7.80 percent between coarse and fine and by 1.75 percent between fine and refined. Total loss increased and then decreased. The cases conserved volume flow, and their residual checks passed. Neither check by itself shows that a predicted pressure has stopped changing as the cells get smaller. That is why we keep both comparisons visible.

## 2:55–3:35 · Change one assumption

We also changed one boundary assumption at a time on the same refined mesh. First, we put more of the inlet flow near the center and less near the wall, while holding total flow constant. The static drop fell and the total loss rose. Then we raised only the right outlet pressure by 0.050 pascals, which reduced its share of flow. These examples show how the same anatomy can give a different computed answer when the model inputs change.

## 3:35–4:20 · Three levels of evidence

We separate three types of evidence. First, our pipe benchmark, solver histories and flux balance test how the numerics behave. Second, Bates and colleagues provide a different trachea with a published computational reference. Its archived geometry and plots let us investigate numerical differences. Missing exact pressure stations and machine-readable fields limit direct comparison. Third, Mylavarapu and colleagues actually put instruments in a physical replica and compared measurements with simulation at the same conditions. That experiment demonstrates what a validation study looks like. Case 03 has no corresponding experiment.

## 4:20–5:00 · What we learned

So what does CFD add to imaging? The image supplies shape. The simulation supplies estimates of velocity, branch split and pressure, as long as we state the geometry, model and conditions used. The mesh and boundary studies tell us which parts of the answer changed when we changed the calculation. If you choose a different recorded flow rate in the exhibit, you can follow those changes yourself. The data, solver checks and limitations are linked below the viewer.
