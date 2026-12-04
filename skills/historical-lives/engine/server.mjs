import { Engine, RULESET } from './core.mjs';
import { homedir } from 'node:os';
import { join } from 'node:path';
import { createInterface } from 'node:readline';
import { makeDispatcher, SERVER_VERSION } from './rpc.mjs';
const db=process.env.HL_DB_PATH || join(homedir(),'.historical-lives','canon.sqlite');
const engine=new Engine(db);
const {call,dispatch}=makeDispatcher(engine,()=>({ok:true,version:SERVER_VERSION,ruleset:RULESET,storage:db===':memory:'?'ephemeral':'file-backed',transport:'stdio'}));
const send=v=>process.stdout.write(JSON.stringify(v)+'\n');
try{
 if(process.argv[2]==='--cli'){
  const chunks=[];for await(const c of process.stdin)chunks.push(c);try{send(call(process.argv[3],JSON.parse(chunks.join('')||'{}')))}catch(e){send({error:e.message});process.exitCode=1}
 }else{const rl=createInterface({input:process.stdin,crlfDelay:Infinity});for await(const line of rl){let q;try{q=JSON.parse(line)}catch{send({jsonrpc:'2.0',id:null,error:{code:-32700,message:'Parse error'}});continue}const reply=dispatch(q);if(reply)send(reply)}}
}finally{engine.close()}
