// Private single-user MCP endpoint. Default loopback; never publish without auth.
import { createServer } from 'node:http';
import { timingSafeEqual } from 'node:crypto';
import { Engine,RULESET } from './core.mjs';
import { makeDispatcher,SERVER_VERSION,versions } from './rpc.mjs';
import { homedir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
const LOOP=new Set(['127.0.0.1','::1','localhost']);
export function start({host='127.0.0.1',port=8787,db=join(homedir(),'.historical-lives','canon.sqlite'),token='',allowedHosts=[],maxBytes=16*1024*1024}={}){
 if(!LOOP.has(host)&&token.length<32)throw Error('non-loopback requires a private bearer token of at least 32 characters; not a public OAuth deployment');
 if(token&&token.length<32)throw Error('token too short');
 if(db===':memory:')throw Error('HTTP requires a file-backed database');
 const engine=new Engine(db),{dispatch}=makeDispatcher(engine,()=>({ok:true,version:SERVER_VERSION,ruleset:RULESET,storage:'file-backed',transport:'private-http'}));
 const send=(res,status,body)=>{res.writeHead(status,{'Content-Type':'application/json','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'});res.end(body===undefined?undefined:JSON.stringify(body))};
 const auth=req=>{if(!token)return true;const a=Buffer.from(req.headers.authorization??''),b=Buffer.from('Bearer '+token);return a.length===b.length&&timingSafeEqual(a,b)};
 const server=createServer(async(req,res)=>{
  try{
   const h=req.headers.host??'';let hostname;try{hostname=new URL('http://'+h).hostname.replace(/^\[|\]$/g,'')}catch{return send(res,403,{error:'invalid host'})}
   if(!LOOP.has(hostname)&&!allowedHosts.includes(hostname))return send(res,403,{error:'host not allowed'});
   if(req.headers.origin)return send(res,403,{error:'browser origin not allowed'});
   if(!auth(req)){res.setHeader('WWW-Authenticate','Bearer');return send(res,401,{error:'unauthorized'})}
   if(req.url==='/healthz'&&req.method==='GET')return send(res,200,{ok:true,version:SERVER_VERSION});
   if(req.url!=='/mcp')return send(res,404,{error:'not found'});
   if(req.method!=='POST'){res.setHeader('Allow','POST');return send(res,405,{error:'POST only; no server-initiated streams or sessions'})}
   const v=req.headers['mcp-protocol-version'];if(v&&!versions.includes(v))return send(res,400,{error:'unsupported protocol version'});
   if(!String(req.headers['content-type']??'').toLowerCase().startsWith('application/json'))return send(res,415,{error:'JSON required'});
   if(!String(req.headers.accept??'').includes('application/json')&&!String(req.headers.accept??'').includes('*/*'))return send(res,406,{error:'application/json required'});
   if(Number(req.headers['content-length'])>maxBytes)return send(res,413,{error:'request too large'});
   let size=0;const chunks=[];for await(const c of req){size+=c.length;if(size>maxBytes){send(res,413,{error:'request too large'});return}chunks.push(c)}
   let q;try{q=JSON.parse(Buffer.concat(chunks).toString('utf8'))}catch{return send(res,400,{jsonrpc:'2.0',id:null,error:{code:-32700,message:'Parse error'}})}
   const reply=dispatch(q);return reply?send(res,200,reply):send(res,202);
  }catch{if(!res.headersSent)send(res,500,{error:'internal transport error'});else res.end()}
 });server.requestTimeout=30000;server.headersTimeout=10000;server.on('close',()=>engine.close());server.listen(port,host);return server;
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){const server=start({host:process.env.HL_HTTP_HOST||'127.0.0.1',port:Number(process.env.PORT||8787),db:process.env.HL_DB_PATH||undefined,token:process.env.HL_HTTP_TOKEN||'',allowedHosts:(process.env.HL_ALLOWED_HOSTS||'').split(',').filter(Boolean)});server.on('listening',()=>console.error('Historical Lives private HTTP ready'));for(const sig of ['SIGTERM','SIGINT'])process.on(sig,()=>server.close());}
