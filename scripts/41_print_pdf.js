// Print report/pilsen_ten_years_on.html to PDF (Letter, no margins) with the preinstalled Playwright Chromium.
const path = require('path');
const { chromium } = require('playwright');
(async () => {
  const root = path.resolve(__dirname, '..');
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto('file://' + path.join(root, 'report/pilsen_ten_years_on.html'), { waitUntil: 'networkidle' });
  await page.evaluate(() => document.fonts.ready);
  // overflow check: report any element extending below its page's folio area
  const issues = await page.evaluate(() => {
    const out = [];
    document.querySelectorAll('.page').forEach((pg, i) => {
      const limit = pg.getBoundingClientRect().bottom - 0.62 * 96;
      let max = 0;
      pg.querySelectorAll(':scope > *:not(.folio), :scope figure, :scope table, :scope p').forEach(el => {
        const b = el.getBoundingClientRect().bottom; if (b > max) max = b;
      });
      if (max > limit) out.push(`page ${i + 1}: overflow ${(max - limit).toFixed(0)}px`);
    });
    return out;
  });
  console.log(issues.length ? issues.join('\n') : 'no overflow');
  await page.pdf({ path: path.join(root, 'report/Pilsen_Ten_Years_On_2026.pdf'), width: '8.5in', height: '11in',
                   printBackground: true, preferCSSPageSize: true });
  await browser.close();
})();
