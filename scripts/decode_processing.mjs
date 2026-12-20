#!/usr/bin/env node
// SPDX-License-Identifier: Apache-2.0
// Independent file reader: does not import the website's processing function.
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';

const options = {};
for (let i = 2; i < process.argv.length; i += 2) {
  const key = process.argv[i];
  assert.ok(['--inputs', '--exported', '--output'].includes(key) && process.argv[i + 1] && !options[key],
    'Use --inputs DIR --exported DIR --output NEW_DIR');
  options[key] = path.resolve(process.argv[i + 1]);
}
assert.equal(Object.keys(options).length, 3, 'Use --inputs DIR --exported DIR --output NEW_DIR');
const packageFile = process.env.XDREALITY_DECODER_PACKAGE || fileURLToPath(new URL('../package.json', import.meta.url));
const require = createRequire(path.resolve(packageFile));
const {GLTFLoader} = await import(pathToFileURL(require.resolve('three/addons/loaders/GLTFLoader.js')).href);
const {MeshoptDecoder} = await import(pathToFileURL(require.resolve('meshoptimizer')).href);
const sha = body => createHash('sha256').update(body).digest('hex');
const inputs = JSON.parse(await fs.readFile(path.join(options['--inputs'], 'manifest.json')));
await fs.mkdir(options['--output'], {recursive: false});
const files = [];
for (const item of inputs.cases) {
  await fs.mkdir(path.join(options['--output'], 'decoded', item.id), {recursive: true});
  for (const [kind, root, filename] of [
    ['source', options['--inputs'], 'source.glb'],
    ['simplified', options['--exported'], 'simplified.glb'],
    ['compressed', options['--exported'], 'compressed.glb'],
  ]) {
    const raw = await fs.readFile(path.join(root, item.id, filename));
    const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
      .parseAsync(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength), '');
    gltf.scene.updateMatrixWorld(true);
    const triangles = [];
    gltf.scene.traverse(object => {
      if (!object.isMesh) return;
      const position = object.geometry.getAttribute('position');
      const index = object.geometry.index;
      const matrix = object.matrixWorld.elements;
      for (let n = 0; n < (index ? index.count : position.count); n++) {
        const i = index ? index.getX(n) : n;
        const x = position.getX(i), y = position.getY(i), z = position.getZ(i);
        triangles.push([
          matrix[0] * x + matrix[4] * y + matrix[8] * z + matrix[12],
          matrix[1] * x + matrix[5] * y + matrix[9] * z + matrix[13],
          matrix[2] * x + matrix[6] * y + matrix[10] * z + matrix[14],
        ]);
      }
    });
    assert.ok(triangles.length > 0 && triangles.length % 3 === 0);
    assert.ok(triangles.every(point => point.every(Number.isFinite)));
    const source = item.id + '/' + filename;
    const body = JSON.stringify({source, sourceSHA256: sha(raw),
      decoder: 'Three.js GLTFLoader with MeshoptDecoder, scene world transforms applied',
      unit: 'm', upAxis: 'Y', triangles});
    const file = 'decoded/' + item.id + '/' + kind + '.json';
    await fs.writeFile(path.join(options['--output'], file), body, {flag: 'wx'});
    files.push({case: item.id, kind, source, sourceSHA256: sha(raw), file,
      sha256: sha(Buffer.from(body)), triangles: triangles.length / 3});
  }
}
await fs.writeFile(path.join(options['--output'], 'DECODE_VERIFIED.json'), JSON.stringify({
  ok: true, at: new Date().toISOString(), independentOfToolProcessor: true,
  noToolProcessingFunctionImported: true, files,
}, null, 2) + '\n', {flag: 'wx'});
console.log(JSON.stringify({ok: true, decoded: files.length}));
