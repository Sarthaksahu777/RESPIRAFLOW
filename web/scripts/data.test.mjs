import assert from 'node:assert/strict'
import { existsSync, readFileSync, readdirSync } from 'node:fs'
import { test } from 'node:test'
import { asset, anatomy, benchmarkError, experiments, findings, pipeline, proximal, source, splitExperiment } from '../src/data/projectData.ts'

const repositoryFile = (path) => new URL(`../../${path}`, import.meta.url)
const buildAsset = (path) => new URL(`../public/${path}`, import.meta.url)

test('recorded datasets have finite, non-interpolated samples and local reports', () => {
  const all = [...experiments, splitExperiment]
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
  const verification = repositoryFile('results/phase6-proximal-corrected/verification.json')
  if (existsSync(verification)) {
    const raw = JSON.parse(readFileSync(verification, 'utf8'))
    assert.ok(raw.accepted)
    assert.equal(raw.outputs.static_pressure_drop_pa, proximal.drop)
    assert.equal(raw.outputs.peak_speed_m_s, proximal.peak)
    assert.equal(raw.outputs.resistance_pa_s_m3, proximal.resistance)
    assert.equal(raw.net_mass_imbalance_pct, proximal.imbalance)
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
