import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {once} from 'node:events';
import {request} from 'node:http';
import {start} from './http.mjs';
import {newState} from './core.mjs';
const token='a'.repeat(48);
async function fixture(fn){const dir=mkdtempSync(join(tmpdir(),'hl-http-')),db=join(dir,'canon.sqlite');let server;const launch=async()=>{server=start({db,port:0,token,maxBytes:65536});await once(server,'listening');return `http://127.0.0.1:${server.address().port}`};const stop=async()=>{if(server?.listening){server.close();await once(server,'close')}};try{await fn(await launch(),stop,launch)}finally{await stop();rmSync(dir,{recursive:true,force:true})}}
const post=(url,q,headers={})=>fetch(url+'/mcp',{method:'POST',headers:{'content-type':'application/json',accept:'application/json, text/event-stream',authorization:'Bearer '+token,...headers},body:JSON.stringify(q)});
const rpc=(method,params,id=1)=>({jsonrpc:'2.0',id,method,params});
const call=async(url,name,args)=>{const r=await post(url,rpc('tools/call',{name,arguments:args}));assert.equal(r.status,200);const j=await r.json();assert.equal(j.result.isError,undefined,j.result.content[0].text);return JSON.parse(j.result.content[0].text)};
test('HTTP handshake, tool schemas and notifications',()=>fixture(async url=>{const r=await post(url,rpc('initialize',{protocolVersion:'2025-11-25'}));assert.equal((await r.json()).result.protocolVersion,'2025-11-25');const t=await (await post(url,rpc('tools/list',{}))).json();assert.equal(t.result.tools.length,10);assert.equal((await post(url,{jsonrpc:'2.0',method:'notifications/initialized'})).status,202);assert.equal((await call(url,'hl_status',{})).storage,'file-backed')}));
test('HTTP rejects unauthorized, browser origin, foreign host, invalid version and size',()=>fixture(async url=>{assert.equal((await post(url,rpc('ping',{}),{authorization:''})).status,401);assert.equal((await post(url,rpc('ping',{}),{origin:'https://example.org'})).status,403);assert.equal(await new Promise((resolve,reject)=>{const q=request(url+'/healthz',{headers:{host:'example.org',authorization:'Bearer '+token}},r=>{r.resume();resolve(r.statusCode)});q.on('error',reject);q.end()}),403);assert.equal((await post(url,rpc('ping',{}),{'mcp-protocol-version':'fake'})).status,400);assert.equal((await post(url,rpc('ping',{x:'x'.repeat(70000)}))).status,413);assert.throws(()=>start({host:'0.0.0.0',token:''}),/non-loopback/)}));
test('HTTP persistent campaign, replay after server restart',()=>fixture(async(url,stop,launch)=>{const state=newState(0,'p');state.people.p={status:'alive',identity:'test'};const create={creation_key:'http-restart',mode:'custom',state};const a=await call(url,'hl_create',create);await stop();url=await launch();const b=await call(url,'hl_create',create);assert.deepEqual(a,b);const l=await call(url,'hl_list',{});assert.equal(l.length??l.campaigns?.length,1)}));
