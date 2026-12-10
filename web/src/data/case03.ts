export type Port = 'inlet' | 'carina' | 'outlet_right' | 'outlet_left'
export type DisplayPoint = [number, number, number]
export type TrackPoint = [number, number, number, number, number]
export type FieldSample = [number, number, number, number, number]
export type Mode = 'geometry' | 'speed' | 'pressure' | 'tracks'

export interface Case03Geometry {
  positions: number[]
  indices: number[]
  markers: Record<Port, DisplayPoint>
}

export interface Case03Field {
  samples: FieldSample[]
  tracks: TrackPoint[][]
}

export interface Case03Metrics {
  drop_pa: number
  total_loss_pa: number
  peak_m_s: number
  mean_m_s: number
  right_pct: number
  left_pct: number
  imbalance_pct: number
  inlet_l_min: number
  iterations: number
  inlet_reynolds: number
}
export type Case03Flow = { rate: number } & ({ accepted: false } | ({ accepted: true } & Case03Metrics))
export interface Case03Study {
  flows: Case03Flow[]
  meshes: (Case03Metrics & { label: string; cells: number; effective_h_mm: number })[]
  mesh_changes: { drop_pa_relative_pct: number }[]
  scale: {speed: [number, number]; pressure: [number, number]}
}

export const portLabels: Record<Port, string> = {
  inlet: 'Tracheal inlet',
  carina: 'Carina',
  outlet_right: 'Right outlet',
  outlet_left: 'Left outlet',
}
export const speedColors = ['#18102d', '#742a81', '#dc5373', '#f69a62', '#fff0a2']
export const pressureColors = ['#440154', '#3b528b', '#21918c', '#5ec962', '#fde725']
