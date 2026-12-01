/* Portable, open-source export of the editable slide shapes, labels and screenshots. */
const fs = require('node:fs');
const path = require('node:path');
const pptxgen = require('pptxgenjs');
const root = path.resolve(__dirname, '..');
const dest = path.resolve(process.argv[2] || path.join(root, 'files', 'Centerland_Presentation.pptx'));
const pages = JSON.parse(fs.readFileSync(path.join(root, 'outputs', 'slide_scene.json'), 'utf8'));
const pptx = new pptxgen();
pptx.layout = 'LAYOUT_WIDE';
pptx.author = 'Bartley & Associates | Centerland case analysis';
pptx.subject = 'Five-year civilian investment and financial strategy';
pptx.title = 'Centerland’s five-year defence budget';
const colour = hex => hex.replace('#', '');
const inch = points => points / 72;

for (const [index, page] of pages.entries()) {
  const slide = pptx.addSlide();
  slide.background = { color: colour(page[0].fill) };
  for (const item of page.slice(1)) {
    const c = colour(item.fill || '#FFFFFF');
    if (item.kind === 'text') {
      slide.addText(item.text, {
        x: inch(item.x), y: inch(item.y - item.size * 1.025),
        w: inch(Math.max(item.w * 1.06 + 5, 15)), h: inch(item.size * 1.38),
        fontFace: item.face === 'Times-Roman' ? 'Times New Roman' : item.face === 'Courier' ? 'Courier New' : 'DejaVu Sans',
        fontSize: item.size, color: c, bold: item.face === 'Bold', italic: item.face === 'Italic',
        margin: 0, valign: 'top', align: 'left', wrap: false,
      });
    } else if (item.kind === 'rect') {
      slide.addShape(pptx.ShapeType.rect, {
        x: inch(item.x), y: inch(item.y), w: inch(item.w), h: inch(item.h),
        rectRadius: 0, line: { transparency: 100 }, fill: { color: c },
      });
    } else if (item.kind === 'line') {
      const dx = item.x2 - item.x;
      const dy = item.y2 - item.y;
      slide.addShape(pptx.ShapeType.line, {
        x: inch(Math.min(item.x, item.x2)), y: inch(Math.min(item.y, item.y2)),
        w: inch(Math.abs(dx)), h: inch(Math.abs(dy)),
        flipV: dy * dx < 0, line: { color: c, width: item.lw },
      });
    } else if (item.kind === 'image') {
      slide.addImage({path: path.join(root,item.path),x:inch(item.x),y:inch(item.y),w:inch(item.w),h:inch(item.h),altText:'Decision-support dashboard scenario'});
    } else {
      throw new Error('Unknown slide element ' + item.kind);
    }
  }
}
fs.mkdirSync(path.dirname(dest), { recursive: true });
pptx.writeFile({ fileName: dest }).then(() => console.log('Created ' + dest)).catch(error => {
  console.error(error);
  process.exitCode = 1;
});
