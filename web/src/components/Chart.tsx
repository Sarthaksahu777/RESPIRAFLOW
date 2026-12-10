import { useEffect, useRef } from 'react'
import { init, use, type EChartsType } from 'echarts/core'
import { BarChart } from 'echarts/charts'
import { GridComponent, MarkLineComponent, TooltipComponent } from 'echarts/components'
import { SVGRenderer } from 'echarts/renderers'
import type { Experiment, Metric } from '../data/projectData'

use([BarChart, GridComponent, MarkLineComponent, TooltipComponent, SVGRenderer])

export default function Chart({ experiment, metric, selection = -1, onPick }: {
  experiment: Experiment; metric: Metric; selection?: number; onPick?: (index: number) => void
}) {
  const element = useRef<HTMLDivElement>(null)
  const instance = useRef<EChartsType>(null)
  useEffect(() => {
    if (!element.current) return
    const chart = init(element.current, undefined, { renderer: 'svg' })
    instance.current = chart
    const observer = new ResizeObserver(() => chart.resize())
    observer.observe(element.current)
    return () => { observer.disconnect(); chart.dispose(); instance.current = null }
  }, [])
  useEffect(() => {
    const chart = instance.current
    if (!chart) return
    const compact = () => window.matchMedia('(max-width: 520px)').matches
    chart.setOption({
      animation: !window.matchMedia('(prefers-reduced-motion: reduce)').matches,
      animationDuration: 350,
      backgroundColor: 'transparent',
      textStyle: { fontFamily: 'Inter Variable, sans-serif' },
      grid: { top: 42, left: 65, right: 18, bottom: experiment.samples.length > 4 ? 82 : 56 },
      tooltip: {
        trigger: 'item', confine: true, backgroundColor: '#132736', borderColor: '#254858',
        textStyle: { color: '#eff9ff' }, valueFormatter: (value: unknown) => `${value} ${metric.unit}`,
      },
      xAxis: {
        type: 'category', data: experiment.samples.map(s => s.label),
        name: experiment.axis, nameLocation: 'middle', nameGap: experiment.samples.length > 4 ? 58 : 35,
        nameTextStyle: { color: '#a1b8c8', fontSize: 12 }, axisTick: { show: false },
        axisLine: { lineStyle: { color: '#34505e' } },
        axisLabel: { color: '#b0c2cf', fontSize: 11, interval: 0, rotate: experiment.samples.length > 4 ? 26 : 0 },
      },
      yAxis: {
        type: 'value', min: 0, name: `${metric.label} (${metric.unit})`, nameLocation: 'end',
        nameTextStyle: { color: '#a1b8c8', align: 'left', fontSize: 12 },
        axisLabel: { color: '#adc2ce', fontSize: 11,
          formatter: (value: number) => value && Math.abs(value) < .001 ? value.toExponential(1) : String(value) },
        splitLine: { lineStyle: { color: '#1d3444', type: 'dashed' } },
      },
      series: [{
        name: metric.label, type: 'bar', barMaxWidth: 54,
        data: experiment.samples.map((sample, index) => ({
          value: sample.values[metric.id],
          itemStyle: { color: index === selection ? '#b1fff8' : index % 2 === 0 ? '#37cfc7' : '#76a6f5', borderRadius: [3, 3, 0, 0] },
        })),
        label: { show: !compact(), position: 'top', color: '#e0eff6', fontSize: 11,
          formatter: ({ value }: { value: number }) => value && Math.abs(value) < .001
            ? value.toExponential(2) : value.toFixed(metric.digits) },
        markLine: metric.reference === undefined ? undefined : {
          silent: true, symbol: 'none', lineStyle: { color: '#efbe7d', type: 'dashed' },
          label: { show: false }, data: [{ yAxis: metric.reference }],
        },
      }],
    }, { notMerge: true })
    const click = (event: { dataIndex?: number }) => {
      if (event.dataIndex !== undefined) onPick?.(event.dataIndex)
    }
    chart.on('click', click)
    return () => { chart.off('click', click) }
  }, [experiment, metric, selection, onPick])

  return <div ref={element} role="img" aria-label={`${metric.label} (${metric.unit}) by ${experiment.axis}. Exact values are in the data table.`} className="scientific-chart" />
}
