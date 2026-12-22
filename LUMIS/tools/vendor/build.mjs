// node tools/vendor/build.mjs  ->  vendor/motion.min.js
import { build } from 'esbuild';
for (const name of ['motion']) {
  await build({ entryPoints: [`tools/vendor/${name}.js`], bundle: true, format: 'esm', minify: true, target: 'es2022',
    outfile: `vendor/${name}.min.js`, legalComments: 'eof', logLevel: 'warning' });
}
