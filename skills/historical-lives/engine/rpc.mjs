// Shared stateless MCP dispatcher for stdio and private Streamable HTTP.
export const SERVER_VERSION='2.1.0';
const obj={type:'object',additionalProperties:true};
const str={type:'string'}, integer={type:'integer'};
const readOnly=new Set(['hl_list','hl_read','hl_audit','hl_export','hl_status']);
export const tools=[
 ['hl_status','Check engine connectivity, ruleset and persistent storage; no campaign data.',{},[]],
 ['hl_create','Create campaign; diversity origin is independently drawn and persisted. GM data.',{creation_key:str,state:obj,mode:{enum:['diversity','custom','population','legacy']},provenance:obj},['creation_key','state']],
 ['hl_fork','Create new life as a different established living person; preserve original.',{campaign:str,revision:integer,player:str,creation_key:str,confirm:{const:'NEW_LIFE_SAME_WORLD'}},['campaign','revision','player','creation_key','confirm']],
 ['hl_list','List campaign IDs, revisions and clocks.',{},[]],
 ['hl_read','Public observations/journal by default; GM view includes secrets. Never show GM data to player.',{campaign:str,view:{enum:['public','gm']},since:integer,limit:integer},['campaign']],
 ['hl_plan','Lock action, exposure, threshold, outcomes and exact state patches before random draw.',{campaign:str,revision:integer,action:str,plan:obj},['campaign','revision','action','plan']],
 ['hl_resolve','Resolve locked action exactly once and atomically record receipt; public_text only is player-safe.',{campaign:str,action:str},['campaign','action']],
 ['hl_audit','Verify structural ledger, plan and receipt integrity.',{campaign:str},['campaign']],
 ['hl_export','Full backup with secrets; requires explicit user consent.',{campaign:str,confirm:{const:'EXPORT_FULL_SPOILERS'}},['campaign','confirm']],
 ['hl_import','Import full archive into empty campaign identity; no overwrite.',{archive:obj,confirm:{const:'IMPORT_FULL'}},['archive','confirm']]
].map(([name,description,properties,required])=>({name,description,inputSchema:{type:'object',properties,required,additionalProperties:false},annotations:{readOnlyHint:readOnly.has(name),destructiveHint:false,idempotentHint:true,openWorldHint:false}}));
export const versions=['2024-11-05','2025-03-26','2025-06-18','2025-11-25'];
const err=(id,code,message)=>({jsonrpc:'2.0',id,error:{code,message}});
export function makeDispatcher(engine,status){
 function call(name,args={}){const t=tools.find(t=>t.name===name);if(!t)throw Error('unknown tool');if(!args||typeof args!=='object'||Array.isArray(args))throw Error('arguments must be object');for(const k of Object.keys(args))if(!Object.hasOwn(t.inputSchema.properties,k))throw Error('unexpected argument '+k);for(const k of t.inputSchema.required)if(!Object.hasOwn(args,k))throw Error('missing argument '+k);if(name==='hl_status')return status();return engine[name.slice(3)](args)}
 function dispatch(q){if(!q||Array.isArray(q)||q.jsonrpc!=='2.0'||typeof q.method!=='string')return err(q?.id??null,-32600,'Invalid request');if(!Object.hasOwn(q,'id'))return null;const id=q.id;let result;switch(q.method){case 'initialize':result={protocolVersion:versions.includes(q.params?.protocolVersion)?q.params.protocolVersion:'2025-11-25',capabilities:{tools:{listChanged:false}},serverInfo:{name:'historical-lives-fate',version:SERVER_VERSION}};break;case 'ping':result={};break;case 'tools/list':result={tools};break;case 'tools/call':try{result={content:[{type:'text',text:JSON.stringify(call(q.params?.name,q.params?.arguments))}]}}catch(e){result={isError:true,content:[{type:'text',text:e.message}]}}break;default:return err(id,-32601,'Method not found')}return {jsonrpc:'2.0',id,result}}
 return {call,dispatch};
}
