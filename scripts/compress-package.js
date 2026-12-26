// Compress a built package harder. bsc zips at deflate level 2 and offers no
// other; level 9 holds the same files in about a tenth less, under the size
// budget (scripts/check-size.sh). Usage: node scripts/compress-package.js ZIP
//
// The result depends on the files alone: they are sorted and carry one fixed
// date, and jszip deflates in JavaScript, not in the host's zlib. Images stay
// stored, as bsc leaves them.
const fs = require('fs');
const { isDeepStrictEqual } = require('util');
const JSZip = require('jszip');

const DATE = new Date(Date.UTC(1980, 0, 1));
const STORED = /\.(png|jpe?g)$/i;

// Every entry of a zip in name order: [name, content], content null for a folder.
async function entriesOf(zip) {
    const loaded = await JSZip.loadAsync(zip);
    return Promise.all(Object.keys(loaded.files).sort().map(async (name) =>
        [name, loaded.files[name].dir ? null : await loaded.files[name].async('nodebuffer')]));
}

async function compress(zip) {
    const entries = await entriesOf(zip);
    const out = new JSZip();
    for (const [name, content] of entries) {
        out.file(name, content, {
            dir: content === null,
            date: DATE,
            createFolders: false,
            compression: STORED.test(name) ? 'STORE' : 'DEFLATE',
        });
    }
    const packed = await out.generateAsync({ type: 'nodebuffer', compressionOptions: { level: 9 } });
    if (!isDeepStrictEqual(await entriesOf(packed), entries)) throw new Error('the compressed package does not hold the same files');
    return packed;
}

async function main(path) {
    if (!path) throw new Error('usage: node scripts/compress-package.js ZIP');
    const before = fs.readFileSync(path);
    const after = await compress(before);
    fs.writeFileSync(path, after);
    console.log(`${path}: ${before.length} bytes compressed to ${after.length}`);
}

if (require.main === module) {
    main(process.argv[2]).catch((error) => {
        console.error(error.message);
        process.exitCode = 1;
    });
}

module.exports = { compress, entriesOf };
