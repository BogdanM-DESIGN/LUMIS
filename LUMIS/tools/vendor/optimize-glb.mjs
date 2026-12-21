// node tools/vendor/optimize-glb.mjs in.glb out.glb  ->  welded, quantized, Meshopt-compressed glTF.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, weld, quantize, meshopt, prune } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';

const [, , input, output] = process.argv;
await MeshoptEncoder.ready;
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({
  'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder
});
const doc = await io.read(input);
await doc.transform(dedup(), weld(), prune({ keepAttributes: true, keepLeaves: true }), quantize({ quantizeTexcoord: 14, quantizePosition: 14 }),
  meshopt({ encoder: MeshoptEncoder, level: 'high' }));
await io.write(output, doc);
