import test from 'node:test';
import assert from 'node:assert/strict';
import {createHandler} from '../worker/router.mjs';

const file=(text,type='text/html; charset=utf-8')=>({body:Buffer.from(text).toString('base64'),type,size:Buffer.byteLength(text)});
const handler=createHandler({'/index.html':file('เดนทาเนียร์'),'/404.html':file('ไม่พบหน้า'),'/articles/index.html':file('บทความกำลังปรับปรุง'),'/assets/test.png':file('image','image/png')});
test('legacy home redirects preserve query strings',async()=>{for(const path of ['/home','/home/']){const r=await handler.fetch(new Request('https://www.dentaneerclinic.com'+path+'?utm_source=test'));assert.equal(r.status,301);assert.equal(r.headers.get('Location'),'https://www.dentaneerclinic.com/?utm_source=test')}});
test('legacy Thai article redirects to the available landing page',async()=>{const r=await handler.fetch(new Request('https://www.dentaneerclinic.com/สาระนาร'));assert.equal(r.status,301);assert.equal(r.headers.get('Location'),'https://www.dentaneerclinic.com/articles/')});
test('known files serve with correct headers; HEAD has no body',async()=>{const r=await handler.fetch(new Request('https://www.dentaneerclinic.com/'));assert.equal(r.status,200);assert.equal(await r.text(),'เดนทาเนียร์');assert.equal(r.headers.get('X-Content-Type-Options'),'nosniff');const head=await handler.fetch(new Request('https://www.dentaneerclinic.com/',{method:'HEAD'}));assert.equal(await head.text(),'');assert.equal(head.headers.get('Content-Length'),String(Buffer.byteLength('เดนทาเนียร์')))});
test('unknown and excluded medical pages are genuine 404 responses',async()=>{for(const path of ['/missing','/services/orthodontics/']){const r=await handler.fetch(new Request('https://www.dentaneerclinic.com'+path));assert.equal(r.status,404);assert.equal(await r.text(),'ไม่พบหน้า')}});
test('HTTP is redirected to HTTPS and writes are rejected',async()=>{const r=await handler.fetch(new Request('http://www.dentaneerclinic.com/?x=1'));assert.equal(r.headers.get('Location'),'https://www.dentaneerclinic.com/?x=1');assert.equal((await handler.fetch(new Request('https://www.dentaneerclinic.com/',{method:'POST'}))).status,405)});
