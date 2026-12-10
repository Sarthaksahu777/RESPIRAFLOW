import { asset } from './projectData'
import type { Case03Flow, Case03Study, Port } from './case03'

export type AirwayCase = '02' | '03'
export type SectionPort = Exclude<Port, 'carina'>
export type CTPlane = 'axial' | 'coronal' | 'sagittal'
export type FieldKind = 'speed' | 'pressure'
export type SectionOutline = [number, number][][]
export type NarrowingVariant = 'baseline' | 'area25' | 'area50' | 'area65' | 'eccentric50'
export interface ComparisonSection {
  size: number
  index: number[]
  speed: number[]
  pressure: number[]
}

export type RecordedFlow = Case03Flow & {
  checks?: Record<string, boolean>
  residuals?: Record<string, number>
  scale?: Case03Study['scale']
}

export interface ResearchCase {
  flow_rates: RecordedFlow[]
  full_triangles: number
  domain_triangles: number
  domain_volume_mm3: number
  ports_mm2: Record<SectionPort, number>
  inlet_outline_mm: SectionOutline
  minimum_pre_outlet_mm2: number
  comparison_field: string
  cells: number
  ct: { spacing_mm: [number, number, number]; views: Record<CTPlane, number> }
}

export interface ResearchCatalog {
  scale: Case03Study['scale']
  cases: Record<AirwayCase, ResearchCase>
  section_offset_mm: number
  section_width_mm: number
  mesh_study: { meshes: Case03Study['meshes']; changes: Case03Study['mesh_changes'] }
  conditions: { density_kg_m3: number; dynamic_viscosity_pa_s: number }
  narrowing: {
    verified: { geometry: NarrowingVariant; flow_l_min: number; static: number; total: number; right: number;
      peak: number; mean: number; throat_bulk: number; comparison_field: string }[]
    geometry: Record<NarrowingVariant, { outline_mm: SectionOutline; minimum_area_mm2?: number; area_reduction_pct?: number }>
    section_from_inlet_mm: number
    infeasible_lengths_mm: number[]
    unaccepted: string[]
  }
}

export const airwayCases = ['03', '02'] as const
export const sectionPorts = ['inlet', 'outlet_right', 'outlet_left'] as const
export const ctPlanes = ['coronal', 'axial', 'sagittal'] as const

export const coreAsset = (file: string) => asset(`research-core/${file}`)
export const caseAsset = (id: AirwayCase, file: string) => coreAsset(`case${id}/${file}`)
export const nativeAsset = (id: AirwayCase, file: string) => id === '03'
  ? asset(`case03/${file}`)
  : caseAsset(id, file)

export async function fetchResearch<T>(url: string, signal: AbortSignal): Promise<T> {
  const response = await fetch(url, { signal })
  if (!response.ok) throw new Error(`Research asset unavailable (${response.status})`)
  return response.json()
}
