// Primero internet (siempre la última versión); si no hay conexión, usa la copia guardada
const CACHE='terraqia-v1';
const LIBS=['cdn.jsdelivr.net','cdnjs.cloudflare.com'];
self.addEventListener('install',()=>self.skipWaiting());
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
self.addEventListener('fetch',e=>{
  const r=e.request,u=new URL(r.url),own=u.origin===location.origin;
  if(r.method!=='GET'||!(own||LIBS.includes(u.hostname)))return;
  e.respondWith((async()=>{
    const c=await caches.open(CACHE);
    try{
      const res=await fetch(r,own?{cache:'no-cache'}:{});
      if(res.ok)e.waitUntil(c.put(r,res.clone()));
      return res;
    }catch(err){
      const hit=await c.match(r);
      if(hit)return hit;
      throw err;
    }
  })());
});
