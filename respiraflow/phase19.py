"""Controlled narrowing on the accepted Case 03 surface and native OpenFOAM cases."""
import argparse
import csv
import re
from pathlib import Path
import shutil

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import brentq
from scipy.spatial import cKDTree
from shapely import Polygon
import trimesh

from . import phase6, phase8, phase12, phase13
from .foam import run_tool
from .phase6_geometry import write_surface
from .phase6_proximal_geometry import write_off
from .phase8_geometry import validate_domain

OUT = phase6.ROOT / 'results/research-cycle/stage1'
REPORT = phase6.ROOT / 'reports/phase19_stenosis_experiments.md'
SOURCE = phase12.SOURCE
VARIANTS = {'area25': (.25, 0.), 'area50': (.50, 0.), 'area65': (.65, 0.), 'eccentric50': (.50, .70)}
LENGTH = 7.
START = .75
CENTER = START + LENGTH/2
EDGES = np.array([[0,1],[0,2],[0,3],[1,2],[1,3],[2,3]])


def basis(normal):
    normal = np.asarray(normal)
    x = np.array([1., 0., 0.]) - normal[0]*normal
    x /= np.linalg.norm(x)
    return np.column_stack((x, np.cross(normal, x)))


def contours(mesh, origin, direction):
    section = mesh.section(plane_origin=origin, plane_normal=direction)
    if section is None:
        return []
    projected = basis(direction)
    return [Polygon((loop-origin) @ projected) for loop in section.discrete if len(loop) >= 4]


def section_profile(mesh, origin, normal, distances):
    areas = []
    for distance in distances:
        loops = contours(mesh, origin + distance*normal, normal)
        if not loops or any(not poly.is_valid or poly.area <= 0 for poly in loops):
            raise ValueError(f'Degenerate section at {distance:.3f} mm')
        areas.append(sum(poly.area for poly in loops))
    return np.asarray(areas)


def deform(vertices, origin, normal, location, strength, eccentricity, radius, length):
    axial = (vertices-origin) @ normal
    t = (axial-location)*2/length
    compact = np.maximum(0, 1-t**2)**3
    scale = 1-strength*compact
    flat = (vertices-origin)-axial[:,None]*normal
    shift = (1-scale)*eccentricity*radius
    moved = vertices + (scale-1)[:,None]*flat + shift[:,None]*basis(normal)[:,0]
    return moved


def baseline_geometry():
    geometry = phase12.read_json(SOURCE/'prepared/fine/surface-audit.json')
    source = phase12.read_json(SOURCE/'prepared/geometry-metadata.json')
    surface = trimesh.load_mesh(SOURCE/'prepared/fine/domain-ras-mm.off',process=False)
    plane = geometry['boundaries']['inlet']
    normal = -np.array(plane['outward_normal'])
    inlet = np.array(plane['centroid_ras_mm'])
    middle, = contours(surface, inlet + CENTER*normal, normal)
    origin = inlet + basis(normal) @ np.array(middle.centroid.coords[0])
    names = ('wall', *phase8.PORTS)
    counts = [geometry['wall_faces'], *(geometry['boundaries'][n]['cap_faces'] for n in phase8.PORTS)]
    faces = dict(zip(names, np.split(surface.faces,np.cumsum(counts)[:-1]), strict=True))
    edge = min(float(((surface.vertices[faces[port]]-origin)@normal).min()) for port in phase6.OUTLETS)
    if edge <= START+LENGTH:
        raise ValueError('The lesion support intersects an existing outlet cap')
    return surface, geometry, source, origin, normal, faces, edge


def length_survey(surface, source, inlet_edge):
    """Screen an optimistic junction-to-cap span using the actual lumen-section centroids."""
    ridge=np.asarray(source['centreline']['carina_ras_mm'])
    spans={'trachea': {'projected_span_mm': inlet_edge}}
    for name in phase6.OUTLETS:
        plane=source['planes'][name]
        cap=np.asarray(plane['point_ras_mm'])
        normal=np.asarray(plane['outward_normal'])
        start=float((ridge-cap)@normal)
        stations=np.linspace(start+.03,-.03,61)
        centres=[]
        areas=[]
        circularity=[]
        for distance in stations:
            here=cap+distance*normal
            loops=contours(surface,here,normal)
            if len(loops)!=1 or not loops[0].is_valid:
                raise ValueError(f'{name} has an invalid branching-zone section')
            polygon,=loops
            centres.append(here+basis(normal)@np.asarray(polygon.centroid.coords[0]))
            areas.append(polygon.area)
            circularity.append(4*np.pi*polygon.area/polygon.length**2)
        path=np.asarray(source['centreline']['paths'][name])
        cumulative=np.r_[0.,np.linalg.norm(np.diff(path,axis=0),axis=1).cumsum()]
        def cut(values):
            index=np.flatnonzero((values[:-1]<=0)&(values[1:]>0))[0]
            fraction=-values[index]/(values[index+1]-values[index])
            return cumulative[index]+fraction*(cumulative[index+1]-cumulative[index])
        spans[name]={'projected_span_mm':-start,
                     'single_loop_section_centroid_path_mm':float(np.linalg.norm(np.diff(centres,axis=0),axis=1).sum()),
                     'section_end_offsets_mm':[.03,.03],
                     'voxel_path_ridge_parallel_to_cap_mm':float(cut((path-cap)@normal)-cut((path-ridge)@normal)),
                     'voxel_path_axial_ridge_to_cap_mm':float(cut((path-cap)@normal)-cut(ridge[2]-path[:,2])),
                     'section_area_range_mm2':[min(areas),max(areas)],
                     'section_circularity_range':[min(circularity),max(circularity)]}
    return spans


def lesion_measurement(info,original,modified):
    stations=np.asarray(info['sample_s_mm'])
    deficit=1-np.asarray(info['sample_area_mm2'])/np.asarray(info['baseline_sample_area_mm2'])
    threshold=deficit.max()/2
    above=np.flatnonzero(deficit>=threshold)
    lo,hi=int(above[0]),int(above[-1])
    bounds=[]
    for index,neighbor in ((lo,lo-1),(hi,hi+1)):
        fraction=(threshold-deficit[neighbor])/(deficit[index]-deficit[neighbor])
        bounds.append(stations[neighbor]+fraction*(stations[index]-stations[neighbor]))
    mapped=float(np.linalg.norm(modified.vertices-original.vertices,axis=1).max())
    return {'paired_area_deficit_fwhm_mm':float(bounds[1]-bounds[0]),
            'fwhm_stations_mm':bounds, 'max_prescribed_vertex_displacement_mm':mapped}


def throat(data, point_mm, normal):
    """Intersect native tetrahedra with the throat plane and integrate cell-centred speed."""
    point_m = np.asarray(point_mm)*.001
    point_axial = (data['points']-point_m) @ normal
    height = point_axial[data['tetrahedra']]
    selected = (height.min(1)<0)&(height.max(1)>0)
    xyz = data['points'][data['tetrahedra'][selected]]
    h = height[selected]
    a,b = EDGES.T
    crossed = (h[:,a]<0) != (h[:,b]<0)
    denom = h[:,a]-h[:,b]
    fraction = np.divide(h[:,a],denom,out=np.zeros_like(denom),where=denom!=0)
    coordinates = xyz[:,a]+fraction[:,:,None]*(xyz[:,b]-xyz[:,a])
    projected = (coordinates-point_m) @ basis(normal)
    areas=np.zeros(len(projected))
    for count in (3,4):
        rows=crossed.sum(1)==count
        xy=projected[rows][crossed[rows]].reshape(-1,count,2)
        offset=xy-xy.mean(1)[:,None,:]
        order=np.argsort(np.arctan2(offset[:,:,1],offset[:,:,0]),axis=1)
        ordered=np.take_along_axis(xy,order[:,:,None],axis=1)
        nxt=np.roll(ordered,-1,axis=1)
        areas[rows]=abs((ordered[:,:,0]*nxt[:,:,1]-ordered[:,:,1]*nxt[:,:,0]).sum(1))*.5
    u=data['velocity'][selected]
    if not len(u) or areas.sum()<=0:
        raise ValueError('No nonzero tetrahedron section area at the throat')
    speed=np.linalg.norm(u,axis=1)
    return {'area_mm2':float(areas.sum()*1e6), 'mean_speed_m_s':float(np.average(speed,weights=areas)),
            'peak_cut_cell_speed_m_s':float(speed[areas>0].max()),
            'reversed_area_pct':float(100*areas[u@normal < -.02].sum()/areas.sum())}


def assess(case, geometry, source, verification, point, normal):
    result,data=phase13.measure(case,geometry,source,verification)
    result['throat']=throat(data,point,normal)
    result['throat']['point_ras_mm']=np.asarray(point).tolist()
    result['throat']['normal_downstream_ras']=normal.tolist()
    result['throat']['bulk_speed_m_s']=result['inlet_flow_l_min']/60000/(result['throat']['area_mm2']*1e-6)
    return result


def variant(name, out, flow_plan='all'):
    target,eccentricity=VARIANTS[name]
    surface,geometry,source,origin,normal,faces,edge=baseline_geometry()
    target_folder=out/name
    target_folder.mkdir(parents=True)
    distances=np.linspace(.125,8.25,66)
    original_areas=section_profile(surface,origin,normal,distances)
    at_center=section_profile(surface,origin,normal,[CENTER])[0]
    radius=np.sqrt(at_center/np.pi)
    def modify(strength):
        return trimesh.Trimesh(deform(surface.vertices,origin,normal,CENTER,strength,eccentricity,radius,LENGTH),
                               surface.faces,process=False)
    strength=brentq(lambda strength: section_profile(modify(strength),origin,normal,[CENTER])[0]/at_center
                    -(1-target),0.,.62,xtol=1e-8)
    model=modify(strength)
    areas=section_profile(model,origin,normal,distances)
    reduction=1-areas/original_areas
    throat_index=int(areas.argmin())
    if abs(reduction.max()-target)>.005:
        raise ValueError('Sampled maximum area reduction differs from design by >0.5 percentage points')
    for port in phase8.PORTS:
        ids=np.unique(faces[port])
        if not np.array_equal(model.vertices[ids],surface.vertices[ids]):
            raise ValueError(f'{port} cap geometry was moved')
    surface_audit=validate_domain(model,target_folder/'domain-ras-mm.off')
    write_surface(target_folder/'proximal-ras-mm.stl',model.vertices,faces)
    write_surface(target_folder/'proximal-ras-m.stl',model.vertices*.001,faces)
    log,_=run_tool(target_folder,'surfaceCheck','-checkSelfIntersection','proximal-ras-m.stl')
    if 'Surface is closed.' not in log or 'Surface is not self-intersecting' not in log:
        raise ValueError('OpenFOAM rejected the prepared surface')
    template=target_folder/'template'
    for key in phase12.INPUTS:
        dest=template/key
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(phase12.DEFAULT/'refined'/key,dest)
    write_off(template/'domain.off',trimesh.Trimesh(model.vertices*.001,model.faces,process=False))
    point=origin+distances[throat_index]*normal
    info={'name':name,'nominal_area_reduction_pct':100*target,
          'matched_station_max_reduction_pct':float(100*reduction.max()),
          'minimum_area_mm2':float(areas[throat_index]), 'baseline_area_at_throat_mm2':float(original_areas[throat_index]),
          'support_mm':[START,START+LENGTH],'nominal_length_mm':LENGTH,'centre_mm':CENTER,
          'centre_ras_mm':(origin+CENTER*normal).tolist(),'throat_ras_mm':point.tolist(),
          'axial_downstream_ras':normal.tolist(), 'maximum_lateral_offset_mm':float(strength*eccentricity*radius),
          'first_outlet_cap_mm':edge,'sample_s_mm':distances.tolist(),'sample_area_mm2':areas.tolist(),
          'baseline_sample_area_mm2':original_areas.tolist(),'surface_audit':surface_audit,
          'baseline_surface_sha256':phase12.digest(SOURCE/'prepared/fine/domain-ras-mm.off')}
    phase6.save_json(target_folder/'geometry.json',info)
    simulate(name,target_folder,template,geometry,source,point,normal,flow_plan=flow_plan)


def simulate(name,target_folder,template,geometry,source,point,normal, *, retry_near_mm=None,flow_plan='all'):
    primary=target_folder/'flow-6'
    if retry_near_mm is not None:
        primary.mkdir(parents=True)
        for key in (*phase12.INPUTS,'domain.off'):
            dest=primary/key
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(template/key,dest)
        phase6.tetrahedral_mesh(primary,geometry,phase6.GMSH,min_size_m=retry_near_mm*.001,max_size_m=.00065,
                                size_field='Mesh.MeshSizeExtendFromBoundary = 1;')
        mesh,quality=phase8.inspect_mesh(primary,geometry)
        phase6.save_json(primary/'mesh-quality-initial.json',quality)
        if not quality['accepted'] and quality['patches_passed'] and quality['regions']==1:
            from .phase6_conditioning import condition_case
            shutil.copyfile(primary/'checkMesh.log',primary/'checkMesh-initial.log')
            correction=condition_case(primary/'airway.msh',primary/'conditioning',case01=False)
            phase6.save_json(primary/'mesh-conditioning.json',correction)
            native,archived,replacement=[(primary/path).resolve() for path in
                                         ('constant/polyMesh','initial-polyMesh','conditioning/constant/polyMesh')]
            if not all(path.is_relative_to(primary.resolve()) for path in (native,archived,replacement)):
                raise ValueError('Mesh replacement must stay within its simulation case')
            native.rename(archived)
            replacement.rename(native)
            mesh,quality=phase8.inspect_mesh(primary,geometry)
    else:
        mesh,quality=phase12.prepare_third(primary,template,geometry,source['centreline']['carina_ras_mm'])
    phase6.save_json(primary/'mesh-quality.json',quality)
    if not quality['accepted']:
        raise ValueError(f'{name} volume mesh failed')
    if flow_plan=='mesh':
        return
    for rate in ((6,3,9) if flow_plan=='all' and VARIANTS[name][0]==.5 else (6,)):
        case=target_folder/f'flow-{rate}'
        if rate!=6:
            try:
                case.mkdir()
            except FileExistsError:
                # The same accepted mesh can also be scheduled one flow at a time.
                continue
            for folder in ('0','constant','system'):
                shutil.copytree(primary/folder,case/folder)
            phase6.write_fields(case,flow=phase6.FLOW*rate/6)
        verified=phase12.solve_case(case,mesh,phase6.FLOW*rate/6)
        if verified['accepted']:
            phase6.save_json(case/'metrics.json',assess(case,geometry,source,verified,point,normal))


def run_flow(name,out,rate,trial):
    geometry_dir=out/name
    parent=geometry_dir/trial if trial else geometry_dir
    primary=parent/'flow-6'
    quality=phase12.read_json(primary/'mesh-quality.json')
    if not quality['accepted']:
        raise ValueError('An independent flow requires an accepted native mesh')
    variant=phase12.read_json(geometry_dir/'geometry.json')
    _,geometry,source,_,normal,_,_=baseline_geometry()
    case=parent/f'flow-{rate}'
    case.mkdir()
    for folder in ('0','constant','system'):
        shutil.copytree(primary/folder,case/folder)
    phase6.write_fields(case,flow=phase6.FLOW*rate/6)
    mesh,_=phase6.mesh_boundaries(case,geometry,frame='ras')
    mesh['frame']='ras'
    result=phase12.solve_case(case,mesh,phase6.FLOW*rate/6)
    if result['accepted']:
        phase6.save_json(case/'metrics.json',assess(case,geometry,source,result,variant['throat_ras_mm'],normal))


def resume_flow(name,out,rate,trial,initial_from,iteration_limit=None):
    """Use the archived domains and preserve every interrupted attempt as a separate case."""
    geometry_dir=out/name
    parent=geometry_dir/trial if trial else geometry_dir
    existing=parent/f'flow-{rate}'
    alternatives=sorted(parent.glob(f'resumed-*/flow-{rate}'))
    if any((path/'metrics.json').is_file() for path in [existing,*alternatives]):
        return
    primary=parent/'flow-6'
    if not phase12.read_json(primary/'mesh-quality.json')['accepted']:
        raise ValueError('Resumption needs the existing accepted native mesh')
    variant_file=parent/'geometry.json' if (parent/'geometry.json').is_file() else geometry_dir/'geometry.json'
    info=phase12.read_json(variant_file)
    _,geometry,source,_,normal,_,_=baseline_geometry()
    for completed in reversed([existing,*alternatives]):
        saved=completed/'verification.json'
        if saved.is_file():
            result=phase12.read_json(saved)
            if result['accepted'] and all(result['checks'].values()):
                phase6.save_json(completed/'metrics.json',assess(
                    completed,geometry,source,result,info['throat_ras_mm'],normal))
                return
    checkpoints=sorted((field for candidate in [existing,*alternatives] if candidate.exists()
                        for field in candidate.iterdir() if field.is_dir() and field.name!='0' and
                        re.fullmatch(r'\d+(?:\.\d+)?',field.name) and
                        all((field/key).is_file() for key in ('phi','U','p'))),
                       key=lambda field:(field.parent.parent.name,float(field.name)))
    checkpoint=checkpoints[-1] if checkpoints else None
    default=out/'area50/boundary-driven-mesh/flow-6'
    donor=checkpoint.parent if checkpoint else initial_from or default
    next_id=max([0,*(int(case.parent.name.split('-')[-1]) for case in alternatives)])+1
    case=parent/f'resumed-{next_id:02d}'/f'flow-{rate}'
    case.mkdir(parents=True)
    for folder in ('0','constant','system'):
        shutil.copytree(primary/folder,case/folder)
    flow=phase6.FLOW*rate/6
    phase6.write_fields(case,flow=flow)
    control=case/'system/controlDict'
    text=control.read_text(encoding='ascii')
    text=re.sub(r'writeInterval\s+\d+;', 'writeInterval 50;',text)
    if iteration_limit is not None:
        text=re.sub(r'endTime\s+\d+;', f'endTime {iteration_limit};',text)
    control.write_text(text,encoding='ascii')
    donor_data=phase13.read_case(donor,geometry,field_time=checkpoint.name if checkpoint else None)
    native_points,_,_,_,tetrahedra=phase13.native_grid(case)
    if np.array_equal(native_points,donor_data['points']) and np.array_equal(tetrahedra,donor_data['tetrahedra']):
        ids=np.arange(len(tetrahedra))
        method='same mesh cell order'
    else:
        ids=cKDTree(donor_data['centres']).query(native_points[tetrahedra].mean(1))[1]
        method='nearest native donor cell centre'
    donor_q=-float(donor_data['flux'][donor_data['patches']['inlet']['slice']].sum())
    factor=flow/donor_q
    initials={'U':donor_data['velocity'][ids]*factor,
              'p':donor_data['pressure'][ids]*factor**2/phase6.CONFIG.density_kg_m3}
    for field,array in initials.items():
        file=case/'0'/field
        if field=='U':
            values='\n'.join('(%.15g %.15g %.15g)' % tuple(row) for row in array)
            kind='vector'
        else:
            values='\n'.join(f'{value:.15g}' for value in array)
            kind='scalar'
        text=file.read_text(encoding='ascii')
        prefix=f'internalField nonuniform List<{kind}> {len(array)}\n(\n{values}\n);'
        text,count=re.subn(r'internalField uniform [^;]+;',lambda _:prefix,text,count=1)
        if count!=1:
            raise ValueError(f'Cannot install the internal {field} initialization')
        file.write_text(text,encoding='ascii')
    phase6.save_json(case/'resume-initialization.json',{'donor':str(donor),'method':method,
                      'rate_scale':factor,'internal_pressure_scale':factor**2,'write_interval_iterations':50,
                      'diagnostic_iteration_limit':iteration_limit,
                      'donor_field_time':checkpoint.name if checkpoint else None,
                      'boundary_conditions': 'unchanged', 'archived_initial_attempt':str(existing)})
    del donor_data,native_points,tetrahedra,ids,initials,values,text,array
    mesh,_=phase6.mesh_boundaries(case,geometry,frame='ras')
    mesh['frame']='ras'
    result=phase12.solve_case(case,mesh,flow)
    if result['accepted']:
        phase6.save_json(case/'metrics.json',assess(case,geometry,source,result,info['throat_ras_mm'],normal))


def retry_mesh(name,out,near_mm,flow_plan='all'):
    folder=out/name
    info=phase12.read_json(folder/'geometry.json')
    _,geometry,source,_,normal,_,_=baseline_geometry()
    trial='boundary-driven-mesh' if near_mm==.36 else f'surface-mesh-{near_mm:g}'
    simulate(name,folder/trial,folder/'template',geometry,source,info['throat_ras_mm'],normal,
             retry_near_mm=near_mm,flow_plan=flow_plan)


def retry_local_wall(name,out,flow_plan='all'):
    from CGAL.CGAL_Polygon_mesh_processing import isotropic_remeshing
    from .phase6_proximal_geometry import samples, surface_distance

    folder=out/name
    trial=folder/'local-wall-mesh'
    trial.mkdir()
    info=phase12.read_json(folder/'geometry.json')
    _,geometry,source,origin,normal,_,_=baseline_geometry()
    original=trimesh.load_mesh(folder/'domain-ras-mm.off',process=False)
    poly=write_off(trial/'mapped-before-remesh.off',original)
    reference=write_off(trial/'local-remesh.off',original)
    selected=[]
    for face in poly.facets():
        edge=face.halfedge()
        positions=[]
        for _ in range(3):
            p=edge.vertex().point()
            positions.append([p.x(),p.y(),p.z()])
            edge=edge.next()
        stations=(positions-origin)@normal
        if stations.min()>.2 and stations.max()<8.2:
            selected.append(face)
    isotropic_remeshing(selected,.36,poly,3)
    poly.write_to_file(str(trial/'local-remesh.off'),17)
    new=trimesh.load_mesh(trial/'local-remesh.off',process=False)
    distance={'mapped_to_resampled':surface_distance(samples(original),poly),
              'resampled_to_mapped':surface_distance(samples(new),reference)}
    if max(r['max_mm'] for r in distance.values())>.25:
        raise ValueError('The local remesh exceeded the 0.25 mm sampling screen')
    groups={}
    remaining=np.ones(len(new.faces),dtype=bool)
    original_groups=dict(zip(('wall',*phase8.PORTS),np.split(original.faces,np.cumsum(
        [geometry['wall_faces'],*(geometry['boundaries'][p]['cap_faces'] for p in phase8.PORTS)])[:-1]),strict=True))
    for port in phase8.PORTS:
        source_faces=original.vertices[original_groups[port]]
        vertex_ids={tuple(np.round(p,10)) for p in source_faces.reshape(-1,3)}
        on_port=np.asarray([tuple(np.round(p,10)) in vertex_ids for p in new.vertices])
        groups[port]=new.faces[on_port[new.faces].all(1)&remaining]
        remaining &= ~on_port[new.faces].all(1)
        old={tuple(sorted(map(tuple,row))) for row in np.round(source_faces,10)}
        now={tuple(sorted(map(tuple,row))) for row in np.round(new.vertices[groups[port]],10)}
        if now!=old:
            raise ValueError(f'Local remeshing changed {port} cap triangles')
    groups={'wall':new.faces[remaining],**groups}
    domain=trimesh.Trimesh(new.vertices,np.vstack(list(groups.values())),process=False)
    areas=section_profile(domain,origin,normal,info['sample_s_mm'])
    reduction=100*(1-areas/np.asarray(info['baseline_sample_area_mm2']))
    if abs(reduction.max()-info['nominal_area_reduction_pct'])>.5:
        raise ValueError('Local remeshing missed the 0.5 percentage-point lesion tolerance')
    index=int(areas.argmin())
    point=origin+info['sample_s_mm'][index]*normal
    weight={'remesh_distance_mm':distance,'remesh_target_mm':.36,'remesh_iterations':3,
            'surface_audit':validate_domain(domain,trial/'domain-ras-mm.off'),
            'sample_area_mm2':areas.tolist(),'minimum_area_mm2':float(areas[index]),
            'matched_station_max_reduction_pct':float(reduction.max()),'throat_ras_mm':point.tolist()}
    phase6.save_json(trial/'geometry.json',{**info,**weight})
    write_surface(trial/'proximal-ras-mm.stl',domain.vertices,groups)
    write_surface(trial/'proximal-ras-m.stl',domain.vertices*.001,groups)
    log,_=run_tool(trial,'surfaceCheck','-checkSelfIntersection','proximal-ras-m.stl')
    if 'Surface is closed.' not in log or 'Surface is not self-intersecting' not in log:
        raise ValueError('Local remeshing failed native surface validation')
    template=trial/'template'
    shutil.copytree(folder/'template',template)
    write_off(template/'domain.off',trimesh.Trimesh(domain.vertices*.001,domain.faces,process=False))
    geometry={**geometry,'wall_faces':len(groups['wall'])}
    simulate(name,trial,template,geometry,source,point,normal,retry_near_mm=.36,flow_plan=flow_plan)


def render_fields(out,cases,geometry,source):
    fig,axes=plt.subplots(2,len(cases),figsize=(3*len(cases),6.4),squeeze=False,layout='constrained')
    if not cases:
        plt.close(fig)
        return
    vmax=max(phase12.read_json(case/'verification.json')['outputs']['peak_speed_m_s'] for _,case in cases)
    for col,(name,case) in enumerate(cases):
        data=phase13.read_case(case,geometry)
        xyz=data['centres']*1000
        speed=np.linalg.norm(data['velocity'],axis=1)
        ridge=np.asarray(source['centreline']['carina_ras_mm'])
        slope=-.35
        keep=np.abs(xyz[:,1]-ridge[1]+slope*(xyz[:,2]-ridge[2]))<1.3
        image=axes[0,col].scatter(xyz[keep,0],xyz[keep,2],c=speed[keep],
                                  s=2,cmap='magma',vmin=0,vmax=vmax,linewidths=0)
        _,axial=phase13.axial_reversal(data,geometry,source)
        flagged=axial < -.02
        axes[1,col].scatter(xyz[::18,0],xyz[::18,2],s=1,c='#c8d6dd',linewidths=0)
        if flagged.any():
            axes[1,col].scatter(xyz[flagged,0],xyz[flagged,2],s=2,c='#aa402f',linewidths=0)
        else:
            axes[1,col].text(.5,.04,'No cells below threshold',transform=axes[1,col].transAxes,
                             ha='center',fontsize=8)
        for ax in axes[:,col]:
            ax.set(xlabel='RAS X (mm)',aspect='equal')
        axes[0,col].set_title(name)
        axes[1,col].set_title('Axial reversal screen')
    axes[0,0].set_ylabel('RAS Z (mm)')
    axes[1,0].set_ylabel('RAS Z (mm)')
    fig.colorbar(image,ax=axes[0],label='Native cell speed (m/s)',shrink=.72)
    fig.suptitle('6 L/min · velocity in a 2.6 mm oblique band and projected reversal candidates (< −0.02 m/s)')
    fig.savefig(out/'velocity-and-reversal.png',dpi=175)
    plt.close(fig)


def summarize(out, report):
    surface,geometry,source,origin,normal,_,edge=baseline_geometry()
    out.mkdir(parents=True,exist_ok=True)
    survey=length_survey(surface,source,edge)
    phase6.save_json(out/'lesion-length-survey.json',survey)
    area=out/'baseline'
    area.mkdir(exist_ok=True)
    previous=phase12.DEFAULT
    result_rows=[]
    for rate in (3,6,9):
        case=previous/('refined' if rate==6 else f'flow-{rate}')
        verify=phase12.read_json(case/'verification.json')
        path=area/f'flow-{rate}-metrics.json'
        if not path.exists():
            phase6.save_json(path,assess(case,geometry,source,verify,origin+CENTER*normal,normal))
        result_rows.append(('baseline',rate,phase12.read_json(path),case))
    attempts=[]
    open_cases=[]
    for name,target in VARIANTS.items():
        variant_path=out/name
        for rate in ((6,3,9) if target[0]==.5 else (6,)):
            path=variant_path/f'flow-{rate}'
            backup=variant_path/'boundary-driven-mesh'/f'flow-{rate}'
            if (backup/'verification.json').exists() or backup.is_dir():
                path=backup
            for extra in sorted(variant_path.glob(f'surface-mesh-*/flow-{rate}')):
                if (extra/'metrics.json').is_file() or not (path/'metrics.json').is_file():
                    path=extra
            local=variant_path/'local-wall-mesh'/f'flow-{rate}'
            if (local/'metrics.json').exists() or (local.is_dir() and not (path/'metrics.json').exists()):
                path=local
            resumed=sorted(path.parent.glob(f'resumed-*/flow-{rate}'))
            if resumed:
                path=next((p for p in reversed(resumed) if (p/'metrics.json').is_file()),resumed[-1])
            file=path/'metrics.json'
            if file.exists():
                verification=phase12.read_json(path/'verification.json')
                if not verification['accepted'] or not all(verification['checks'].values()):
                    raise ValueError(f'Inconsistent terminal evidence for {path}')
                result_rows.append((name,rate,phase12.read_json(file),path))
            else:
                verification=path/'verification.json'
                terminal=phase12.read_json(verification) if verification.exists() else None
                attempts.append(f'{name} {rate} L/min: '+(str(terminal['checks'])
                                if terminal else 'no accepted field; see case logs'))
                decision=path/'diagnostic-stop.json'
                if decision.is_file():
                    notes=phase12.read_json(decision)
                    attempts.append(notes['decision']+f' Ux initial residual reached '
                                    f'{notes["ux_initial_residual_at_iteration_266"]:.4g}; '
                                    f'the native local continuity error was '
                                    f'{notes["native_sum_local_continuity_at_iteration_266"]:.4g}. '
                                    'The last periodic iterate is retained as failed-solver evidence.')
                quality=path/'mesh-quality.json'
                if (terminal and terminal['accepted']) or (not terminal and not (
                        quality.exists() and not phase12.read_json(quality)['accepted'])):
                    open_cases.append(f'{name} {rate} L/min')
    fields=('static','total','peak','mean','throat_bulk','throat_cut_mean','throat_re','right','imbalance',
            'axial_reverse','wall_proxy')
    rows=[]
    for name,rate,m,case in result_rows:
        diameter=np.sqrt(4*m['throat']['area_mm2']/np.pi)*.001
        reynolds=phase6.CONFIG.density_kg_m3*m['throat']['bulk_speed_m_s']*diameter/phase6.CONFIG.dynamic_viscosity_pa_s
        values=(m['flow_weighted_static_drop_pa'],m['combined_total_pressure_loss_pa'],m['peak_speed_m_s'],
                m['volume_mean_speed_m_s'],m['throat']['bulk_speed_m_s'],m['throat']['mean_speed_m_s'],
                reynolds,m['flow_split_pct']['outlet_right'],m['global_imbalance_pct'],
                m['axial_reversal']['reverse_volume_pct_by_threshold']['0.02'],m['near_wall_gradient_proxy']['area_mean_pa'])
        rows.append({'geometry':name,'flow_l_min':rate,**dict(zip(fields,values,strict=True)),
                     'outlet_right_reverse_l_min':m['patches']['outlet_right']['reverse_flow_l_min'],
                     'outlet_left_reverse_l_min':m['patches']['outlet_left']['reverse_flow_l_min'],
                     'iterations':m['verification']['iteration'],
                     'case_path':str(case)})
    with (out/'comparison.csv').open('w',encoding='utf-8',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=tuple(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    phase6.save_json(out/'summary.json',{'results':rows,'unaccepted_runs':attempts,'unfinished_runs':open_cases,
                      'stage1_closed': not open_cases,
                      'length_gate':{str(length): f'No {length} mm support fits the screened trachea or either main bronchus'
                                     for length in (10,20,30)}})
    retiled_variants={name for name,rate,_,case in result_rows
                      if rate==6 and (out/name/'local-wall-mesh').resolve() in case.resolve().parents}
    fig,ax=plt.subplots(figsize=(7.5,4.4),layout='constrained')
    for name in VARIANTS:
        folder=out/name/'local-wall-mesh' if name in retiled_variants else out/name
        loc=folder/'geometry.json'
        if not loc.exists():
            continue
        g=phase12.read_json(loc)
        if not ax.lines:
            ax.plot(g['sample_s_mm'],g['baseline_sample_area_mm2'],label='baseline')
        ax.plot(g['sample_s_mm'],g['sample_area_mm2'],label=name)
    ax.set(xlabel='Station from inlet along tracheal axis (mm)',ylabel='Section area (mm²)',
           title='AeroPath Case 03 · controlled narrowing')
    ax.legend()
    fig.savefig(out/'area-profiles.png',dpi=170)
    plt.close(fig)
    fig,axes=plt.subplots(1,4,figsize=(11,3.2),layout='constrained')
    centre=origin+CENTER*normal
    for ax,name in zip(axes,VARIANTS,strict=True):
        folder=out/name/'local-wall-mesh' if name in retiled_variants else out/name
        surface_file=folder/'domain-ras-mm.off'
        for item,color,label in ((surface,'#7898a5','baseline'),
                                 (trimesh.load_mesh(surface_file,process=False) if surface_file.is_file() else None,
                                  '#9b422e','modified')):
            if item is not None:
                for polygon in contours(item,centre,normal):
                    ax.plot(*polygon.exterior.xy,color=color,label=label)
        ax.set(title=name,xlabel='Transverse mm',aspect='equal',xlim=(-11,11),ylim=(-10,10))
    axes[0].set_ylabel('Transverse mm')
    axes[-1].legend(fontsize=8)
    fig.suptitle('Paired sections at the prescribed lesion centre')
    fig.savefig(out/'lesion-sections.png',dpi=170)
    plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(10,4.4),layout='constrained')
    for ax,key,title in zip(axes,('static','total'),('Static drop','Total-pressure loss'),strict=True):
        for name in ('baseline',*VARIANTS):
            data=sorted((row for row in rows if row['geometry']==name),key=lambda row:row['flow_l_min'])
            if data:
                ax.plot([x['flow_l_min'] for x in data],[x[key] for x in data],'o-',label=name)
        ax.set(title=title,xlabel='Prescribed inlet flow (L/min)',ylabel='Pa',xticks=[3,6,9])
    axes[-1].legend(fontsize=8)
    fig.savefig(out/'pressure-comparison.png',dpi=170)
    plt.close(fig)
    render_fields(out,[(name,case) for name,rate,_,case in result_rows if rate==6],geometry,source)
    lines=['# Phase 19 · Controlled narrowing in AeroPath Case 03','',
        'The accepted fine wall and refined-mesh benchmark are reused. The natural domain is an anatomical reference. '
        'Each variant tapers smoothly by homothetic scaling within transverse sections perpendicular to the inlet-normal '
        'tracheal direction, centered on the reference section centroid. A compact sixth-degree axial envelope joins the '
        'original wall with zero first and second derivatives. The eccentric variant adds a smooth +RAS X offset while '
        'retaining a matched area target. The prescribing map leaves vertices outside lesion support and all cap '
        'coordinates unchanged.','',
        f'The first bronchial cap reaches station {edge:.3f} mm. The severity and eccentricity variants use {LENGTH:g} mm support at '
        f'{START:.2f}–{START+LENGTH:.2f} mm from the inlet. The 10, 20 and 30 mm designs fail the unchanged-port '
        'geometry constraint. They have no simulation values. Extending the inlet would define another baseline.','',
        f'The right and left main bronchi were examined separately. Single-loop section-centroid paths over their '
        f'optimistic ridge-parallel-to-cap intervals were {survey["outlet_right"]["single_loop_section_centroid_path_mm"]:.2f} '
        f'and {survey["outlet_left"]["single_loop_section_centroid_path_mm"]:.2f} mm before cap and junction clearance. '
        'Sections were measured parallel to each branch cap, with 0.03 mm end offsets. The corresponding left '
        'voxel-grid path appears longer because it follows stair-step moves. The actual smooth lumen-centroid curves '
        'and proximity to the junction rule out even the 10 mm case. The 20 and 30 mm supports exceed all three surveyed segments.','',
        '| Geometry | Maximum paired reduction (%) | Min area (mm²) | Lateral offset (mm) | Area-deficit FWHM (mm) | Max mapped vertex displacement (mm) |',
        '| --- | ---: | ---: | ---: | ---: | ---: |']
    measured={}
    for name in VARIANTS:
        folder=out/name/'local-wall-mesh' if name in retiled_variants else out/name
        file=folder/'geometry.json'
        if file.exists():
            g=phase12.read_json(file)
            mapped=trimesh.load_mesh(out/name/'domain-ras-mm.off',process=False)
            values=lesion_measurement(g,surface,mapped)
            measured[name]=values
            lines.append(f'| {name} | {g["matched_station_max_reduction_pct"]:.3f} | {g["minimum_area_mm2"]:.3f} | '
                         f'{g["maximum_lateral_offset_mm"]:.3f} | {values["paired_area_deficit_fwhm_mm"]:.3f} | '
                         f'{values["max_prescribed_vertex_displacement_mm"]:.3f} |')
    phase6.save_json(out/'effective-lesion-measurements.json',measured)
    lines += ['', 'The effective length is the full width at half the maximum paired area deficit. It is measured '
              'from the 0.125 mm geometry grid. The maximum displacement refers to the prescribing map. The 65% '
              'triangulation correction and its independent deviation screen are recorded separately.']
    lines.extend(['','| Mesh | Cells | Regions | Max non-orthogonality (°) | Max skewness | Accepted |',
                  '| --- | ---: | ---: | ---: | ---: | --- |'])
    all_meshes=[('baseline refined',previous/'refined'/'mesh-quality.json')]
    for name in VARIANTS:
        trial=out/name
        all_meshes.extend(((name,trial/'flow-6/mesh-quality.json'),
                           (name+' boundary-driven',trial/'boundary-driven-mesh/flow-6/mesh-quality.json')))
    all_meshes.extend((str(file.relative_to(out).parent),file) for file in sorted(
        out.glob('*/surface-mesh-*/flow-6/mesh-quality.json')))
    all_meshes.extend((str(file.relative_to(out).parent),file) for file in sorted(
        out.glob('*/local-wall-mesh/flow-6/mesh-quality.json')))
    failures=[]
    for name,file in all_meshes:
        if file.is_file():
            quality=phase12.read_json(file)
            lines.append(f'| {name} | {quality["cells"]} | {quality["regions"]} | '
                         f'{quality["maximum_nonorthogonality_degrees"]:.3f} | {quality["maximum_skewness"]:.3f} | '
                         f'{quality["accepted"]} |')
            if not quality['accepted']:
                failures.append(f'- {name}: '+ '; '.join(quality['native_failure_lines']))
    lines.extend(['','| Geometry | Flow (L/min) | Static drop (Pa) | Total loss (Pa) | Peak (m/s) | Mean (m/s) | Throat bulk (m/s) | Throat cut mean (m/s) | Throat Re | Right (%) | Flux imbalance (%) | Reverse volume (%) | Wall proxy (Pa) |',
                      '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |'])
    for r in rows:
        lines.append(f'| {r["geometry"]} | {r["flow_l_min"]} | '+' | '.join(f'{r[k]:.6g}' for k in fields)+' |')
    by_name={r['geometry']:r for r in rows if r['flow_l_min']==6}
    if all(key in by_name for key in ('baseline','area25','area50','area65')):
        levels=[by_name[key] for key in ('baseline','area25','area50','area65')]
        lines+=['','At 6 L/min the baseline through 65% series gave static drops of '
                +', '.join(f'{r["static"]:.5f}' for r in levels)+' Pa and total-pressure losses of '
                +', '.join(f'{r["total"]:.5f}' for r in levels)+' Pa. The matched throat bulk speeds were '
                +', '.join(f'{r["throat_bulk"]:.4f}' for r in levels)+' m/s.']
    if all(key in by_name for key in ('area50','eccentric50')):
        a,b=by_name['area50'],by_name['eccentric50']
        lines+=['',f'At 6 L/min the eccentric minus concentric 50% changes were '
                f'{b["static"]-a["static"]:+.5f} Pa static drop, {b["total"]-a["total"]:+.5f} Pa total loss, '
                f'and {b["right"]-a["right"]:+.3f} percentage points of right outlet share. The absolute '
                'differences include remaining mesh and discretization effects.']
    lines += ['', '| Geometry | Flow (L/min) | Iterations | Left share (%) | Right / left reverse flow (L/min) |',
              '| --- | ---: | ---: | ---: | --- |']
    for r in rows:
        lines.append(f'| {r["geometry"]} | {r["flow_l_min"]} | {int(r["iterations"])} | {100-r["right"]:.4f} | '
                     f'{r["outlet_right_reverse_l_min"]:.4g} / {r["outlet_left_reverse_l_min"]:.4g} |')
    lines.extend(['','Throat bulk speed is the solved inlet flow divided by the tetrahedral section area. The cut mean '
        'weights the native cell-centred speed by the intersection area. Throat Re uses the area-equivalent diameter, '
        'bulk speed and fixed air properties. The control section uses the nominal lesion centre. '
        'Area reductions refer to the largest paired loss on a 0.125 mm transverse grid. Static and total pressure use the '
        'Phase 13 stations and weighting. The wall value is the first-cell wall-gradient proxy because no dedicated '
        'wall layers were resolved. Reverse volume counts native cell projections below −0.02 m/s against the local axes. '
        'It identifies reversal candidates and does not establish closed recirculation or separation.','',
        'All added cases used the prior solver dictionaries, air properties and flux verification. '
        'The original mesh recipe was attempted first. The boundary-driven retry preserved the exact same '
        'perturbed exterior triangles and changed only volume sizing. Mesh-dependent error remains possible '
        'and different accepted cell counts do not isolate it. Only verified solutions populate the table. '
        'These are engineered lesions, with no clinical diagnosis implied.','',*failures,
        *(f'- {item}' for item in attempts)])
    remeshed=out/'area65/local-wall-mesh/geometry.json'
    if remeshed.is_file():
        g=phase12.read_json(remeshed)
        deviation=max(row['max_mm'] for row in g['remesh_distance_mm'].values())
        lines += ['',f'The local 65% wall retessellation screened at {deviation:.3f} mm maximum sampled departure '
                 f'and {g["matched_station_max_reduction_pct"]:.3f}% measured reduction. Three iterations '
                 'retiled only the pre-outlet wall around the lesion, including a short region past the mathematical '
                 'shoulders. The original cap triangle coordinates passed the equivalence check.']
    report.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    files=sorted(path.relative_to(out).as_posix() for path in out.rglob('*')
                 if path.is_file() and path.name!='artifact-manifest.txt')
    (out/'artifact-manifest.txt').write_text('\n'.join(sorted([*files,'artifact-manifest.txt']))+'\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step',choices=(*VARIANTS,'summary'))
    parser.add_argument('--output',type=Path,default=OUT)
    parser.add_argument('--report',type=Path,default=REPORT)
    parser.add_argument('--retry-mesh',action='store_true')
    parser.add_argument('--retry-near-mm',type=float,default=.36)
    parser.add_argument('--remesh-local-wall',action='store_true')
    parser.add_argument('--flow',type=int,choices=(3,9),help='Schedule one additional flow on an accepted mesh')
    parser.add_argument('--resume-flow',type=int,choices=(3,6,9))
    parser.add_argument('--initial-from',type=Path)
    parser.add_argument('--mesh-trial',default='boundary-driven-mesh')
    parser.add_argument('--flow-plan',choices=('all','primary','mesh'),default='all',
                        help='Solve all scheduled rates, only 6 L/min, or prepare the mesh only')
    parser.add_argument('--diagnostic-iterations',type=int,help='Cap a resumed diagnostic run without relaxing acceptance')
    args=parser.parse_args()
    if args.diagnostic_iterations is not None and (not args.resume_flow or args.diagnostic_iterations<1):
        parser.error('--diagnostic-iterations requires --resume-flow and a positive limit')
    if args.step=='summary':
        summarize(args.output.resolve(),args.report)
    else:
        phase8.configure_foam()
        args.output.mkdir(parents=True,exist_ok=True)
        if args.resume_flow:
            resume_flow(args.step,args.output.resolve(),args.resume_flow,args.mesh_trial,args.initial_from,
                        args.diagnostic_iterations)
        elif args.flow:
            run_flow(args.step,args.output.resolve(),args.flow,args.mesh_trial)
        elif args.remesh_local_wall:
            retry_local_wall(args.step,args.output.resolve(),args.flow_plan)
        elif args.retry_mesh:
            retry_mesh(args.step,args.output.resolve(),args.retry_near_mm,args.flow_plan)
        else:
            variant(args.step,args.output.resolve(),args.flow_plan)


if __name__=='__main__':
    main()
