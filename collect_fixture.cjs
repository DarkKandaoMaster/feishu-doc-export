const { readFileSync } = require('node:fs');
const { resolveObjectURL } = require('node:buffer');
const { JSDOM } = require('jsdom');
const assert = require('node:assert/strict');

async function collect(title, empty, output) {
  const dom = new JSDOM(`<title>测试 记录</title>
    <div class="bear-web-x-container">
      <div class="block docx-page-block" data-block-type="page" data-block-id="0">
        <div class="page-block-children">
          <div class="block" data-block-type="text" data-block-id="1">
            <div class="zone-container"><div class="ace-line"><span data-leaf="true">动态正文</span></div></div>
          </div>
          <table class="block" data-block-type="table" data-block-id="2">
            <tr data-index="0"><td><div class="render-unit-wrapper">甲</div></td></tr>
          </table>
        </div>
      </div>
    </div>`, { runScripts: 'outside-only', url: 'https://example.org/doc' });
  const w = dom.window;
  Object.assign(w, { URL, Blob, TextEncoder });
  w.document.title = title;
  const scroller = w.document.querySelector('.bear-web-x-container');
  if (empty) w.document.querySelector('tr').remove();
  scroller.scrollTop = 73;
  let pass = 0;
  scroller.scrollTo = (_, y) => {
    scroller.scrollTop = y;
    if (++pass === 2) {
      w.document.querySelector('[data-block-id="1"]').innerHTML =
        '<div class="bear-virtual-renderUnit-placeholder"></div>';
    }
  };
  try {
    const result = await w.eval(readFileSync('feishu-download-complete.js', 'utf8'));
    assert.equal(scroller.scrollTop, 73);
    assert.equal(result.tableCells, 1);
    assert.equal(result.blocks, 2);
    const link = w.document.querySelector('iframe').contentDocument.getElementById('download');
    assert.ok(!/^(con|nul|aux|prn)?\.html$/i.test(link.download));
    assert.ok(Buffer.byteLength(link.download) <= 255);
    if (output) {
      assert.equal(link.download, '测试 记录.html');
      process.stdout.write(await resolveObjectURL(link.href).text());
    }
  } finally {
    w.close();
  }
}

Promise.all([
  collect('测试 记录', false, true),
  assert.rejects(collect('空表', true, false), /表格.*未加载/),
  collect('CON', false, false),
  collect('中文'.repeat(80), false, false),
  collect('?:<>', false, false),
]).catch(error => { console.error(error); process.exitCode = 1; });
