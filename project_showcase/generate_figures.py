"""Generate dossier SVG diagrams and evidence plots from documented values."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).parent
for d in ['diagrams','results']:(ROOT/d).mkdir(exist_ok=True)
def diagram(name,title,steps,subtitle=''):
    w=1200; h=210
    boxes=''.join(f'<rect x="{30+i*145}" y="65" width="128" height="72" rx="12" fill="#18303b" stroke="#71d7c9"/><text x="{94+i*145}" y="96" text-anchor="middle" fill="#f3f6f7" font-size="15">{s}</text>' for i,s in enumerate(steps))
    arrows=''.join(f'<path d="M {158+i*145} 101 h 12 l -5 -5 m 5 5 l -5 5" fill="none" stroke="#efbd7c" stroke-width="3"/>' for i in range(len(steps)-1))
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><rect width="100%" height="100%" fill="#101a24"/><text x="30" y="38" fill="#fff" font-size="24" font-family="Arial">{title}</text>{boxes}{arrows}<text x="30" y="182" fill="#aab8c2" font-size="14">{subtitle}</text></svg>'
    (ROOT/'diagrams'/f'{name}.svg').write_text(svg,encoding='utf8')
diagram('research-pipeline','CT to computational airflow',['CT','Segmentation','3D airway','Mesh','OpenFOAM','Analysis','Visualization'],'Geometry and flow fields are computed under documented engineering assumptions.')
diagram('software-architecture','RespiraFlow system architecture',['React + TS','3D viewer','Research data','Python phases','OpenFOAM','Saved fields','Offline UI'],'Vite website loads checked-in derivatives; Python pipeline produces and audits numerical evidence.')
diagram('cfd-workflow','CFD workflow',['Surface','Boundary cuts','Tetra mesh','BC + fluid','Steady solve','Checks','Fields'],'Mesh quality, residual convergence and mass conservation are assessed before reporting.')
diagram('verification-framework','Evidence categories',['Analytical\nbenchmark','Numerical\nverification','Mesh\nsensitivity','External CFD\nbenchmark','Experiment','Clinical\nvalidation'],'First four have project evidence (mesh sensitivity remains unresolved); physical and clinical validation are not established.')
plt.rcParams.update({'figure.facecolor':'#101a24','axes.facecolor':'#142330','text.color':'#edf2f4','axes.labelcolor':'#d6e0e4','xtick.color':'#d6e0e4','ytick.color':'#d6e0e4','axes.edgecolor':'#607581','font.size':10})
def save(n,title,x,y1,label1,ylabel,y2=None,label2=None,xlabel=''):
    fig,ax=plt.subplots(figsize=(8,4.5),layout='constrained'); ax.plot(x,y1,'o-',lw=2,label=label1,color='#71d7c9')
    if y2 is not None: ax.plot(x,y2,'s--',lw=2,label=label2,color='#efbd7c')
    ax.set(title=title,xlabel=xlabel,ylabel=ylabel);ax.grid(alpha=.2);ax.legend();fig.savefig(ROOT/'results'/f'{n}.png',dpi=180);fig.savefig(ROOT/'results'/f'{n}.svg');plt.close(fig)
save('analytical-benchmark','Phase 1 · Hagen–Poiseuille comparison',['Coarse','Medium','Fine'],[.221525,.219277,.218351],'CFD pressure drop','Pressure drop (Pa)',[.2172]*3,'Analytical reference')
save('mesh-sensitivity','Case 03 · 6 L/min mesh sensitivity',['Coarse','Fine','Refined'],[.222309,.239642,.243842],'Static pressure drop','Pressure (Pa)',[.120206,.126556,.125312],'Total-pressure loss')
save('flow-sweep','Case 03 baseline · flow sweep',['3','6','9'],[.0855735,.243842,.459589],'Static pressure drop','Pressure (Pa)',[.0500072,.125312,.22004],'Total-pressure loss','Inlet flow (L/min)')
save('stenosis-severity','Case 03 · 6 L/min controlled narrowing',['Baseline','25%','50%','65%'],[.243842,.308792,.712827,1.55728],'Static pressure drop','Pressure drop (Pa)',[.125312,.162322,.36463,.828681],'Total-pressure loss')
save('shape-comparison','Matched area · 50% narrowing · 6 L/min',['Concentric','Eccentric'],[.712827,.916079],'Static pressure drop','Pressure drop (Pa)',[.36463,.484518],'Total-pressure loss')
save('multicase','AeroPath proximal domains · 6 L/min',['Case 02','Case 03'],[.061512,.243842],'Static pressure drop','Pressure drop (Pa)',[.050402,.125312],'Total-pressure loss')
