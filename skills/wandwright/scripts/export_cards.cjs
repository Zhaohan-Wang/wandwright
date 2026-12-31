#!/usr/bin/env node
'use strict';

// Export from the offline gallery itself so CLI and browser use the same art.
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');

async function exportCards(input, folder, locale = 'zh', ...extra) {
  if (!input || !folder || extra.length || !['zh', 'en'].includes(locale)) {
    throw Error('Usage: node export_cards.cjs wand.html cards [zh|en]');
  }
  if (!fs.statSync(input).isFile()) throw Error('Expected a local gallery HTML file.');
  const files = ['01.png', '02.png', '03.png'].map(name => path.join(folder, name));
  if (files.some(file => fs.existsSync(file))) throw Error('Choose an output directory without existing 01.png, 02.png or 03.png.');

  const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
  const browser = await chromium.launch({ headless: true, args: ['--disable-background-networking', '--disable-sync'] });
  const images = [];
  try {
    const context = await browser.newContext({
      offline: true, acceptDownloads: true, reducedMotion: 'reduce',
      viewport: { width: 390, height: 844 }
    });
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', err => errors.push(err.message));
    await page.goto(pathToFileURL(path.resolve(input)).href);
    if (await page.evaluate(() => document.documentElement.lang.split('-')[0]) !== locale) {
      await page.locator('#language').click();
    }
    await page.waitForSelector('html:lang(' + locale + ')');
    await page.evaluate(() => document.fonts.ready);
    await page.locator('#album').click();
    for (let i = 0; i < files.length; ++i) {
      if (i) await page.locator('[data-slide="1"]').click();
      const save = page.locator('#photoSave[href^="blob:"]');
      await save.waitFor();
      await page.locator('#poster').evaluate(image => image.decode());
      const [download] = await Promise.all([page.waitForEvent('download'), save.click()]);
      const png = fs.readFileSync(await download.path());
      if (png.length < 33 || png.toString('hex', 0, 8) !== '89504e470d0a1a0a' ||
          png.readUInt32BE(16) !== 1440 || png.readUInt32BE(20) !== 1920) {
        throw Error('Expected a 1440 × 1920 PNG for card ' + (i + 1));
      }
      if (images.some(previous => previous.equals(png))) throw Error('Duplicate card ' + (i + 1));
      images.push(png);
    }
    if (errors.length) throw Error(errors.join('\n'));
  } finally {
    await browser.close();
  }
  fs.mkdirSync(folder, { recursive: true });
  files.forEach((file, i) => fs.writeFileSync(file, images[i], { flag: 'wx' }));
  console.log(files.join('\n'));
}

exportCards(...process.argv.slice(2)).catch(error => {
  console.error(error.message);
  process.exitCode = 1;
});
