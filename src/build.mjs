// 1つのHTMLにまとめる   node build.mjs <three/esbuildを入れたnode_modulesのあるフォルダー>
import {createRequire} from 'module';import fs from 'fs';import path from 'path';import zlib from 'zlib';import {createHash} from 'crypto';import {fileURLToPath} from 'url';
const here=path.dirname(fileURLToPath(import.meta.url)),root=path.join(here,'..'),dep=path.resolve(process.argv[2]||root),esbuild=createRequire(dep+'/')('esbuild');
const r=await esbuild.build({entryPoints:[here+'/main.js'],bundle:true,minify:true,format:'esm',target:'es2022',write:false,nodePaths:[dep+'/node_modules'],legalComments:'none'});
const gz=f=>zlib.gzipSync(fs.readFileSync(path.join(root,f)),{level:9}).toString('base64');let h=fs.readFileSync(here+'/template.html','utf8');
for(const [k,v] of [['NET',gz('data/network.json')],['TRIPS',gz('data/trips.bin')],['TRIPSH',gz('data/trips_holiday.bin')],['GLB',gz('web/scene.glb')],['JS',r.outputFiles[0].text.replaceAll('</script','<\\/script')]])h=h.replace(`/*${k}*/`,()=>v);
fs.writeFileSync(root+'/web/index.html',h);
// Webアプリ版：ホーム画面への追加とオフライン動作に対応
const pwa=`<link rel="manifest" href="manifest.webmanifest"><link rel="icon" href="icon-192.png"><link rel="apple-touch-icon" href="apple-touch-icon.png"><meta name="theme-color" content="#050914"><meta name="apple-mobile-web-app-title" content="東京の電車24時間"><script>if('serviceWorker'in navigator&&/^https?:/.test(location.protocol))navigator.serviceWorker.register('sw.js').catch(()=>{})</script>`;
const hw=h.replace('<!--PWA-->',()=>pwa),W=root+'/web_app',ver=createHash('sha256').update(hw).digest('hex').slice(0,10);fs.mkdirSync(W,{recursive:true});fs.writeFileSync(W+'/index.html',hw);fs.copyFileSync(here+'/manifest.webmanifest',W+'/manifest.webmanifest');fs.writeFileSync(W+'/sw.js',fs.readFileSync(here+'/sw.js','utf8').replace('__VER__',ver));console.log((h.length/1e6).toFixed(2)+'MB');
