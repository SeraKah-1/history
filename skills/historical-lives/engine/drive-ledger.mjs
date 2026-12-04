import { Engine } from './core.mjs';
import { createHash,createHmac,randomBytes } from 'node:crypto';
import { pathToFileURL } from 'node:url';
import { readFileSync } from 'node:fs';
const FORMAT='HL-DRIVE/1';
const sha=s=>createHash('sha256').update(s).digest('hex');
const assert=(v,m)=>{if(!v)throw Error(m)};
const json=v=>JSON.stringify(v);
const fields=['events','plans','receipts'];
const limit=800000; // conservative document-character budget, not a provider guarantee
// Unbiased deterministic integers, replayable from the stored seed and locked action.
export function seededDraw(seed,domain){let counter=0;return (min,max)=>{const n=max-min;assert(Number.isSafeInteger(n)&&n>0&&n<=0x100000000,'invalid range');const ceiling=Math.floor(0x100000000/n)*n;for(;;){const x=createHmac('sha256',Buffer.from(seed,'hex')).update(json([domain,counter++])).digest().readUInt32BE();if(x<ceiling)return min+x%n}}}
function line(body,prev){const data=json(body);return json({prev,data,digest:sha(prev+'\n'+data)})+'\n'}
function archive(e,c){return JSON.parse(json(e.export({campaign:c,confirm:'EXPORT_FULL_SPOILERS'})))}
export function decode(text){assert(typeof text==='string'&&text.length<=limit,'ledger too large or unavailable');const lines=text.split('\n').filter(x=>x.length);let head='GENESIS',a=null,seed=null;for(const [i,s] of lines.entries()){const v=JSON.parse(s);assert(v.prev===head&&v.digest===sha(head+'\n'+v.data),'broken ledger chain');const d=JSON.parse(v.data);if(i===0){assert(d.format===FORMAT&&/^[a-f0-9]{64}$/.test(d.seed)&&d.archive?.format==='HL-DB/2','invalid genesis');a=d.archive;seed=d.seed}else{assert(d.type==='delta'&&d.campaign===a.campaign.id,'invalid delta');for(const f of fields){assert(Array.isArray(d[f]),'missing delta '+f);a[f].push(...d[f])}}head=v.digest}assert(a,'empty ledger');return {archive:a,seed,head}}
function open(text){const d=decode(text),e=new Engine(':memory:');try{e.import({archive:d.archive,confirm:'IMPORT_FULL'});return {...d,e,c:d.archive.campaign.id}}catch(err){e.close();throw err}}
function genesis(a,seed){return line({format:FORMAT,seed,archive:a},'GENESIS')}
function output(text,append,result){assert(text.length+append.length<=limit,'ledger size cap: export backup and migrate before continuing');return {append,result,head:append?JSON.parse(append.trim()).digest:decode(text).head}}
export function run({ledger='',op,args={}}){
 if(op==='create'||op==='import'){
  assert(!ledger.trim(),'refuse overwrite existing ledger');const seed=randomBytes(32).toString('hex');const e=new Engine(':memory:',seededDraw(seed,['origin',args.creation_key??'import']));try{const result=op==='create'?e.create(args):e.import(args);const c=op==='create'?result.campaign:args.archive.campaign.id;return output('',genesis(archive(e,c),seed),{...result,campaign:c})}finally{e.close()}
 }
 const {e,c,archive:before,seed,head}=open(ledger);try{
  if(args.campaign!==undefined)assert(args.campaign===c,'wrong campaign');const input={...args,campaign:c};let result;
  if(op==='read')return output(ledger,'',e.read(input));
  if(op==='audit')return output(ledger,'',e.audit(input));
  if(op==='export')return output(ledger,'',JSON.parse(json(e.export(input))));
  if(op==='fork'){const r=e.fork(input);const child=genesis(archive(e,r.campaign),randomBytes(32).toString('hex'));return {append:'',result:r,child_ledger:child,head};}
  if(op==='plan')result=e.plan(input);
  else if(op==='resolve'){const p=before.plans.find(x=>x.action===input.action);assert(p,'plan not durably present');e.draw=seededDraw(seed,['fate',c,p.action,p.digest]);result=e.resolve(input)}
  else throw Error('unknown operation');
  const after=archive(e,c);const delta={type:'delta',campaign:c};for(const f of fields){const prior=new Set(before[f].map(x=>json(x)));delta[f]=after[f].filter(x=>!prior.has(json(x)));}const append=fields.some(f=>delta[f].length)?line(delta,head):'';return output(ledger,append,result)
 }finally{e.close()}
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){try{const input=JSON.parse(readFileSync(0,'utf8'));process.stdout.write(json(run(input))+'\n')}catch(e){process.stderr.write(e.message+'\n');process.exitCode=1}}
