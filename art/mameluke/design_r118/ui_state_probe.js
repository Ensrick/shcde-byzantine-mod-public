const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');
const source=fs.readFileSync(path.join(__dirname,'index.html'),'utf8').match(/<script>([\s\S]*?)<\/script>/)[1];
const nodes=new Map(),timers=[];const node=()=>({style:{},children:[],textContent:'',append(...v){this.children.push(...v)},replaceChildren(...v){this.children=v}});
const document={querySelector(k){if(!nodes.has(k))nodes.set(k,node());return nodes.get(k)},createElement(){return node()},querySelectorAll(){return []}};
const old={key:'old',status:'complete',selection:{style:'scale'},images:['old.webp']};
const context=vm.createContext({document,fetch:async url=>({json:async()=>url==='/api/options'?{options:{}}:url==='/api/catalog'?[]:old}),setTimeout(fn){timers.push(fn);return timers.length},clearTimeout(){},console});
vm.runInContext(source,context);
(async()=>{
 await Promise.resolve();await Promise.resolve();
 const a=context.begin();context.show({key:'old',status:'queued'},a);const callback=timers.at(-1);const b=context.begin();await callback();
 assert.equal(document.querySelector('#views').children.length,0,'Stale queued response must not publish an old image');
 context.show({key:'new',status:'complete',selection:{style:'lamellar'},images:['new.webp']},b);
 assert.equal(document.querySelector('#views').children[0].children[0].src,'new.webp');
 assert(document.querySelector('#shown').textContent.includes('lamellar'));
 document.querySelector('#big').style.display='block';context.begin();assert.equal(document.querySelector('#big').style.display,'none','Old enlargement must be hidden on a selection change');
 fs.writeFileSync(path.join(__dirname,'ui_state_probe.json'),JSON.stringify({syntax:true,stale_response_rejected:true,actual_shown_selection_labeled:true,old_enlargement_cleared:true,method:'Node VM / minimal DOM; no browser or desktop automation, no art generation'},null,2)+'\n');console.log('Viewer state checks passed; no UI opened.');
})().catch(e=>{console.error(e);process.exitCode=1});
