#!/usr/bin/env node
// SPDX-License-Identifier: Apache-2.0
// Drives the public processing Skill. No model upload or paid generation call.
import fs from 'node:fs/promises';
import path from 'node:path';
import {spawn} from 'node:child_process';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';

const options={};
for(let i=2;i<process.argv.length;i+=2){const key=process.argv[i];if(!['--inputs','--output','--skill'].includes(key)||!process.argv[i+1]||options[key])throw Error('Use --inputs DIR --output NEW_DIR --skill /path/to/process.mjs');options[key]=process.argv[i+1];}
assert.equal(Object.keys(options).length,3,'Use --inputs DIR --output NEW_DIR --skill /path/to/process.mjs');
const inputs=path.resolve(options['--inputs']),output=path.resolve(options['--output']),skill=path.resolve(options['--skill']);
const sha=b=>createHash('sha256').update(b).digest('hex');
const manifest=JSON.parse(await fs.readFile(path.join(inputs,'manifest.json')));
for(const f of manifest.files)assert.equal(sha(await fs.readFile(path.join(inputs,f.path))),f.sha256,f.path);
await fs.mkdir(output,{recursive:false});
const save=(name,data)=>fs.writeFile(path.join(output,name),JSON.stringify(data,null,2)+'\n',{flag:'wx'});
await save('RUN_INTENT.json',{at:new Date().toISOString(),readOnlyBrowserTools:true,paidModelCalls:0,skillSHA256:sha(await fs.readFile(skill)),inputManifestSHA256:sha(await fs.readFile(path.join(inputs,'manifest.json'))),node:process.version,platform:process.platform,requestedTargetTriangles:1000,simplificationError:0.01});
const steps=[];
for(const c of manifest.cases){
 const name=c.id;await fs.mkdir(path.join(output,name));
 const source=ext=>path.join(inputs,name,'source.'+ext),destination=ext=>path.join(output,name,ext);
 const jobs=[
  {operation:'simplify',input:source('glb'),file:'simplified.glb',extra:['--target','1000','--error','0.01']},
  {operation:'compress',input:source('glb'),file:'compressed.glb',extra:[]},
  {operation:'convert',input:destination('simplified.glb'),file:'converted.stl',extra:['--format','stl','--unit','m']},
  {operation:'print-prep',input:source('stl'),file:'print-80mm.stl',extra:['--unit','mm','--longest-mm','80']},
  {operation:'3mf-to-stl',input:source('3mf'),file:'extracted.stl',extra:[]},
  {operation:'glb-to-step',input:source('glb'),file:'faceted.step',extra:['--unit','m'],expectedReject:c.expectedSTEP==='reject_open_boundary'},
 ];
 for(const job of jobs){
  const key=name+'/'+job.operation,relative=name+'/'+job.file,args=[skill,job.operation,job.input,'--out',destination(job.file),'--timeout','120',...job.extra];
  await save(name+'/'+job.operation+'-intent.json',{at:new Date().toISOString(),case:name,operation:job.operation,inputSHA256:sha(await fs.readFile(job.input)),expectedReject:!!job.expectedReject,noOverwrite:true});
  const started=Date.now(),child=spawn(process.execPath,args,{env:process.env,stdio:['ignore','pipe','pipe']});let stdout='',stderr='';child.stdout.on('data',x=>stdout+=x);child.stderr.on('data',x=>stderr+=x);let timedOut=false;
  const timer=setTimeout(()=>{timedOut=true;child.kill();},180000);const exit=await new Promise(resolve=>child.on('close',resolve));clearTimeout(timer);
  await fs.writeFile(path.join(output,name,job.operation+'-stdout.json'),stdout,{flag:'wx'});await fs.writeFile(path.join(output,name,job.operation+'-stderr.txt'),stderr,{flag:'wx'});
  assert.equal(timedOut,false,key+' controller timeout');
  const files=[];let result;
  if(job.expectedReject){
   assert.equal(exit,1,key+' must reject the intentionally open surface');assert.ok(/closed|open edges|boundary|shell|watertight/i.test(stderr),key+' must explain topology');
   for(const f of[destination(job.file),destination(job.file)+'.report.json'])await assert.rejects(fs.stat(f),{code:'ENOENT'});
  }else{
   assert.equal(exit,0,key+' '+stderr);result=JSON.parse(stdout);assert.equal(result.ok,true);assert.equal(result.operation,job.operation);assert.deepEqual(result.pageErrors,[]);
   for(const f of[result.model,result.report]){const raw=await fs.readFile(f.path);assert.equal(sha(raw),f.sha256);assert.equal(raw.length,f.bytes);files.push({path:path.relative(output,f.path).replaceAll('\\','/'),bytes:raw.length,sha256:sha(raw)});}
  }
  const row={case:name,operation:job.operation,status:job.expectedReject?'expected_topology_rejection':'exported',exitCode:exit,elapsedMs:Date.now()-started,files,...(result?{phases:result.phases,tool:result.tool,modelReport:result.modelReport,blockedNonReadRequests:result.blockedNonReadRequests}:{visibleError:stderr.trim()})};steps.push(row);await save(name+'/'+job.operation+'-receipt.json',row);console.log(JSON.stringify({case:name,operation:job.operation,status:row.status,completed:steps.length}));
 }
}
const result={ok:true,at:new Date().toISOString(),scope:'Three authored fixtures through all six public mesh processing operations;18runs,17exports and one expected open-shell STEP rejection.',sourceUnit:'GLB meters/Y-up; STL and3MF millimeters/Z-up',inputManifestSHA256:sha(await fs.readFile(path.join(inputs,'manifest.json'))),skillSHA256:sha(await fs.readFile(skill)),paidModelCalls:0,physicalPrinting:false,steps};
assert.equal(steps.length,18);await save('PROCESSING_RUN.json',result);
