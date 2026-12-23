// The first 16 KiB describe the files in a single, atomically replaced R2 object.
const headerSize=16384;
const releaseKey='dentaneer/public-v1';
const types={html:'text/html; charset=utf-8',css:'text/css; charset=utf-8',js:'application/javascript; charset=utf-8',
  xml:'application/xml; charset=utf-8',txt:'text/plain; charset=utf-8',jpg:'image/jpeg',jpeg:'image/jpeg',
  png:'image/png',svg:'image/svg+xml',ico:'image/x-icon',webp:'image/webp',avif:'image/avif',woff2:'font/woff2'};

function validateRelease(data){
  const header=JSON.parse(new TextDecoder().decode(data.slice(0,headerSize)));
  if(!/^[a-f0-9]{40}$/.test(header.revision))throw Error('revision');
  let next=headerSize;
  for(const [path,[offset,length,mime]] of Object.entries(header.files)){
    const ext=path.split('.').pop();
    if(!/^\/(?:[A-Za-z0-9_-]+\/)*[A-Za-z0-9_-][A-Za-z0-9_.-]*$/.test(path) ||
       path.startsWith('/_') || !Object.hasOwn(types,ext) ||
       (mime!==undefined && mime!=='image/png') ||
       offset!==next || !Number.isSafeInteger(length) || length<1)throw Error('entry');
    next+=length;
  }
  if(next!==data.byteLength || !['/index.html','/404.html','/styles.css','/app.js'].every(p=>header.files[p]))throw Error('incomplete');
  const [offset,length]=header.files['/index.html'];
  if(/article-dialog|noindex,nofollow|preview-bar/.test(new TextDecoder().decode(data.slice(offset,offset+length))))throw Error('preview');
  return header.revision;
}

async function publish(request,env){
  const token=request.headers.get('X-Dentaneer-Key');
  if(!token || !env?.DENTANEER_DEPLOY_SHA256 || new URL(request.url).protocol!=='https:')return new Response(null,{status:403});
  const digest=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(token));
  const hex=Array.from(new Uint8Array(digest),n=>n.toString(16).padStart(2,'0')).join('');
  if(hex!==env.DENTANEER_DEPLOY_SHA256)return new Response(null,{status:403});
  if(!env.BUCKET)return new Response('Storage unavailable',{status:503});
  const data=await request.arrayBuffer();
  if(data.byteLength>24*1024*1024)return new Response(null,{status:413});
  let revision;
  try{revision=validateRelease(data)}catch{return new Response('Invalid release',{status:400})}
  await env.BUCKET.put(releaseKey,data);
  return Response.json({revision},{headers:{'Cache-Control':'no-store'}});
}

async function readRelease(bucket,key,head,common){
  for(let attempt=0;attempt<3;attempt++){
    const index=await bucket.get(releaseKey,{range:{offset:0,length:headerSize}});
    if(!index)return null;
    const {revision,files}=JSON.parse(await index.text());
    const found=Object.hasOwn(files,key);
    const path=found?key:'/404.html';
    const [offset,length,mime]=files[path];
    const headers={...common,'Content-Type':mime||types[path.split('.').pop()],'Content-Length':String(length),
      'X-Dentaneer-Revision':revision,'Cache-Control':'no-cache'};
    if(!found)headers['X-Robots-Tag']='noindex, follow';
    const init={status:found?200:404,headers};
    if(head)return new Response(null,init);
    const file=await bucket.get(releaseKey,{range:{offset,length},onlyIf:{etagMatches:index.etag}});
    if(file?.body)return new Response(file.body,init);
  }
  return new Response('Retry shortly',{status:503,headers:{'Retry-After':'2'}});
}

export function createHandler(files) {
  const redirects={'/home':'/','/home/':'/','/สาระนาร':'/articles/','/สาระนาร/':'/articles/','/articles':'/articles/'};
  const common={'X-Content-Type-Options':'nosniff','Referrer-Policy':'strict-origin-when-cross-origin','Permissions-Policy':'camera=(), microphone=(), geolocation=()'};
  return {async fetch(request,env){
    if(request.method==='POST' && new URL(request.url).pathname==='/_deploy')return publish(request,env);
    if(!['GET','HEAD'].includes(request.method))return new Response('Method not allowed',{status:405,headers:{...common,Allow:'GET, HEAD'}});
    const url=new URL(request.url);
    if(url.protocol==='http:'){url.protocol='https:';return new Response(null,{status:301,headers:{...common,Location:url.href}})}
    let path;
    try{path=decodeURIComponent(url.pathname)}catch{return new Response('Bad request',{status:400,headers:common})}
    if(Object.hasOwn(redirects,path)){const target=new URL(redirects[path],url);target.search=url.search;return new Response(null,{status:301,headers:{...common,Location:target.href}})}
    const key=path.endsWith('/')?path+'index.html':path;
    if(env?.BUCKET){
      try{
        const live=await readRelease(env.BUCKET,key,request.method==='HEAD',common);
        if(live)return live;
      }catch(error){console.error('Public release read failed',error.name)}
    }
    const asset=files[key];
    const selected=asset||files['/404.html'];
    if(!selected)return new Response('Not found',{status:404,headers:common});
    const headers={...common,'Content-Type':selected.type,'Content-Length':String(selected.size),'Cache-Control':asset&&key.startsWith('/assets/')?'public, max-age=3600':'no-cache'};
    if(!asset)headers['X-Robots-Tag']='noindex, follow';
    const body=request.method==='HEAD'?null:Uint8Array.from(atob(selected.body),c=>c.charCodeAt(0));
    return new Response(body,{status:asset?200:404,headers});
  }};
}
