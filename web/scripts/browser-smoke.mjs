import assert from 'node:assert/strict'
import { mkdir } from 'node:fs/promises'
import { chromium } from 'playwright-core'

const base = process.env.EXHIBIT_URL ?? 'http://127.0.0.1:4177'
const chrome = process.env.CHROME_PATH ?? (process.platform === 'win32'
  ? 'C:/Program Files/Google/Chrome/Application/chrome.exe'
  : '/usr/bin/chromium')
const screenshots = process.env.EXHIBIT_SCREENSHOTS ?? '.playwright'
const browser = await chromium.launch({
  executablePath: chrome,
  headless: true,
  args: ['--enable-webgl', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
})
const errors = []
const externalRequests = []
const timeout = 45000

async function offlineContext(options) {
  const context = await browser.newContext(options)
  await context.route('**/*', route => {
    const request = new URL(route.request().url())
    if (request.origin === new URL(base).origin || request.protocol === 'data:') return route.continue()
    externalRequests.push(request.href)
    return route.abort()
  })
  context.on('page', page => {
    page.on('pageerror', error => errors.push(error.message))
    page.on('console', entry => { if (entry.type() === 'error') errors.push(entry.text()) })
  })
  return context
}

try {
  await mkdir(screenshots, { recursive: true })
  const desktop = await offlineContext({ viewport: { width: 1440, height: 930 }, reducedMotion: 'reduce' })
  const page = await desktop.newPage()
  await page.goto(base)
  await page.getByRole('heading', { name: 'Inside the human airway.' }).waitFor()
  const hero = page.locator('.viewer--hero')
  await hero.getByText('Interactive 3D').waitFor({ timeout })
  assert.equal(await hero.locator('canvas').count(), 1)
  const heroCanvas = hero.locator('canvas')
  const firstFrame = await heroCanvas.screenshot()
  await hero.getByRole('button', { name: 'Zoom in' }).click()
  await page.waitForFunction(() => document.activeElement?.getAttribute('aria-label') === 'Zoom in')
  const zoomed = await heroCanvas.screenshot()
  assert.notDeepEqual(zoomed, firstFrame)
  const viewport = hero.getByRole('group', { name: /interactive 3D viewport/ })
  await viewport.focus()
  await page.keyboard.press('ArrowRight')
  await page.keyboard.press('Shift+ArrowUp')
  const moved = await heroCanvas.screenshot()
  assert.notDeepEqual(moved, zoomed)
  await heroCanvas.evaluate(canvas => { canvas.dataset.smokeCamera = 'original' })
  await hero.getByRole('button', { name: 'Reset camera' }).click()
  await hero.locator('canvas[data-smoke-camera="original"]').waitFor()
  assert.notDeepEqual(await heroCanvas.screenshot(), moved)
  await page.locator('.site-header .brand').focus()
  await page.screenshot({ path: `${screenshots}/desktop.png` })

  await page.getByRole('link', { name: 'Anatomy', exact: true }).click()
  const anatomy = page.locator('#anatomy')
  await anatomy.getByRole('button', { name: 'Proximal CFD domain' }).click()
  await anatomy.getByText('Interactive 3D').waitFor({ timeout })
  assert.equal(await anatomy.locator('canvas').count(), 1)
  await anatomy.getByRole('heading', { name: 'Three capped openings' }).waitFor()
  await anatomy.locator('canvas').evaluate(canvas => {
    const extension = canvas.getContext('webgl2')?.getExtension('WEBGL_lose_context')
    if (!extension) throw new Error('The browser cannot exercise WebGL context loss')
    extension.loseContext()
  })
  await anatomy.getByText('Static rendering', { exact: true }).waitFor()
  await anatomy.locator('.viewer-still').evaluate(image => image.decode())
  await page.getByRole('tab', { name: 'Controlled tests' }).click()
  await page.getByRole('button', { name: 'Narrowing length' }).click()
  await page.locator('#lab-panel .scientific-chart svg').waitFor()
  await page.getByText('Eccentric stenosis did not converge.', { exact: true }).first().waitFor()
  await page.getByRole('tab', { name: 'CT-derived CFD' }).click()
  await page.getByText('59.88%').waitFor()
  await page.locator('.field-figure img').evaluate(image => image.decode())
  await page.locator('#cfd-lab').screenshot({path: `${screenshots}/cfd-lab.png`})
  await page.getByRole('button', { name: 'Outlet flow chart' }).click()
  await page.locator('#lab-panel .scientific-chart svg').waitFor()
  await page.getByRole('button', { name: 'Pressure and velocity' }).click()
  await page.locator('.field-figure img').waitFor()
  await page.locator('#playground select').first().selectOption('flow')
  const slider = page.getByRole('slider', { name: 'Recorded case' })
  await slider.focus()
  await page.keyboard.press('End')
  assert.equal(await slider.getAttribute('aria-valuetext'), '2.35619')
  await page.getByRole('checkbox', { name: 'Compare to first record' }).check()
  await page.getByText('First record', { exact: false }).last().waitFor()
  await page.locator('#playground').getByText('Exact recorded values').click()
  await page.locator('#playground table').getByText('0.798262', {exact: true}).waitFor()
  await page.getByRole('button', { name: 'Computational meshing' }).click()
  await page.getByText('Gmsh 4.15.2', { exact: true }).waitFor()
  await page.getByRole('button', { name: 'Presentation', exact: true }).click()
  const dialog = page.getByRole('dialog')
  await dialog.getByRole('heading', { name: 'Why airway shape matters' }).waitFor()
  await page.keyboard.press('ArrowRight')
  await dialog.getByRole('heading', { name: 'Follow the airway tree' }).waitFor()
  await dialog.getByRole('button', { name: /Go to slide 7:/ }).click()
  await dialog.getByRole('heading', { name: 'Read the computed fields' }).waitFor()
  await dialog.screenshot({path: `${screenshots}/judge-mode.png`})
  await page.keyboard.press('End')
  await dialog.getByRole('button', { name: 'Finish' }).waitFor()
  await page.keyboard.press('Escape')
  await dialog.waitFor({ state: 'hidden' })
  assert.equal(await page.evaluate(() => document.activeElement?.textContent?.trim()), 'Presentation')
  await desktop.close()

  const mobile = await offlineContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, reducedMotion: 'reduce' })
  await mobile.addInitScript(() => {
    const getContext = HTMLCanvasElement.prototype.getContext
    HTMLCanvasElement.prototype.getContext = function (type, ...args) {
      if (type.startsWith('webgl')) return null
      return getContext.call(this, type, ...args)
    }
  })
  const phone = await mobile.newPage()
  await phone.goto(base)
  await phone.locator('.viewer--hero').getByText('Static rendering').waitFor()
  await phone.screenshot({path: `${screenshots}/mobile.png`})
  assert.equal(await phone.evaluate(() => document.documentElement.scrollWidth === innerWidth), true)
  await phone.getByRole('button', { name: 'Open navigation' }).click()
  await phone.getByRole('navigation').getByRole('link', { name: 'Evidence' }).click()
  await phone.getByRole('heading', { name: 'What the evidence supports.' }).waitFor()
  assert.equal(await phone.getByRole('button', { name: 'Open navigation' }).getAttribute('aria-expanded'), 'false')
  await phone.setViewportSize({ width: 320, height: 740 })
  await phone.goto(base)
  await phone.evaluate(() => document.fonts.ready)
  assert.deepEqual(await phone.evaluate(() => [innerWidth, document.documentElement.scrollWidth]), [320, 320])
  await phone.getByRole('button', { name: 'Presentation', exact: true }).click()
  await phone.getByRole('dialog').getByRole('heading', { name: 'Why airway shape matters' }).waitFor()
  await phone.keyboard.press('Escape')
  await phone.getByRole('dialog').waitFor({ state: 'hidden' })
  await mobile.close()

  assert.deepEqual(errors, [])
  assert.deepEqual(externalRequests, [])
  console.log('Production smoke test passed: local-only requests, WebGL reset and context-loss recovery, charts, 320/390 px layouts, and Judge Mode.')
} finally {
  await browser.close()
}
