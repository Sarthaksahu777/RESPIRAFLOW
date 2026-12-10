import { useEffect, useMemo, useRef, useState } from 'react'
import { pressureColors, speedColors } from '../data/case03'
import { number } from '../data/projectData'
import { coreAsset, fetchResearch, type ComparisonSection, type FieldKind } from '../data/researchCore'

export function useComparisonFields(left: string | undefined, right: string | undefined) {
  const key = left && right ? `${left}|${right}` : ''
  const [request, setRequest] = useState<{ key: string; pair?: ComparisonSection[] }>()
  useEffect(() => {
    if (!key || !left || !right) return
    const controller = new AbortController()
    Promise.all([left, right].map(file => fetchResearch<ComparisonSection>(coreAsset(file), controller.signal)))
      .then(pair => { if (!controller.signal.aborted) setRequest({ key, pair }) })
      .catch(() => { if (!controller.signal.aborted) setRequest({ key }) })
    return () => controller.abort()
  }, [key, left, right])
  return { pair: request?.key === key ? request.pair : undefined, failed: request?.key === key && !request.pair }
}

const ramps = { speed: speedColors, pressure: pressureColors }
const colors = Object.fromEntries(Object.entries(ramps).map(([field, ramp]) => [
  field, ramp.map(hex => [1, 3, 5].map(start => parseInt(hex.slice(start, start + 2), 16))),
]))

export function usePairRange(pair: ComparisonSection[] | undefined, kind: FieldKind): [number, number] | undefined {
  return useMemo(() => {
    if (!pair) return undefined
    const values = pair.flatMap(field => field[kind])
    return [kind === 'speed' ? 0 : Math.min(...values), Math.max(...values)]
  }, [pair, kind])
}

export function ComparisonField({ name, section, kind, range }: {
  name: string; section: ComparisonSection; kind: FieldKind; range: [number, number]
}) {
  const canvas = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const context = canvas.current?.getContext('2d')
    if (!context) return
    const image = context.createImageData(section.size, section.size)
    const [low, high] = range
    const palette = colors[kind]
    section.index.forEach((index, sample) => {
      const stop = high > low ? (palette.length - 1) * (section[kind][sample] - low) / (high - low) : 0
      const anchor = Math.min(palette.length - 2, Math.floor(stop))
      const fraction = stop - anchor
      for (let channel = 0; channel < 3; channel++) {
        image.data[index * 4 + channel] = palette[anchor][channel] * (1 - fraction) + palette[anchor + 1][channel] * fraction
      }
      image.data[index * 4 + 3] = 255
    })
    context.putImageData(image, 0, 0)
  }, [section, kind, range])
  return <canvas ref={canvas} width={section.size} height={section.size} role="img"
    aria-label={`${name} ${kind === 'speed' ? 'speed' : 'static pressure'} section`} />
}

export function PairLegend({ kind, range }: { kind: FieldKind; range: [number, number] }) {
  return <div className="pair-legend">
    <strong>{kind === 'speed' ? 'Speed (m/s)' : 'Static gauge pressure (Pa)'} · shared scale</strong>
    <div className="pair-gradient"><span>{number(range[0], 3)}</span>
      <i style={{ background: `linear-gradient(90deg, ${ramps[kind].join(',')})` }} />
      <span>{number(range[1], 3)}</span></div>
  </div>
}
