'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const source=fs.readFileSync(path.join(__dirname,'../ui/app.js'),'utf8');
class Element{
 constructor(){this.children=[];this.value='';this.disabled=false;this.hidden=false;this.open=false;this.textContent='';this.classList={toggle(){}};this.attributes={}}
 get firstChild(){return this.children[0]}
 append(...nodes){this.children.push(...nodes)}
 replaceChildren(...nodes){this.children=nodes}
 setAttribute(k,v){this.attributes[k]=v}
 showModal(){this.open=true}
 close(){this.open=false}
}
const app={package:'com.demo.app',label:'Demo',icon:''};
const device=(serial,state='device')=>({serial,state});
const snapshot=(devices=[device('A'),device('B')],catalog_ready=['A','B'])=>({devices,sessions:[],messages:[],catalog_ready});
const settle=()=>new Promise(resolve=>setImmediate(resolve));
function defer(){let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});return {promise,resolve,reject}}
async function harness(){
 const elements=new Map(),calls=[],handlers={snapshot:()=>snapshot(),sync_apps:()=>[app],list_files:()=>[{name:'a.txt',directory:false}],download_file:()=> 'Downloaded'};
 const el=id=>{if(!elements.has(id))elements.set(id,new Element());return elements.get(id)};
 el('desktop').append(new Element());el('profile').value='balanced';el('audio-mode').value='pc';el('codec').value='aac';el('sessions-view').hidden=true;
 const document={getElementById:el,createElement:()=>new Element(),createTextNode:t=>({textContent:t}),querySelectorAll:()=>['open','sync','desktop','finder','reconnect','diagnostics'].map(el)};
 const context=vm.createContext({document,window:{__TAURI__:{core:{invoke:async(name,args)=>{calls.push({name,args:JSON.parse(JSON.stringify(args))});if(!handlers[name])throw new Error('Unexpected command '+name);return handlers[name](args)}}}},setInterval(){},confirm:()=>true});
 vm.runInContext(source,context);
 await settle();
 return {el,calls,handlers,eval:code=>vm.runInContext(code,context)};
}
test('automatic switch closes Finder and old file row cannot download or navigate',async()=>{
 const h=await harness();
 assert.equal(h.eval('device'),'A');
 await h.el('finder').onclick();
 await h.el('files').children[0].onclick();
 const old=h.el('files').children[0];
 assert.equal(old.textContent,'↓ a.txt');
 h.handlers.snapshot=()=>snapshot([device('B')],['B']);
 await h.eval('refresh()');
 assert.equal(h.eval('device'),'B');
 assert.equal(h.el('finder-dialog').open,false);
 assert.equal(h.el('files').children.length,0);
 const n=h.calls.length;await old.onclick();assert.equal(h.calls.length,n);
 await h.el('finder').onclick();await h.el('files').children[0].onclick();await h.el('files').children[0].onclick();
 assert.deepEqual(h.calls.filter(c=>c.name==='download_file').map(c=>c.args),[{serial:'B',parts:['Download','a.txt']}]);
});
test('late Finder response after close does not restore old file rows',async()=>{
 const h=await harness();await h.el('finder').onclick();
 const wait=defer();h.handlers.list_files=()=>wait.promise;
 const loading=h.el('files').children[0].onclick();await settle();
 h.el('finder-close').onclick();wait.resolve([{name:'old.txt',directory:false}]);await loading;
 assert.equal(h.el('files').children.length,0);assert.equal(h.el('finder-dialog').open,false);
});
test('manual device change discards stale snapshot and stale Finder navigation',async()=>{
 const h=await harness();await h.el('finder').onclick();const old=h.el('files').children[0];
 const wait=defer();h.handlers.snapshot=()=>wait.promise;const pending=h.eval('refresh()');
 h.el('device').value='B';h.el('device').onchange();
 wait.resolve(snapshot([device('A')],['A']));await pending;
 assert.equal(h.eval('device'),'B');assert.equal(h.eval('ready'),false);
 assert.equal(h.el('finder-dialog').open,false);
 const n=h.calls.length;await old.onclick();assert.equal(h.calls.length,n);
 h.handlers.snapshot=()=>snapshot();await h.eval('refresh()');assert.equal(h.eval('device'),'B');assert.equal(h.eval('ready'),true);
});
test('catalog refresh clears old selection before completion and remains empty on error',async()=>{
 const h=await harness();await h.el('sync').onclick();
 h.el('apps').children[0].onclick();assert.equal(h.el('open').disabled,false);
 const wait=defer();h.handlers.sync_apps=()=>wait.promise;const pending=h.el('sync').onclick();
 assert.equal(h.el('apps').children.length,0);assert.equal(h.el('open').disabled,true);
 wait.reject(new Error('ADB refresh failed'));await pending;
 assert.equal(h.eval('apps.length'),0);assert.equal(h.eval('selected'),'');
 assert.equal(h.el('open').disabled,true);assert.match(h.el('status').textContent,/ADB refresh failed/);
 await h.el('open').onclick();assert.equal(h.calls.filter(c=>c.name==='launch').length,0);
 h.handlers.sync_apps=()=>[app];await h.el('sync').onclick();h.el('apps').children[0].onclick();assert.equal(h.el('open').disabled,false);
});
test('backend catalog invalidation clears UI even while device remains authorized',async()=>{
 const h=await harness();await h.el('sync').onclick();h.el('apps').children[0].onclick();
 h.handlers.snapshot=()=>snapshot([device('A'),device('B')],['B']);await h.eval('refresh()');
 assert.equal(h.eval('device'),'A');assert.equal(h.eval('ready'),true);assert.equal(h.el('apps').children.length,0);assert.equal(h.el('open').disabled,true);
});
test('authorization loss invalidates Finder even with unchanged serial',async()=>{
 const h=await harness();await h.el('finder').onclick();const old=h.el('files').children[0];
 h.handlers.snapshot=()=>snapshot([device('A','unauthorized')],[]);await h.eval('refresh()');
 assert.equal(h.eval('device'),'A');assert.equal(h.eval('ready'),false);assert.equal(h.el('finder-dialog').open,false);
 const n=h.calls.length;await old.onclick();assert.equal(h.calls.length,n);
});

test('missing scrcpy does not hide authorized ADB device or disable catalog and host diagnostics',async()=>{
 const h=await harness();h.handlers.snapshot=()=>({...snapshot(),stream_available:false});
 await h.eval('refresh()');assert.equal(h.eval('ready'),true);
 assert.equal(h.el('sync').disabled,false);assert.equal(h.el('desktop').disabled,true);
 assert.match(h.el('connection-detail').textContent,/thiếu scrcpy/);
 h.handlers.host_check=()=> 'ADB available; scrcpy missing';
 await h.el('host-check').onclick();assert.match(h.el('status').textContent,/ADB available/);
});
test('pairing never enables automatic reconnect and connect passes opt-in explicitly',async()=>{
 const h=await harness();
 h.handlers.wifi=args=>({message:args.code?'Paired only':'Connected',connected:!args.code,endpoint:args.address});
 h.el('pair').onclick();h.el('address').value='192.168.1.2:4444';h.el('code').value='123456';h.el('auto-reconnect').checked=true;
 await h.el('wifi-confirm').onclick();
 assert.deepEqual(h.calls.filter(c=>c.name==='wifi').at(-1).args,{address:'192.168.1.2:4444',code:'123456',autoReconnect:false});
 assert.equal(h.el('code').value,'');
 h.el('wifi').onclick();h.el('address').value='192.168.1.2:5555';h.el('auto-reconnect').checked=true;
 await h.el('wifi-confirm').onclick();
 assert.deepEqual(h.calls.filter(c=>c.name==='wifi').at(-1).args,{address:'192.168.1.2:5555',code:null,autoReconnect:true});
});
