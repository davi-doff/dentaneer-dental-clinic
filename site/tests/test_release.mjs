import test from 'node:test';
import assert from 'node:assert/strict';
import {createHandler} from '../worker/router.mjs';

const base='https://www.dentaneerclinic.com';
const key='test-only';
const digest=Buffer.from(await crypto.subtle.digest('SHA-256', Buffer.from(key))).toString('hex');
const sha='a'.repeat(40);

function pack(revision, home='live', extra={}) {
  const files={};
  const chunks=[Buffer.alloc(16384,32)];
  let offset=16384;
  for(const [path,text] of Object.entries({'/index.html':home,'/404.html':'missing','/styles.css':'css','/app.js':'js','/assets/test.jpg':'img',...extra})) {
    const data=Buffer.from(text);
    files[path]=[offset,data.length];
    chunks.push(data);
    offset+=data.length;
  }
  chunks[0].write(JSON.stringify({revision,files}));
  return Buffer.concat(chunks);
}

function fixture() {
  let current,version=0;
  const bucket={
    async get(name,{range,onlyIf}){
      if(!current)return null;
      if(onlyIf && onlyIf.etagMatches!==String(version))return {etag:String(version)};
      const data=current.subarray(range.offset,range.offset+range.length);
      return {etag:String(version),body:data,text:async()=>data.toString()};
    },
    async put(name,data){current=Buffer.from(data);version++}
  };
  const env={BUCKET:bucket,DENTANEER_DEPLOY_SHA256:digest};
  const handler=createHandler({'/index.html':{size:3,type:'text/html',body:btoa('old')}});
  const get=(path,opts)=>handler.fetch(new Request(base+path,opts),env);
  const publish=(body,token=key)=>get('/_deploy',{method:'POST',body,headers:{'X-Dentaneer-Key':token}});
  return {get,publish,bucket};
}

test('only authenticated, complete releases can replace the live site',async()=>{
  const {get,publish}=fixture();
  assert.equal((await publish(pack(sha),'wrong')).status,403);
  assert.equal(await (await get('/')).text(),'old');
  assert.equal((await publish(pack(sha))).status,200);
  assert.equal((await publish(pack(sha).subarray(0,-1))).status,400);
  assert.equal((await publish(pack(sha,'bad',{'/.env':'private'}))).status,400);
  const home=await get('/');
  assert.equal(home.headers.get('X-Dentaneer-Revision'),sha);
  assert.equal(await home.text(),'live');
  assert.equal((await get('/_deploy')).status,404);
  assert.equal((await get('/services/test/')).status,404);
  assert.equal((await get('/home')).status,301);
  assert.equal((await get('/assets/test.jpg',{method:'HEAD'})).body,null);
  assert.equal(await (await get('/assets/test.jpg')).text(),'img');
});

test('a concurrent switch never mixes index offsets from different releases',async()=>{
  const {get,publish,bucket}=fixture();
  await publish(pack(sha));
  const read=bucket.get.bind(bucket);
  let changed=false;
  bucket.get=async(name,opts)=>{
    if(opts.onlyIf && !changed){changed=true;await publish(pack('b'.repeat(40),'updated homepage'))}
    return read(name,opts);
  };
  assert.equal(await (await get('/')).text(),'updated homepage');
});
