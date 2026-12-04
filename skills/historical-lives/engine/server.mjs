import { Engine, newState, RULESET } from './core.mjs';
import { homedir } from 'node:os';
import { join } from 'node:path';
import { createInterface } from 'node:readline';
const db=process.env.HL_DB_PATH || join(homedir(),'.historical-lives','canon.sqlite');
const engine=new Engine(db);
const obj={type:'object',additionalProperties:true};
const str={type:'string'}, integer={type:'integer'};
const tools=[
 ['hl_create','Create campaign with initial state or placeholder. Diversity origin is independently drawn and persisted. GM data.',{creation_key:str,state:obj,mode:{enum:['diversity','custom','population','legacy']},provenance:obj},['creation_key','state']],
 ['hl_fork','Start a new life as a different living established person in the same world, from the current revision; original preserved.',{campaign:str,revision:integer,player:str,creation_key:str,confirm:{const:'NEW_LIFE_SAME_WORLD'}},['campaign','revision','player','creation_key','confirm']],
 ['hl_list','List campaign IDs, revisions and world clocks.',{},[]],
 ['hl_read','Read public observations/journal by default; gm view includes secrets and pending plan (never display to player).',{campaign:str,view:{enum:['public','gm']},since:integer,limit:integer},['campaign']],
 ['hl_plan','Lock an action, exposure, threshold factors, all outcomes and exact state patches before randomness. No changes after locking.',{campaign:str,revision:integer,action:str,plan:obj},['campaign','revision','action','plan']],
 ['hl_resolve','Resolve locked action exactly once, atomically store result and state. Returns GM receipt; only public_text is player-safe.',{campaign:str,action:str},['campaign','action']],
 ['hl_audit','Verify structural ledger, plan and receipt integrity without exposing secrets.',{campaign:str},['campaign']],
 ['hl_export','Full backup including secrets; require explicit user consent.',{campaign:str,confirm:{const:'EXPORT_FULL_SPOILERS'}},['campaign','confirm']],
 ['hl_import','Import a full archive into an empty campaign identity; cannot overwrite.',{archive:obj,confirm:{const:'IMPORT_FULL'}},['archive','confirm']]
].map(([name,description,properties,required])=>({name,description,inputSchema:{type:'object',properties,required,additionalProperties:false}}));
function call(name,args={}){if(!tools.some(t=>t.name===name))throw Error('unknown tool');return engine[name.slice(3)](args)}
const send=v=>process.stdout.write(JSON.stringify(v)+'\n');
if(process.argv[2]==='--cli'){
 const chunks=[];for await(const c of process.stdin)chunks.push(c);try{const args=JSON.parse(chunks.join('')||'{}');send(call(process.argv[3],args))}catch(e){send({error:e.message});process.exitCode=1}finally{engine.close()}
}else{
 const rl=createInterface({input:process.stdin,crlfDelay:Infinity});for await(const line of rl){let q;try{q=JSON.parse(line);if(!Object.hasOwn(q,'id'))continue;let result;switch(q.method){case 'initialize':result={protocolVersion:['2024-11-05','2025-03-26','2025-06-18','2025-11-25'].includes(q.params?.protocolVersion)?q.params.protocolVersion:'2025-06-18',capabilities:{tools:{listChanged:false}},serverInfo:{name:'historical-lives-fate',version:'2.0.1'}};break;case 'ping':result={};break;case 'tools/list':result={tools};break;case 'tools/call':try{const value=call(q.params.name,q.params.arguments);result={content:[{type:'text',text:JSON.stringify(value)}]}}catch(e){result={isError:true,content:[{type:'text',text:e.message}]}}break;default:send({jsonrpc:'2.0',id:q.id,error:{code:-32601,message:'Method not found'}});continue}send({jsonrpc:'2.0',id:q.id,result})}catch(e){send({jsonrpc:'2.0',id:q?.id??null,error:{code:-32603,message:e.message}})}}engine.close()
}
