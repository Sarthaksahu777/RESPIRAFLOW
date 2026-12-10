import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { existsSync, readFileSync, readdirSync } from 'node:fs'
import { test } from 'node:test'
import { asset, anatomy, benchmarkError, experiments, findings, pipeline, proximal, reportFiles, residualExperiment, source, splitExperiment } from '../src/data/projectData.ts'
import { ctAsset, ctPlanes, evidenceMatrix, workflowEvidence } from '../src/data/exhibitData.ts'

const repositoryFile = (path) => new URL(`../../${path}`, import.meta.url)
const buildAsset = (path) => new URL(`../public/${path}`, import.meta.url)

test('core research catalog ships only verified runs with checksummed offline assets', () => {
  const file = name => buildAsset(`assets/research-core/${name}`)
  const read = name => JSON.parse(readFileSync(file(name), 'utf8'))
  const catalog = read('catalog.json')
  for (const [name, digest] of Object.entries(read('manifest.json'))) {
    assert.equal(createHash('sha256').update(readFileSync(file(name))).digest('hex'), digest, name)
  }
  assert.deepEqual(catalog.cases['02'].flow_rates.map(row => row.rate), [6])
  assert.deepEqual(catalog.cases['03'].flow_rates.map(row => row.rate), [3, 6, 9])
  assert.equal(catalog.narrowing.verified.length, 10)
  assert.deepEqual(catalog.narrowing.infeasible_lengths_mm, [10, 20, 30])
  assert.ok(catalog.narrowing.unaccepted.some(entry => entry.includes('eccentric50 9 L/min')))
  const expectedConditions = ['area25-6', 'area50-3', 'area50-6', 'area50-9', 'area65-6',
    'baseline-3', 'baseline-6', 'baseline-9', 'eccentric50-3', 'eccentric50-6']
  assert.deepEqual(catalog.narrowing.verified.map(row => `${row.geometry}-${row.flow_l_min}`).sort(), expectedConditions)
  const fields = [...catalog.narrowing.verified.map(row => row.comparison_field),
    ...Object.values(catalog.cases).map(row => row.comparison_field)]
  assert.deepEqual(fields.slice(0, 10).sort(), expectedConditions.map(id => `comparison/${id}.json`))
  for (const name of fields) {
    const section = read(name)
    assert.ok(section.index.length > 100)
    assert.ok(section.index.every((cell, index) => cell >= 0 && cell < section.size ** 2 &&
      (index === 0 || cell > section.index[index - 1])))
    assert.equal(section.index.length, section.speed.length)
    assert.equal(section.index.length, section.pressure.length)
    assert.ok(section.speed.every(value => Number.isFinite(value) && value >= 0))
    assert.ok(section.pressure.every(Number.isFinite))
  }
  const six = id => catalog.narrowing.verified.find(row => row.geometry === id && row.flow_l_min === 6)
  assert.deepEqual(['baseline', 'area25', 'area50', 'area65'].map(id => six(id).static.toFixed(5)),
    ['0.24384', '0.30879', '0.71283', '1.55728'])
  assert.deepEqual(['area50', 'eccentric50'].map(id => [six(id).total.toFixed(5), six(id).right.toFixed(2)]),
    [['0.36463', '46.60'], ['0.48452', '65.41']])
  const tracedVariants = catalog.narrowing.geometry
  assert.deepEqual(Object.keys(tracedVariants).sort(), ['area25', 'area50', 'area65', 'baseline', 'eccentric50'])
  assert.ok(Math.abs(tracedVariants.area50.minimum_area_mm2 - tracedVariants.eccentric50.minimum_area_mm2) < 0.03)
  const outlines = [...Object.values(tracedVariants).map(item => item.outline_mm),
    ...Object.values(catalog.cases).map(item => item.inlet_outline_mm)]
  for (const section of outlines) {
    assert.ok(section.length > 0)
    for (const loop of section) {
      assert.ok(loop.length > 4 && loop.every(point => point.length === 2 && point.every(value => Number.isFinite(value) && Math.abs(value) < 13)))
      assert.deepEqual(loop[0], loop.at(-1))
    }
  }
  const stage1 = repositoryFile('results/research-cycle/stage1/summary.json')
  if (existsSync(stage1)) {
    const archive = JSON.parse(readFileSync(stage1, 'utf8'))
    assert.ok(archive.stage1_closed)
    for (const row of catalog.narrowing.verified) {
      const actual = archive.results.find(entry => entry.geometry === row.geometry && entry.flow_l_min === row.flow_l_min)
      for (const key of ['static', 'total', 'right', 'peak', 'mean', 'throat_bulk']) assert.equal(row[key], actual[key])
    }
  }
  const stage2 = repositoryFile('results/research-cycle/stage2/geometry-and-run-status.json')
  if (existsSync(stage2)) {
    const archive = JSON.parse(readFileSync(stage2, 'utf8'))
    const case02 = catalog.cases['02']
    assert.equal(archive.status, 'numerically verified')
    assert.equal(case02.flow_rates[0].drop_pa, archive.metrics.flow_weighted_static_drop_pa)
    assert.equal(case02.flow_rates[0].total_loss_pa, archive.metrics.combined_total_pressure_loss_pa)
    assert.equal(case02.cells, archive.mesh.cells)
    assert.deepEqual(case02.flow_rates[0].checks, archive.verification.checks)
  }
  const archivedStudy = JSON.parse(readFileSync(buildAsset('assets/case03/study.json'), 'utf8'))
  assert.deepEqual(catalog.mesh_study.meshes, archivedStudy.meshes)
  assert.deepEqual(catalog.mesh_study.meshes.map(row => [row.cells, row.drop_pa.toFixed(5), row.total_loss_pa.toFixed(5)]),
    [[23250, '0.22231', '0.12021'], [66218, '0.23964', '0.12656'], [139858, '0.24384', '0.12531']])
  assert.deepEqual(catalog.cases['03'].flow_rates.map(row => Math.round(row.inlet_reynolds)), [274, 549, 823])
  const caseComparison = repositoryFile('results/research-cycle/stage2/comparison.json')
  if (existsSync(caseComparison)) {
    const source = JSON.parse(readFileSync(caseComparison, 'utf8'))
    for (const [id, record] of Object.entries(catalog.cases)) {
      const row = record.flow_rates.find(flow => flow.rate === 6)
      const actual = source[`Case ${id}`]
      assert.equal(record.minimum_pre_outlet_mm2, actual.minimum_sampled_pre_outlet_area_mm2)
      assert.equal(row.drop_pa, actual.metrics.flow_weighted_static_drop_pa)
      assert.equal(row.total_loss_pa, actual.metrics.combined_total_pressure_loss_pa)
      assert.equal(row.right_pct, actual.metrics.flow_split_pct.outlet_right)
      assert.equal(row.peak_m_s, actual.metrics.peak_speed_m_s)
      assert.equal(row.mean_m_s, actual.metrics.volume_mean_speed_m_s)
    }
  }
  for (const flow of archivedStudy.flows) {
    const { checks, residuals, scale, ...exported } = catalog.cases['03'].flow_rates.find(row => row.rate === flow.rate)
    assert.deepEqual(exported, flow)
    assert.equal(scale.speed[1], flow.peak_m_s)
    assert.ok(scale.pressure[1] > scale.pressure[0])
  }
  for (const [id, study] of Object.entries(catalog.cases)) {
    assert.equal(readFileSync(file(`case${id}/full.glb`)).subarray(0, 4).toString(), 'glTF')
    for (const plane of ['axial', 'coronal', 'sagittal']) {
      const dimensions = kind => {
        const png = readFileSync(file(`case${id}/${plane}-${kind}.png`))
        assert.equal(png.subarray(1, 4).toString(), 'PNG')
        return [png.readUInt32BE(16), png.readUInt32BE(20)]
      }
      assert.deepEqual(dimensions('ct'), dimensions('mask'))
    }
    for (const run of study.flow_rates) {
      assert.ok(run.accepted && Object.values(run.checks).every(Boolean))
      assert.ok(Math.abs(run.inlet_l_min - run.rate) < 1e-9)
      assert.ok(Math.abs(run.right_pct + run.left_pct - 100) < 1e-9)
      for (const port of ['inlet', 'outlet_right', 'outlet_left']) {
        for (const field of ['speed', 'pressure']) {
          const png = readFileSync(file(`case${id}/${run.rate}-${port}-${field}.png`))
          assert.equal(png.subarray(1, 4).toString(), 'PNG')
        }
      }
    }
  }
  const case02 = read('case02/flow-6.json')
  const audit = read('case02/trajectory-audit.json')
  assert.ok(audit.terminations.outlet_right > 0 && audit.terminations.outlet_left > 0)
  assert.equal(case02.tracks.length, audit.rendered)
  assert.equal(case02.samples.length, 5500)
  assert.ok(case02.samples.every(row => row.length === 5 && row.every(Number.isFinite)))
})

test('final exhibit package keeps the external screen separate from verified Case 03 runs', () => {
  const file = (name) => buildAsset('assets/research/' + name)
  const evidence = JSON.parse(readFileSync(file('evidence.json'), 'utf8'))
  assert.equal(typeof evidence.benchmark_openfoam_screen, 'boolean')
  assert.ok(Math.abs(evidence.baseline_6_l_min.flow - 6) < 1e-6)
  assert.ok(evidence.phase_17_cases['Right outlet +0.050 Pa'].right_pct < evidence.baseline_6_l_min.right_pct)
  for (const name of ['science-fair-poster.pdf', 'exhibition-presentation.pdf']) {
    assert.equal(readFileSync(file(name)).subarray(0, 5).toString(), '%PDF-')
  }
  const report = readFileSync(file('research-report.md'), 'utf8')
  assert.match(report, /Numerical verification/)
  assert.match(report, /External numerical benchmarking/)
  assert.match(report, /Physical validation/)
})

test('Case 03 exhibit ships recorded field samples, traces and checksummed study assets', () => {
  const file = (name) => buildAsset('assets/case03/' + name)
  const read = (name) => JSON.parse(readFileSync(file(name), 'utf8'))
  const manifest = read('manifest.json')
  for (const [name, sha] of Object.entries(manifest)) {
    assert.equal(createHash('sha256').update(readFileSync(file(name))).digest('hex'), sha)
  }
  const study = read('study.json')
  assert.deepEqual(study.meshes.map(mesh => mesh.cells), [23250, 66218, 139858])
  assert.deepEqual(study.flows.map(flow => flow.rate), [3, 6, 9])
  const geometry = read('geometry.json')
  assert.ok(geometry.indices.length > 60000)
  assert.ok(geometry.indices.every(index => index >= 0 && index < geometry.positions.length / 3))
  assert.ok(geometry.markers.outlet_right[0] > geometry.markers.outlet_left[0])
  for (const flow of study.flows) {
    assert.ok(flow.accepted)
    assert.ok(Math.abs(flow.inlet_l_min - flow.right_l_min - flow.left_l_min) < 1e-6)
    assert.ok(Math.abs(flow.rate - flow.inlet_l_min) < 1e-6)
    const { samples, tracks } = read('flow-' + flow.rate + '.json')
    assert.equal(samples.length, 5500)
    assert.ok(samples.every(sample => sample.length === 5 && sample.every(Number.isFinite)))
    assert.ok(tracks.length >= 100)
    assert.ok(tracks.every(track => track[0][0] === 0 && track.every(
      (point, index) => point.length === 5 && point.every(Number.isFinite) &&
        (index === 0 || point[0] > track[index - 1][0]))))
  }
})

test('recorded datasets have finite, non-interpolated samples and local reports', () => {
  const all = [...experiments, splitExperiment, residualExperiment]
  assert.equal(new Set(all.map(set => set.id)).size, all.length)
  for (const set of all) {
    assert.equal(set.status, 'verified')
    assert.ok(existsSync(buildAsset(source(set.phase))))
    assert.ok(set.axis && set.caveat && set.description)
    for (const metric of set.metrics) {
      assert.ok(metric.unit && metric.label)
      assert.ok(set.samples.every(sample => Number.isFinite(sample.values[metric.id])))
    }
  }
  assert.equal(findings.eccentric.status, 'unsuccessful')
  assert.equal(findings.pilot.status, 'unsuccessful')
  assert.equal(pipeline.length, 9)
  assert.equal(workflowEvidence.length, pipeline.length)
})

test('benchmark, controlled pair and proximal values agree with reference reports', () => {
  assert.ok(Math.abs(benchmarkError - 0.53014272559853) < 1e-8)
  const paired = experiments.find(set => set.id === 'paired')
  assert.deepEqual(paired.samples.map(sample => sample.values.pressure), [0.051137711, 0.36110281])
  assert.deepEqual(paired.samples.map(sample => sample.values.throat), [0.50170336, 1.0034067])
  assert.ok(Math.abs(proximal.right + proximal.left - 100) < 1e-8)
  assert.equal(proximal.cells, 190570)
  assert.equal(proximal.drop.toFixed(5), '0.08202')
  assert.equal(proximal.peak.toFixed(4), '0.4130')
  assert.equal(proximal.imbalance.toExponential(2), '9.81e-8')
  const verification = repositoryFile(proximal.verificationFile)
  const bundled = readFileSync(buildAsset(asset(proximal.verificationAsset)), 'utf8')
  if (existsSync(verification)) {
    assert.equal(bundled, readFileSync(verification, 'utf8'))
  }
  const raw = JSON.parse(bundled)
  assert.ok(raw.accepted)
  assert.ok(Object.values(raw.checks).every(Boolean))
  assert.equal(raw.outputs.static_pressure_drop_pa, proximal.drop)
  assert.equal(raw.outputs.peak_speed_m_s, proximal.peak)
  assert.equal(raw.outputs.resistance_pa_s_m3, proximal.resistance)
  assert.equal(raw.outputs.outlet_split_pct.outlet_right, proximal.right)
  assert.equal(raw.outputs.outlet_split_pct.outlet_left, proximal.left)
  assert.equal(raw.net_mass_imbalance_pct, proximal.imbalance)
  assert.equal(raw.iteration, proximal.iterations)
  assert.equal(Math.round(60000 * raw.patch_fluxes.inlet.inward_m3_s), proximal.flow)
  for (const sample of residualExperiment.samples) {
    assert.equal(sample.values.residual, raw.last_initial_residuals[sample.label])
    assert.ok(sample.values.residual <= proximal.residualLimit)
  }
})

test('reported chart values appear in their original source files', () => {
  for (const experiment of experiments) {
    const report = readFileSync(repositoryFile(reportFiles[experiment.phase]), 'utf8')
    const tokens = new Set(report.match(/[+-]?\d+(?:\.\d+)?(?:e[+-]?\d+)?/gi).map(Number))
    for (const sample of experiment.samples) {
      for (const [metric, value] of Object.entries(sample.values)) {
        if (metric !== 'error') assert.ok(tokens.has(value), `${experiment.id} · ${sample.label} · ${metric}: ${value}`)
      }
    }
  }
  assert.deepEqual(new Set(evidenceMatrix.map(row => row.state)), new Set(['Completed', 'Partial', 'Unsuccessful']))
})

test('CT and segmentation derivatives pair by plane and slice with matched PNG dimensions', () => {
  assert.equal(ctPlanes.length, 3)
  for (const plane of ctPlanes) {
    assert.equal(plane.slices.length, 2)
    for (const slice of plane.slices) {
      const size = kind => {
        const png = readFileSync(buildAsset(asset(ctAsset(plane.id, slice.index, kind))))
        assert.equal(png.subarray(1, 4).toString(), 'PNG')
        return [png.readUInt32BE(16), png.readUInt32BE(20)]
      }
      assert.deepEqual(size('ct'), size('mask'))
    }
  }
})

test('bundled anatomical surfaces are indexed derivatives and raw medical scans are excluded', () => {
  for (const [model, expectedTriangles] of [['full', anatomy.triangles], ['proximal', 112626]]) {
    const bytes = readFileSync(buildAsset(asset(`airway-${model}.glb`)))
    assert.equal(bytes.subarray(0, 4).toString(), 'glTF')
    const size = bytes.readUInt32LE(12)
    const gltf = JSON.parse(bytes.subarray(20, 20 + size).toString())
    assert.equal(gltf.accessors[gltf.meshes[0].primitives[0].indices].count / 3, expectedTriangles)
  }
  const files = readdirSync(buildAsset('assets'), { recursive: true })
  assert.ok(files.includes('ATTRIBUTION.txt'))
  assert.ok(files.includes('phase6-fields.png'))
  assert.deepEqual(files.filter(name => /\.(nii(\.gz)?|nrrd|dcm|stl)$/i.test(name)), [])
})
