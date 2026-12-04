// Renders every <div class="s" id="..."> in templates/*.html to build/raw/<id>.png (transparent, 1800x1800).
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const root = path.resolve(__dirname, '..'), out = path.join(root, 'build/raw');
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch(); const p = await b.newPage({ deviceScaleFactor: 2 });
  for (const f of fs.readdirSync(path.join(root, 'templates')).filter(f => f.endsWith('.html'))) {
    await p.goto('file://' + path.join(root, 'templates', f));
    await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(800);
    for (const id of await p.$$eval('div.s[id]', ds => ds.map(d => d.id))) {
      await p.locator('#' + id).screenshot({ path: path.join(out, id + '.png'), omitBackground: true });
      console.log('rendered', id);
    }
  }
  await b.close();
})();
