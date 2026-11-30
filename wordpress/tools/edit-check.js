// Azura WordPress staging QA v1.0 (30.11.2026): editor check + test edit -> front end -> undo
// usage: AZLOGIN=<one-time login link> node edit-check.js id:slug ...
const { chromium } = require('playwright-core');
const SITE=process.env.SITE||'https://happy-lemonchiffon-kudu-60.hostingersite.com';
(async()=>{const b=await chromium.launch({channel:'chrome'});const ctx=await b.newContext({viewport:{width:1440,height:1000}});const p=await ctx.newPage();
await p.goto(process.env.AZLOGIN,{waitUntil:'load',timeout:120000});
const front=async(slug)=>{const q=await ctx.newPage();await q.goto(SITE+'/'+(slug==='home'?'':slug+'/')+'?nc='+Date.now(),{waitUntil:'domcontentloaded',timeout:120000});const t=await q.content();await q.close();return t;};
for(const a of process.argv.slice(2)){const [id,slug]=a.split(':');
 const errs=[];const on=m=>{if(m.type()==='error')errs.push(m.text().slice(0,160))};p.on('console',on);
 await p.goto(SITE+'/wp-admin/post.php?post='+id+'&action=edit',{timeout:120000});
 await p.waitForFunction(()=>window.wp&&wp.data&&wp.data.select('core/block-editor').getBlocks().length>0,null,{timeout:180000});await p.waitForTimeout(8000);
 const chk=await p.evaluate(()=>{const all=[];const walk=bs=>bs.forEach(x=>{all.push(x);walk(x.innerBlocks)});walk(wp.data.select('core/block-editor').getBlocks());
  const n={};all.forEach(x=>n[x.name]=(n[x.name]||0)+1);
  return {n:all.length,invalid:all.filter(x=>!x.isValid).length,invalidKinds:[...new Set(all.filter(x=>!x.isValid).map(x=>x.name))].join(','),html:n['core/html']||0,freeform:n['core/freeform']||0,missing:n['core/missing']||0,kinds:n}});
 const h=await p.evaluate(()=>{const all=[];const walk=bs=>bs.forEach(x=>{all.push(x);walk(x.innerBlocks)});walk(wp.data.select('core/block-editor').getBlocks());
  const x=all.find(b=>b.name==='core/heading'&&String(b.attributes.content).replace(/<[^>]+>/g,'').trim().length>3)||all.find(b=>b.name==='core/paragraph'&&String(b.attributes.content).length>10);return {id:x.clientId,c:String(x.attributes.content)};});
 const save=async()=>{await p.evaluate(()=>wp.data.dispatch('core/editor').savePost());await p.waitForFunction(()=>!wp.data.select('core/editor').isSavingPost()&&!wp.data.select('core/editor').isEditedPostDirty(),null,{timeout:90000});};
 await p.evaluate(({id,c})=>wp.data.dispatch('core/block-editor').updateBlockAttributes(id,{content:c+' EDITTEST'}),h);await save();
 const f1=(await front(slug)).includes('EDITTEST');
 await p.evaluate(({id,c})=>wp.data.dispatch('core/block-editor').updateBlockAttributes(id,{content:c}),h);await save();
 const f2=(await front(slug)).includes('EDITTEST');
 const after=await p.evaluate(()=>({invalid:wp.blocks.parse(wp.data.select('core/editor').getEditedPostContent()).filter(x=>!x.isValid).length}));
 p.off('console',on);
 console.log(slug,id,JSON.stringify(chk),'| edited:',h.c.replace(/<[^>]+>/g,'').slice(0,40),'| edit shows on front:',f1,'| after undo still there:',f2,'| invalid after save:',after.invalid,'| editor errors:',errs.length,JSON.stringify(errs.slice(0,3)));}
await b.close();})().catch(e=>{console.error('ERR',e.message);process.exit(1)});
