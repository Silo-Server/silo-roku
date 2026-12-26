const assert = require('node:assert/strict');
const { test } = require('node:test');
const JSZip = require('jszip');
const { compress, entriesOf } = require('./compress-package.js');

const FILES = [['manifest', 'title=Silo\n'], ['source/main.brs', 'x = 1\n'.repeat(500)], ['images/a.png', 'not deflated '.repeat(50)]];

function zipOf(files, date) {
    const zip = new JSZip();
    for (const [name, content] of files) zip.file(name, content, { date });
    return zip.generateAsync({ type: 'nodebuffer', compression: 'DEFLATE', compressionOptions: { level: 1 } });
}

test('keeps every file and folder with its content', async () => {
    const before = await zipOf(FILES, new Date());
    const after = await compress(before);
    assert.deepEqual((await entriesOf(after)).map(([name]) => name), ['images/', 'images/a.png', 'manifest', 'source/', 'source/main.brs']);
    assert.deepEqual(await entriesOf(after), await entriesOf(before));
    assert.ok(after.includes('not deflated not deflated'), 'images stay stored');
});

test('gives the same bytes whatever the order and dates of the files', async () => {
    const one = await compress(await zipOf(FILES, new Date(Date.UTC(2020, 1, 2))));
    const other = await compress(await zipOf([...FILES].reverse(), new Date(Date.UTC(2026, 11, 23))));
    assert.ok(one.equals(other));
});
