# Source-linked literature review

| Source | What it establishes | Relevance to RespiraFlow |
| --- | --- | --- |
| [AeroPath dataset v1](https://doi.org/10.5281/zenodo.10069289) | Public airway imaging and segmentation, released under CC BY 4.0. | Geometry provenance. The segmentation is a reconstruction and supplies no patient flow or pressure reference for Case 03. |
| [Bates et al., Data in Brief 2017](https://doi.org/10.1016/j.dib.2016.11.091) | A 30 L/min Case B numerical benchmark with near-DNS and LES, anatomical geometry, selected profiles and pressure/turbulence summaries. | Tests external computational agreement. Figure-based digitization and unavailable solver arrays limit the reproducible comparison. |
| [Bates et al., Respiratory Physiology & Neurobiology 2016](https://doi.org/10.1016/j.resp.2016.09.002) | Investigates how curvature, constriction and glottal-jet behavior can affect computed losses. Gives companion boundary conditions and the spatial definition of pressure loss. | Motivates looking beyond a lumen diameter. The independent study's geometries and rates are distinct from Case 03. |
| [Mylavarapu et al., Journal of Biomechanics 2009](https://doi.org/10.1016/j.jbiomech.2009.03.035) | Compares CFD to measurements in a physical replica at 200 L/min peak expiration. | Illustrates matched physical validation. The experiment provides no direct comparison with the 3–9 L/min Case 03 engineering runs. |

Anatomical suitability, numerical accuracy and correspondence with measured physiology require different evidence. Pressure comparisons also require a shared definition of static versus total pressure, matched sampling planes, and a consistent flow direction and rate.
