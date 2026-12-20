import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { homedir } from 'node:os';
import { pipeline } from 'node:stream/promises';
import { Transform } from 'node:stream';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../dist-commercial');
const port = 5176;
const key = fs.readFileSync(path.join(homedir(), '.config/unicron/rag.key'), 'utf8').trim();
if (!key || /[\r\n]/.test(key)) throw new Error('Missing or invalid RAG API key');
const allowedHosts = new Set(['127.0.0.1:5176', 'localhost:5176']);
const typed = {'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8',
  '.css':'text/css; charset=utf-8','.svg':'image/svg+xml','.png':'image/png',
  '.webp':'image/webp','.jpg':'image/jpeg','.ico':'image/x-icon','.woff2':'font/woff2',
  '.woff':'font/woff','.json':'application/json'};
const routes = [
  ['GET', /^\/api\/rag\/(?:status|intelligence\/status|documents|conversations)$/],
  ['POST', /^\/api\/rag\/(?:upload|search|ask|ask\/stream|conversations|voice\/speak|voice\/transcribe)$/],
  ['DELETE', /^\/api\/rag\/documents\/[a-f0-9]{64}$/],
  ['GET', /^\/api\/rag\/conversations\/[a-f0-9-]{36}$/],
  ['DELETE', /^\/api\/rag\/conversations\/[a-f0-9-]{36}$/],
  ['GET', /^\/api\/rag\/analytics\/[a-f0-9]{64}(?:\/report)?$/],
  ['POST', /^\/api\/rag\/analytics\/[a-f0-9]{64}\/interpret$/],
];
const entry = ['commercial.html','index.html'].find(f => fs.existsSync(path.join(root,f)));
if (!entry) throw new Error('Commercial build missing');
let active = 0;

function headers(res) {
  res.setHeader('X-Content-Type-Options','nosniff');
  res.setHeader('Referrer-Policy','no-referrer');
  res.setHeader('X-Frame-Options','DENY');
  res.setHeader('Cross-Origin-Resource-Policy','same-origin');
  res.setHeader('Permissions-Policy','microphone=(self), camera=(), geolocation=()');
  res.setHeader('Content-Security-Policy',
    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; media-src 'self' blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'");
}
function error(res, code, message) {
  if (res.headersSent) { res.destroy(); return; }
  res.writeHead(code, {'Content-Type':'application/json','Cache-Control':'no-store'});
  res.end(JSON.stringify({detail:message}));
}
const server = http.createServer(async (req,res) => {
  headers(res);
  const host = req.headers.host;
  if (!allowedHosts.has(host)) return error(res,403,'Invalid local host');
  const origin = req.headers.origin;
  if ((origin && origin !== 'http://' + host) ||
      ['cross-site','same-site'].includes(req.headers['sec-fetch-site'])) {
    return error(res,403,'Cross-origin request denied');
  }
  let url;
  try { url = new URL(req.url, 'http://' + host); } catch { return error(res,400,'Invalid URL'); }
  if (url.host !== host || url.protocol !== 'http:') return error(res,400,'Invalid URL');
  if (url.pathname.startsWith('/api/')) {
    if (url.search || !routes.some(([method,pattern]) => method===req.method && pattern.test(url.pathname)))
      return error(res,404,'Unknown API route');
    const multipart = /^(?:\/api\/rag\/upload|\/api\/rag\/voice\/transcribe)$/.test(url.pathname);
    const limit = multipart ? (url.pathname.endsWith('/transcribe') ? 26 : 51)*1024*1024 : 128*1024;
    const type = req.headers['content-type'] || '';
    const noBodyAllowed = req.method==='GET'||req.method==='DELETE'||url.pathname.endsWith('/interpret');
    if (!noBodyAllowed && !(multipart ? /^multipart\/form-data;\s*boundary=/i : /^application\/json(?:;|$)/i).test(type))
      return error(res,415,'Unsupported request type');
    const length = req.headers['content-length'];
    if (length && (!/^\d+$/.test(length) || Number(length)>limit)) return error(res,413,'Request too large');
    if (active>=12) return error(res,429,'UNICRON is busy; retry shortly');
    active++;
    let closed=false, upstream;
    const done=()=> { if (!closed) {closed=true; active--;} };
    res.once('finish',done);
    res.once('close',()=> { done(); if (!res.writableEnded) upstream?.destroy(); });
    const outbound = {'Authorization':'Bearer '+key,
      'Host':'127.0.0.1:42517','Accept':req.headers.accept||'*/*'};
    if(type) outbound['Content-Type']=type;
    if(length) outbound['Content-Length']=length;
    upstream=http.request({host:'127.0.0.1',port:42517,path:url.pathname,method:req.method,headers:outbound}, response=>{
      res.statusCode=response.statusCode||502;
      res.setHeader('Cache-Control','no-store');
      for (const name of ['content-type','content-length','x-accel-buffering']) {
        if(response.headers[name]) res.setHeader(name,response.headers[name]);
      }
      response.on('error',()=>res.destroy());
      response.pipe(res);
    });
    const deadline=setTimeout(()=>{upstream.destroy(); error(res,504,'Request deadline exceeded');}, 300000);
    res.once('close',()=>clearTimeout(deadline));
    upstream.on('error',()=>error(res,502,'Local intelligence service unavailable'));
    req.on('aborted',()=>upstream.destroy());
    let total=0;
    const bounded=new Transform({transform(chunk,enc,cb){
      total+=chunk.length;
      if(total>limit){const e=new Error('Request too large');e.code='LIMIT';cb(e);}
      else cb(null,chunk);
    }});
    // pipeline would destroy the incoming socket before a 413 can be delivered.
    bounded.on('error',()=>{error(res,413,'Request too large');req.unpipe(bounded);upstream.destroy();req.resume();});
    req.pipe(bounded).pipe(upstream);
    return;
  }
  if (!['GET','HEAD'].includes(req.method)) return error(res,405,'Method not allowed');
  let relative;
  try {relative=decodeURIComponent(url.pathname);} catch {return error(res,400,'Invalid path');}
  if (relative==='/'||relative==='/commercial.html'||relative==='/index.html') relative='/'+entry;
  else if(!/^\/(?:assets\/[a-zA-Z0-9_.-]+|mark\.svg|favicon\.ico)$/.test(relative))
    return error(res,404,'Not found');
  const file=path.resolve(root,'.'+relative);
  if (!file.startsWith(root+path.sep)) return error(res,403,'Invalid path');
  try {
    const real=fs.realpathSync(file);
    if (!real.startsWith(root+path.sep)||!fs.statSync(real).isFile()) return error(res,404,'Not found');
    res.setHeader('Content-Type',typed[path.extname(real)]||'application/octet-stream');
    res.setHeader('Cache-Control',relative.startsWith('/assets/')?'public, max-age=31536000, immutable':'no-store');
    res.setHeader('Content-Length',fs.statSync(real).size);
    if(req.method==='HEAD') return res.end();
    await pipeline(fs.createReadStream(real),res);
  } catch {if(!res.headersSent)error(res,404,'Not found');else res.destroy();}
});
server.requestTimeout=120000;
server.headersTimeout=15000;
server.keepAliveTimeout=5000;
server.listen(port,'127.0.0.1',()=>console.log('UNICRON production workspace: http://127.0.0.1:5176/commercial.html'));
