// Explicit HTTP routing for the public site; no external requests or write API.
export function createHandler(files) {
  const redirects={'/home':'/','/home/':'/','/สาระนาร':'/articles/','/สาระนาร/':'/articles/','/articles':'/articles/'};
  const common={'X-Content-Type-Options':'nosniff','Referrer-Policy':'strict-origin-when-cross-origin','Permissions-Policy':'camera=(), microphone=(), geolocation=()'};
  return {async fetch(request){
    if(!['GET','HEAD'].includes(request.method))return new Response('Method not allowed',{status:405,headers:{...common,Allow:'GET, HEAD'}});
    const url=new URL(request.url);
    if(url.protocol==='http:'){url.protocol='https:';return new Response(null,{status:301,headers:{...common,Location:url.href}})}
    let path;
    try{path=decodeURIComponent(url.pathname)}catch{return new Response('Bad request',{status:400,headers:common})}
    if(redirects[path]){const target=new URL(redirects[path],url);target.search=url.search;return new Response(null,{status:301,headers:{...common,Location:target.href}})}
    const key=path.endsWith('/')?path+'index.html':path;
    const asset=files[key];
    const selected=asset||files['/404.html'];
    if(!selected)return new Response('Not found',{status:404,headers:common});
    const headers={...common,'Content-Type':selected.type,'Content-Length':String(selected.size),'Cache-Control':asset&&key.startsWith('/assets/')?'public, max-age=3600':'no-cache'};
    if(!asset)headers['X-Robots-Tag']='noindex, follow';
    const body=request.method==='HEAD'?null:Uint8Array.from(atob(selected.body),c=>c.charCodeAt(0));
    return new Response(body,{status:asset?200:404,headers});
  }};
}
