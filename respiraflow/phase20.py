"""Prepare and compare one additional AeroPath proximal airway on the same 6 L/min benchmark."""
import argparse
import csv
from functools import lru_cache
from pathlib import Path
import re
import shutil
import subprocess

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import nibabel as nib
import numpy as np
from scipy import ndimage
import trimesh

from . import phase6, phase8, phase12, phase13, phase14, phase19
from .phase6_geometry import intersections
from .phase8_geometry import (PORTS, cap_surface, clip_surface, marker_checks,
                              medial_paths, section_planes, section_rims, surface_audit, validate_domain)

SOURCE=phase6.ROOT/'local_data/phase8/case2'
OUT=phase6.ROOT/'results/research-cycle/stage2'
REPORT=phase6.ROOT/'reports/phase20_multicase_analysis.md'


def input_grid(source):
    paths=[source/name for name in ('2_CT_HR.nii.gz','2_CT_HR_label_airways.nii.gz')]
    ct,label=map(nib.load,paths)
    if ct.shape!=label.shape or not np.allclose(ct.affine,label.affine,rtol=0,atol=1e-5):
        raise ValueError('Case 02 CT and airway labels are misregistered')
    canonical=nib.as_closest_canonical(label)
    affine=canonical.affine
    spacing=affine[:3,:3].diagonal()
    if not np.allclose(affine[:3,:3],np.diag(spacing),rtol=0,atol=1e-5) or np.any(spacing<=0):
        raise ValueError('Expected an orthogonal positive RAS voxel grid')
    full=np.asanyarray(canonical.dataobj)
    nonzero=np.nonzero(full)
    low=np.array([axis.min() for axis in nonzero]); high=np.array([axis.max() for axis in nonzero])+1
    region=tuple(slice(max(0,a-1),min(size,b+1)) for a,b,size in zip(low,high,full.shape,strict=True))
    padding=tuple((int(a==0),int(b==size)) for a,b,size in zip(low,high,full.shape,strict=True))
    mask=full[region]!=0
    mask=np.pad(mask,padding)
    origin=affine[:3,3]+spacing*np.array([sl.start-pad[0] for sl,pad in zip(region,padding,strict=True)])
    numbered,n=ndimage.label(mask)
    counts=np.bincount(numbered[mask],minlength=n+1)
    largest=int(counts.argmax())
    kept=numbered==largest
    info={'inputs':{path.name:phase12.digest(path) for path in paths},'shape':list(ct.shape),
          'native_axis_codes':nib.aff2axcodes(ct.affine),'native_ijk_to_ras_mm':ct.affine.tolist(),
          'canonical_axis_codes':nib.aff2axcodes(affine),'voxel_spacing_mm':spacing.tolist(),
          'crop_origin_ras_mm':origin.tolist(),'foreground_voxels':int(mask.sum()),
          'label_components_6_connected':n,'dominant_voxels':int(kept.sum()),
          'background_padding_at_scan_edges':padding,
          'removed_fragment_voxels_descending':np.sort(np.delete(counts,[0,largest]))[::-1].tolist()}
    if kept.sum()/mask.sum()<.985:
        raise ValueError(f'Fragment removal would discard more than 1.5% of the annotation: {info}')
    fragments = mask & ~kept
    if fragments.any():
        where=np.argwhere(fragments)
        info['fragment_bounds_ras_mm']=np.array([origin+where.min(0)*spacing,origin+where.max(0)*spacing]).tolist()
        distances=ndimage.distance_transform_edt(~kept,sampling=spacing)
        info['fragment_distance_to_dominant_mm']=float(distances[fragments].min())
        inventory=[]
        for component,box in enumerate(ndimage.find_objects(numbered),1):
            if component==largest:
                continue
            local=numbered[box]==component
            points=np.argwhere(local)+np.asarray([sl.start for sl in box])
            xyz=origin+points*spacing
            inventory.append({'component_ijk_scan_order':component,'voxels':len(points),
                              'centroid_ras_mm':xyz.mean(0).tolist(),
                              'bounds_ras_mm':np.array([xyz.min(0),xyz.max(0)]).tolist(),
                              'distance_to_dominant_mm':float(distances[box][local].min())})
        info['excluded_component_inventory']=inventory
    return kept,origin,spacing,info,fragments


def identify_markers(mask,origin,spacing):
    """Find a persistent left/right split and track its common tracheal parent."""
    @lru_cache(maxsize=24)
    def axial(z):
        return ndimage.label(mask[:,:,z])[0]
    def evolve(regions,z):
        labeled=axial(z)
        chosen=[]
        for region in regions:
            matches=np.bincount(labeled[region])
            matches[0]=0
            if not matches.max():
                return None
            chosen.append(int(matches.argmax()))
        return [labeled==index for index in chosen],len(set(chosen))
    def medial(region,z):
        radius=ndimage.distance_transform_edt(region,sampling=spacing[:2])
        point=np.unravel_index(radius.argmax(),region.shape)
        return origin+spacing*[*point,z]
    dz=spacing[2]
    distal=max(2,round(4./dz))
    for z in range(mask.shape[2]-round(34/dz),distal,-1):
        labeled=axial(z)
        counts=np.bincount(labeled.ravel())
        if len(counts)<3:
            continue
        two=np.argsort(counts[1:])[-2:]+1
        if counts[two].min()*spacing[0]*spacing[1]<24:
            continue
        pair=[labeled==number for number in two]
        centres=[medial(region,z) for region in pair]
        if abs(centres[0][0]-centres[1][0])<9.:
            continue
        previous=pair
        for shift in range(1,max(3,round(6./dz))):
            advanced=evolve(previous,z+shift)
            if advanced is None:
                break
            previous,num=advanced
            if num==1:
                merge=z+shift
                break
        else:
            continue
        if advanced is None or num!=1 or (merge-z)*dz<1.25:
            continue
        distal_pair=pair
        for shift in range(1,distal+1):
            advanced=evolve(distal_pair,z-shift)
            if advanced is None or advanced[1]!=2:
                break
            distal_pair,_=advanced
        else:
            tag=previous[0]
            inlet_z=merge+round(14./dz)
            reference_z=inlet_z+round(16./dz)
            if reference_z>=mask.shape[2]-1:
                continue
            for level in range(merge+1,reference_z+1):
                advanced=evolve([tag],level)
                if advanced is None:
                    break
                tag=advanced[0][0]
                if level==inlet_z:
                    inlet=medial(tag,level)
            else:
                left,right=sorted(centres,key=lambda point:point[0])
                return dict(inlet=inlet,inlet_axis_reference=medial(tag,reference_z),
                            outlet_right=right,outlet_left=left)
    raise ValueError('No persistent main-bronchus split compatible with the matched proximal design was found')


def reconstruct(mask,origin,spacing,out,slicer, *, label='dominant'):
    grid=out/f'{label}-lumen-grid.npz'
    surface=out/f'{label}-reconstructed-surface.npz'
    np.savez_compressed(grid,mask=mask,origin=origin,spacing=spacing)
    command=[str(slicer),str(Path(__file__).with_name('phase20_surface.py')),
             str(grid),str(surface)]
    with (out/f'{label}-slicer-reconstruction.log').open('wb') as stream:
        subprocess.run(command,check=True,stdout=stream,stderr=subprocess.STDOUT,timeout=180)
    with np.load(surface,allow_pickle=False) as data:
        offsets=np.linalg.norm(data['vertices']-data['raw_vertices'],axis=1)
        return trimesh.Trimesh(data['vertices'],data['faces'],process=False),{
            'sinc_smoothing_displacement_mm_max_p95':np.quantile(offsets,[1,.95]).tolist()}


def execute(out,source,slicer,state):
    phase8.configure_foam()
    mask,origin,spacing,state['input_grid'],fragments=input_grid(source)
    label26,count26=ndimage.label(mask|fragments,structure=np.ones((3,3,3),dtype=bool))
    sizes26=np.sort(np.bincount(label26[(mask|fragments)])[1:])
    phase6.save_json(out/'case02-voxel-connectivity-audit.json',{
        'foreground_voxels':int(sizes26.sum()),
        'components_26_connected':count26,
        'largest_26_connected_voxels':int(sizes26[-1]),
        'smallest_to_largest_26_connected_voxels':sizes26.tolist()})
    whole,state['full_label_reconstruction']=reconstruct(mask|fragments,origin,spacing,out,slicer,label='full')
    state['full_label_surface']=surface_audit(whole)
    components=trimesh.graph.connected_component_labels(whole.face_adjacency,node_count=len(whole.faces))
    state['full_label_surface']['connected_face_region_sizes_descending']=np.sort(np.bincount(components))[::-1].tolist()
    del whole
    markers=identify_markers(mask,origin,spacing)
    wall,state['reconstruction']=reconstruct(mask,origin,spacing,out,slicer)
    state['original_surface']=surface_audit(wall)
    if wall.is_volume:
        state['original_surface']['self_intersection_pairs']=intersections(wall,out/'reconstructed-wall.off')
    state['markers']=marker_checks(wall,markers,mask,origin,spacing)
    ct=nib.load(source/'2_CT_HR.nii.gz')
    inverse=np.linalg.inv(ct.affine)
    for name,point in markers.items():
        voxel=np.rint(nib.affines.apply_affine(inverse,point)).astype(int)
        state['markers'][name]['ct_voxel_ijk']=voxel.tolist()
        state['markers'][name]['ct_voxel_intensity']=float(ct.dataobj[tuple(voxel)])
    if not all(item['inside_by_winding'] and item['inside_segmentation'] for item in state['markers'].values()):
        raise ValueError('A reconstructed airway marker lies outside the lumen')
    state['centreline']=medial_paths(mask,origin,spacing,markers)
    planes=section_planes(markers,state['centreline'],markers['inlet_axis_reference']-markers['inlet'])
    state['planes']=planes
    def retained(points):
        return np.logical_and.reduce([(points-plane['point_ras_mm'])@plane['outward_normal']<=0
                                      for plane in planes.values()])
    state['fragment_voxels_in_retained_halfspaces']=int(retained(origin+np.argwhere(fragments)*spacing).sum())
    if state['fragment_voxels_in_retained_halfspaces']:
        raise ValueError('An excluded fragment intersects the retained proximal domain half-spaces')
    for axis,pads in enumerate(state['input_grid']['background_padding_at_scan_edges']):
        for end,padded in enumerate(pads):
            if padded:
                edge=1 if end==0 else mask.shape[axis]-2
                boundary=np.argwhere(np.take(mask,edge,axis=axis))
                points=np.insert(boundary,axis,edge,axis=1)
                if retained(origin+points*spacing).any():
                    raise ValueError('The retained proximal airway intersects a native scan edge')
    raw,rims,state['discarded_clipped_components']=clip_surface(wall,planes)
    domain,_,boundaries=cap_surface(raw,rims,planes)
    state['raw_domain_audit']=validate_domain(domain,out/'raw-domain-ras-mm.off')
    phase8.section_plot(out/'case02-cut-sections.png',mask,origin,spacing,raw,rims,planes,label='Case 02',ct=ct)
    phase8.centreline_plot(out/'case02-centreline.png',raw,state,label='Case 02')
    case=out/'flow-6'
    geometry=phase8.prepare_surface(case,raw,boundaries,planes,.55,phase6.GMSH)
    state['prepared_surface']=geometry
    state['surface_path']=str(case)
    phase6.save_json(case/'geometry.json',geometry)
    for key in phase12.INPUTS:
        path=case/key
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes((phase12.DEFAULT/'refined'/key).read_bytes())
    mesh_and_solve(out,case,geometry,state,.41,.65)


def mesh_and_solve(out,case,geometry,state,near_mm,far_mm):
    state['case_path']=str(case)
    phase6.tetrahedral_mesh(case,geometry,phase6.GMSH,min_size_m=near_mm*.001,max_size_m=far_mm*.001,
                            size_field='Mesh.MeshSizeExtendFromBoundary = 1;')
    mesh,state['mesh']=phase8.inspect_mesh(case,geometry)
    phase6.save_json(case/'mesh-quality-initial.json',state['mesh'])
    if not state['mesh']['accepted'] and state['mesh']['regions']==1 and state['mesh']['patches_passed']:
        from .phase6_conditioning import condition_case
        shutil.copyfile(case/'checkMesh.log',case/'checkMesh-initial.log')
        correction=condition_case(case/'airway.msh',case/'conditioning',case01=False)
        phase6.save_json(case/'mesh-conditioning.json',correction)
        native,archive,replacement=[(case/name).resolve() for name in
                                     ('constant/polyMesh','initial-polyMesh','conditioning/constant/polyMesh')]
        if not all(path.is_relative_to(case.resolve()) for path in (native,archive,replacement)):
            raise ValueError('Invalid native mesh replacement path')
        native.rename(archive)
        replacement.rename(native)
        mesh,state['mesh']=phase8.inspect_mesh(case,geometry)
    phase6.save_json(case/'mesh-quality.json',state['mesh'])
    if not state['mesh']['accepted']:
        raise ValueError('Case 02 did not pass all native mesh criteria')
    control=case/'system/controlDict'
    control.write_text(re.sub(r'writeInterval\s+\d+;', 'writeInterval 50;',
                              control.read_text(encoding='ascii')),encoding='ascii')
    state['status']='mesh accepted, solving'
    phase6.save_json(out/'geometry-and-run-status.json',state)
    state['verification']=phase12.solve_case(case,mesh,phase6.FLOW)
    phase6.save_json(out/'geometry-and-run-status.json',state)
    if not state['verification']['accepted']:
        raise ValueError('Case 02 failed the existing terminal verification gates')
    state['metrics'],_=phase13.measure(case,geometry,state,state['verification'])
    phase6.save_json(case/'metrics.json',state['metrics'])


def retry_volume(out,state,near_mm):
    case=out/f'volume-retry-{near_mm:g}'
    case.mkdir()
    original=out/'flow-6'
    for key in (*phase12.INPUTS,'domain.off'):
        destination=case/key
        destination.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(original/key,destination)
    mesh_and_solve(out,case,state['prepared_surface'],state,near_mm,.72)


def retry_surface(out,state,edge_mm):
    case=out/f'surface-retry-{edge_mm:g}'
    original=out/'flow-6'
    raw=trimesh.load_mesh(original/'raw-wall.off',process=False)
    planes=state['planes']
    _,_,boundaries=cap_surface(raw,section_rims(raw,planes),planes)
    geometry=phase8.prepare_surface(case,raw,boundaries,planes,edge_mm,phase6.GMSH)
    state['prepared_surface']=geometry
    state['surface_path']=str(case)
    phase6.save_json(case/'geometry.json',geometry)
    for key in phase12.INPUTS:
        destination=case/key
        destination.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(original/key,destination)
    mesh_and_solve(out,case,geometry,state,.45,.75)


def compare(out,state):
    geometry3=phase12.read_json(phase12.SOURCE/'prepared/fine/surface-audit.json')
    geom_source3=phase12.read_json(phase12.SOURCE/'prepared/geometry-metadata.json')
    metrics3=phase12.read_json(phase12.DEFAULT/'advanced-analysis.json')['refined']
    surface3=phase12.SOURCE/'prepared/fine/domain-ras-mm.off'
    records={'Case 03':(geometry3,geom_source3,surface3,metrics3)}
    if 'prepared_surface' in state:
        records['Case 02']=(state['prepared_surface'],state,
                            Path(state.get('surface_path',out/'flow-6'))/'domain-ras-mm.off',state.get('metrics'))
    comparison={}
    fig,axes=plt.subplots(1,2,figsize=(10,4.3),layout='constrained')
    for name,(geometry,original,path,metric) in records.items():
        domain=trimesh.load_mesh(path,process=False)
        inlet=np.asarray(geometry['boundaries']['inlet']['centroid_ras_mm'])
        n=-np.asarray(geometry['boundaries']['inlet']['outward_normal'])
        cap_begin=min(float(((
            trimesh.load_mesh(path.parent/f'{port}-ras-mm.stl',process=False).vertices-inlet)@n).min())
            for port in phase6.OUTLETS)
        samples=np.linspace(.25,cap_begin-.25,32)
        areas=phase19.section_profile(domain,inlet,n,samples)
        axes[0].plot(samples,areas,label=name)
        axes[1].plot(samples/cap_begin,areas,label=name)
        normal_right=np.array(geometry['boundaries']['outlet_right']['outward_normal'])
        normal_left=np.array(geometry['boundaries']['outlet_left']['outward_normal'])
        paths=original['centreline']['paths']
        comparison[name]={'inlet_to_ridge_mm':float(np.linalg.norm(inlet-original['centreline']['carina_ras_mm'])),
                          'voxel_centreline_arc_lengths_mm':{
                              branch:float(np.linalg.norm(np.diff(points,axis=0),axis=1).sum())
                              for branch,points in paths.items()},
                          'right_left_outlet_normal_angle_degrees':float(np.degrees(np.arccos(
                              np.clip(normal_right@normal_left,-1,1)))),
                          'enclosed_volume_mm3':geometry['audit']['oriented_triangle_integral_mm3'],
                          'pre_outlet_sample_s_mm':samples.tolist(),'area_profile_mm2':areas.tolist(),
                          'minimum_sampled_pre_outlet_area_mm2':float(areas.min()),
                          'boundaries':geometry['boundaries'],'metrics':metric}
    for ax,label in zip(axes,('Station from inlet (mm)','Fraction of pre-outlet axial interval'),strict=True):
        ax.set(xlabel=label,ylabel='Section area (mm²)')
        ax.legend()
    fig.savefig(out/'multicase-area-profiles.png',dpi=170)
    plt.close(fig)
    if 'metrics' in state:
        fig,axes=plt.subplots(1,3,figsize=(10,4),layout='constrained')
        configurations=(('Static pressure drop (Pa)','flow_weighted_static_drop_pa'),
                        ('Volume mean speed (m/s)','volume_mean_speed_m_s'),('Right outlet (%)','right_outlet'))
        for ax,(label,key) in zip(axes,configurations,strict=True):
            values=[(record[3][key] if key!='right_outlet' else record[3]['flow_split_pct']['outlet_right'])
                    for record in records.values()]
            ax.bar(list(records),values,color=['#337187','#5c9c7c'])
            ax.set(ylabel=label)
        fig.suptitle('Comparable imposed flow · 6 L/min')
        fig.savefig(out/'multicase-flow-comparison.png',dpi=170)
        plt.close(fig)
        section_data=[]
        reversal_fig,reversal_axes=plt.subplots(1,2,figsize=(9,4.5),layout='constrained',sharey=False)
        cases=(('Case 03',phase12.DEFAULT/'refined'),('Case 02',Path(state['case_path'])))
        for ax,(name,case_path) in zip(reversal_axes,cases,strict=True):
            geometry,source,_,metric=records[name]
            data=phase13.read_case(case_path,geometry)
            section_data.append((name,phase14.slices(phase14.TetraField(data),geometry),metric))
            _,axial=phase13.axial_reversal(data,geometry,source)
            xyz=data['centres']*1000
            xyz-=np.asarray(source['centreline']['carina_ras_mm'])
            marked=xyz[axial<-.02]
            ax.scatter(xyz[::18,0],xyz[::18,2],s=1,c='#bdcbd1',linewidths=0)
            ax.scatter(marked[:,0],marked[:,2],s=2,c='#aa402f',linewidths=0)
            if not len(marked):
                ax.text(.5,.04,'No cells below threshold',transform=ax.transAxes,ha='center',fontsize=9)
            ax.set(title=name,xlabel='Right of carina (mm)',ylabel='Superior to carina (mm)',aspect='equal')
        reversal_fig.suptitle('Native axial reversal below −0.02 m/s · 6 L/min')
        reversal_fig.savefig(out/'multicase-axial-reversal.png',dpi=170)
        plt.close(reversal_fig)
        speed_max=max(item[2]['peak_speed_m_s'] for item in section_data)
        pressure=np.concatenate([section[-1].ravel() for _,cuts,_ in section_data for section in cuts])
        for field,units,palette,limits in (
                ('velocity','Speed (m/s)','magma',(0,speed_max)),
                ('pressure','Static gauge pressure (Pa)','viridis',(np.nanmin(pressure),np.nanmax(pressure)))):
            fig,axes=plt.subplots(2,3,figsize=(10,6.2),layout='constrained')
            for row,(name,sections,_) in zip(axes,section_data,strict=True):
                for ax,(port,_,x,y,u,p) in zip(row,sections,strict=True):
                    values=np.linalg.norm(u,axis=2) if field=='velocity' else p
                    plot=ax.pcolormesh(x,y,values,shading='auto',vmin=limits[0],vmax=limits[1],cmap=palette)
                    ax.set(title=f'{name} · {port.replace("_"," ")}',xlabel='In-plane mm',aspect='equal')
            fig.colorbar(plot,ax=axes,label=units,shrink=.8)
            fig.suptitle(f'{field.title()} across engineering sections · 2 mm inward from each cap')
            fig.savefig(out/f'multicase-{field}-sections.png',dpi=170)
            plt.close(fig)
        with (out/'comparison.csv').open('w',newline='',encoding='utf-8') as stream:
            writer=csv.writer(stream)
            keys=('flow_weighted_static_drop_pa','combined_total_pressure_loss_pa',
                  'peak_speed_m_s','volume_mean_speed_m_s','global_imbalance_pct')
            writer.writerow(('case','inlet_flow_l_min',*keys,'right_share_pct','left_share_pct',
                             'axial_reverse_volume_pct_at_0.02_m_s'))
            for name,record in comparison.items():
                metric=record['metrics']
                writer.writerow((name,metric['inlet_flow_l_min'],*(metric[key] for key in keys),
                                 *(metric['flow_split_pct'][port] for port in phase6.OUTLETS),
                                 metric['axial_reversal']['reverse_volume_pct_by_threshold']['0.02']))
    phase6.save_json(out/'comparison.json',comparison)
    return comparison


def report_results(path,state,comparison):
    grid=state.get('input_grid',{})
    raw=state.get('full_label_surface',{})
    regions=raw.get('connected_face_region_sizes_descending',[])
    lines=['# Phase 20 · Case 02 and Case 03 AeroPath comparison','',
           'Case 02 was the sole additional case selected. Its CT and airway annotation were already available locally. '
           'Case 03 uses the accepted refined benchmark. The two cases share the 6 L/min engineering boundary and '
           'solver settings. Their anatomy and cut areas differ, so the comparison does not establish biological '
           'or clinical differences.','',
           f'CT and mask share shape {grid.get("shape")}, matching affine and native axis codes '
           f'{grid.get("native_axis_codes")}. RAS grid spacing was '
           f'{grid.get("voxel_spacing_mm")} mm. Dominant label retained {grid.get("dominant_voxels")} of '
           f'{grid.get("foreground_voxels")} voxels using face connectivity '
           f'({grid.get("label_components_6_connected")} components). The per-fragment inventory gives coordinates and '
           'sizes. The separate 26-neighbor audit records the component count when touching edges and corners are included. '
           'The labelmap was reconstructed at the half-voxel '
           'isosurface using Slicer VTK Flying Edges and ten windowed-sinc iterations at pass band 0.15. '
           'The method kept the physical RAS coordinates and added no image content.','',
           f'Removed fragments contributed {state.get("fragment_voxels_in_retained_halfspaces","unavailable")} voxels '
           'inside the retained half-spaces. Their size, proximity and spatial bounds are in the geometry metadata.','',
           f'The full-label VTK reconstruction has {raw.get("triangles","unavailable")} triangles, '
           f'{raw.get("components","unavailable")} connected components, '
           f'{raw.get("boundary_edges","unavailable")} boundary edges and '
           f'{raw.get("non_manifold_edges","unavailable")} non-manifold edges. Its largest connected region has '
           f'{regions[0] if regions else "unavailable"} triangles. These counts are for the stated '
           'reconstruction algorithm. The dominant-label and proximal derivative audits are recorded separately.','',
           'Inlet and outlet landmarks come from the medial voxels and an axial label-component split with a '
           'persistent common parent and two distinct distal branches. Cut normals come from the medial paths. '
           'Only one connected wall with three marker-containing rims is retained. Both cut-section figures and '
           'native surface and mesh checks are archived.','',
           'Both 6 L/min solves use the Case 03 steady incompressible laminar model, air density '
           f'{phase6.CONFIG.density_kg_m3:g} kg/m³, dynamic viscosity {phase6.CONFIG.dynamic_viscosity_pa_s:.3g} Pa·s, '
           'prescribed volumetric inlet flow, no-slip walls and equal fixed gauge pressures at the '
           'outlets. Static pressure uses area means on the caps with the two outlet means weighted by net flow. '
           'Total pressure uses through-flow-weighted cap means with the same net outlet weighting. '
           'Pressure and velocity section plots use matching cap-relative offsets of 2 mm inward.','',
           '| Case | Volume (mm³) | Inlet to ridge (mm) | Smallest sampled pre-outlet area (mm²) | Inlet / right / left cap areas (mm²) | Branch-normal angle (°) |',
           '| --- | ---: | ---: | ---: | --- | ---: |']
    for name,value in comparison.items():
        areas=' / '.join(f'{value["boundaries"][p]["area_mm2"]:.2f}' for p in PORTS)
        lines.append(f'| {name} | {value["enclosed_volume_mm3"]:.2f} | {value["inlet_to_ridge_mm"]:.2f} | '
                     f'{value["minimum_sampled_pre_outlet_area_mm2"]:.2f} | '
                     f'{areas} | {value["right_left_outlet_normal_angle_degrees"]:.2f} |')
    lines.extend(['','| Case | Static drop (Pa) | Total loss (Pa) | Peak / mean speed (m/s) | Right share (%) | '
                  'Axial reversal below −0.02 m/s (volume %) | Imbalance (%) |',
                  '| --- | ---: | ---: | --- | ---: | ---: | ---: |'])
    for name,value in comparison.items():
        m=value['metrics']
        if m:
            lines.append(f'| {name} | {m["flow_weighted_static_drop_pa"]:.6f} | {m["combined_total_pressure_loss_pa"]:.6f} | '
                         f'{m["peak_speed_m_s"]:.4f} / {m["volume_mean_speed_m_s"]:.4f} | '
                         f'{m["flow_split_pct"]["outlet_right"]:.3f} | '
                         f'{m["axial_reversal"]["reverse_volume_pct_by_threshold"]["0.02"]:.5g} | '
                         f'{m["global_imbalance_pct"]:.4g} |')
    lines.extend(['','Area profiles are perpendicular to each inlet-derived tracheal axis and stop before the first '
                  'outlet cap. Their normalized plot divides by each case’s pre-outlet axial interval. '
                  'The numerical companion also records voxel-centreline arcs, which carry voxel stair-step error. '
                  'Flow reversal uses approximate local axes and is a screening diagnostic. Different domain lengths, '
                  'boundary positions and near-wall discretization limit interpretation.','',
                  f'Case 02 execution state **{state["status"]}**.'])
    if 'metrics' in state:
        m=state['metrics']
        baseline=comparison['Case 03']['metrics']
        changes=[m[k]-baseline[k] for k in ('flow_weighted_static_drop_pa','combined_total_pressure_loss_pa')]
        right_shift=m['flow_split_pct']['outlet_right']-baseline['flow_split_pct']['outlet_right']
        lines.extend(['',f'Case 02 minus Case 03 yielded {changes[0]:+.5f} Pa in static drop, '
                      f'{changes[1]:+.5f} Pa in total-pressure loss and {right_shift:+.3f} percentage points '
                      'in rightward flow share. These contrasts include the different cut areas and orientations.',
                      f'Case 02 reached the native terminal checks at iteration {state["verification"]["iteration"]:g}.',
                      f'Case 02 had {m["patches"]["outlet_right"]["reverse_flow_l_min"]:.5f} L/min of right-cap reverse '
                      'flow. Both domains had zero flagged cell volume at the −0.02 m/s screen. At the zero threshold, '
                      f'Case 02 had {m["axial_reversal"]["reverse_volume_pct_by_threshold"]["0.0"]:.3f}% of its volume '
                      'with a negative projection. The local-axis definition and thresholds limit attribution to separation.'])
    if 'mesh' in state:
        mesh=state['mesh']
        surface=state['prepared_surface']
        audit=surface['audit']
        lines += ['',f'The final surface has {audit["triangles"]:,} triangles in {audit["components"]} region, '
                  f'{audit["boundary_edges"]} boundary edges, {audit["non_manifold_edges"]} non-manifold edges and '
                  f'{audit["self_intersection_pairs"]} self-intersection pairs. Maximum sampled original-to-remeshed '
                  f'wall displacement was {surface["wall_displacement_mm"]["original_to_remeshed"]["max_mm"]:.3f} mm.']
        lines += ['', f'Case 02 mesh contained {mesh["cells"]:,} cells and {mesh["faces"]:,} faces in '
                  f'{mesh["regions"]} region(s). Maximum non-orthogonality was '
                  f'{mesh["maximum_nonorthogonality_degrees"]:.2f}° and maximum skewness '
                  f'{mesh["maximum_skewness"]:.3f}. Native quality acceptance was {mesh["accepted"]}.']
    trials={trial['case']:trial for trial in state.get('prior_mesh_attempts',[])}
    for trial in trials.values():
        if not trial['failure_lines']:
            continue
        lines += ['',f'The archived {trial["case"]} mesh failed these native checks. '
                  +' '.join(trial['failure_lines'])]
    for trial in state.get('prior_surface_attempts',[]):
        lines += ['',f'The archived {trial["case"]} surface was rejected during geometry preparation. '
                  f'{trial["failure"]}']
    if state.get('failure'):
        lines.append(state['failure'])
    lines += ['','Numerical verification is confined to the documented geometry, mesh, solver and conservation gates. '
              'The comparison has one case pair and retains discretization, segmentation and domain-cut sensitivity. '
              'Case-specific ventilation and clinical diagnosis would require independent physical or clinical evidence.']
    path.write_text('\n'.join(lines)+'\n',encoding='utf-8')


def summarize(out,report,state):
    comparison=compare(out,state)
    report_results(report,state,comparison)
    manifest=out/'artifact-manifest.txt'
    names=sorted({manifest.name,*(p.relative_to(out).as_posix()
                                  for p in out.rglob('*') if p.is_file())})
    manifest.write_text('\n'.join(names)+'\n',encoding='utf-8')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=OUT)
    parser.add_argument('--source',type=Path,default=SOURCE)
    parser.add_argument('--report',type=Path,default=REPORT)
    parser.add_argument('--slicer-python',type=Path)
    parser.add_argument('--stage1',type=Path,default=phase19.OUT)
    parser.add_argument('--retry-mesh',type=float,help='Retry only volume sizing on the archived surface, in mm')
    parser.add_argument('--retry-surface',type=float,help='Resample the saved raw wall at a different edge target, in mm')
    parser.add_argument('--summarize',action='store_true',help='Regenerate comparisons from the archived native fields')
    args=parser.parse_args()
    if not (args.stage1/'summary.json').exists() or not phase12.read_json(args.stage1/'summary.json').get('stage1_closed'):
        parser.error('Complete the Stage 1 summary before running Stage 2')
    if args.slicer_python is None:
        install=Path.home()/'AppData/Local/slicer.org'
        tools=sorted(install.glob('*/bin/PythonSlicer.exe'))
        if not tools:
            parser.error('Pass the path to the installed Slicer Python runtime')
        args.slicer_python=tools[-1]
    out=args.output.resolve()
    if args.summarize:
        state=phase12.read_json(out/'geometry-and-run-status.json')
        summarize(out,args.report,state)
        return int(state['status']!='numerically verified')
    retry=args.retry_mesh is not None or args.retry_surface is not None
    if not retry:
        out.mkdir(parents=True)
        state={'status':'stopped'}
    else:
        state=phase12.read_json(out/'geometry-and-run-status.json')
        if state['status']=='numerically verified':
            return 0
        if 'prepared_surface' not in state:
            parser.error('The archived Case 02 has no prepared surface')
        case_name=Path(state.get('case_path',out/'flow-6')).name
        if state.get('mesh') and not any(item['case']==case_name for item in state.get('prior_mesh_attempts',[])):
            state.setdefault('prior_mesh_attempts',[]).append(
                {'case':case_name,'failure_lines':state['mesh']['native_failure_lines']})
        state.pop('failure',None)
        state['status']='stopped'
    try:
        if not retry:
            execute(out,args.source.resolve(),args.slicer_python.resolve(),state)
        else:
            phase8.configure_foam()
            if args.retry_surface is not None:
                retry_surface(out,state,args.retry_surface)
            else:
                retry_volume(out,state,args.retry_mesh)
        if any(phase12.digest(args.source/name)!=sha for name,sha in state['input_grid']['inputs'].items()):
            raise ValueError('Case 02 input digests differ from the saved provenance')
        state['status']='numerically verified'
    except (OSError,RuntimeError,ValueError,subprocess.SubprocessError) as exc:
        state['failure']=str(exc)
        state['status']='stopped'
        if args.retry_surface is not None:
            name=f'surface-retry-{args.retry_surface:g}'
            if Path(state.get('surface_path',out/'flow-6')).name!=name:
                state.setdefault('prior_surface_attempts',[]).append({'case':name,'failure':str(exc)})
        print(f'Stage 2 stopped: {exc}',flush=True)
    finally:
        phase6.save_json(out/'geometry-and-run-status.json',state)
        summarize(out,args.report,state)
    return int(state['status']!='numerically verified')


if __name__=='__main__':
    raise SystemExit(main())
