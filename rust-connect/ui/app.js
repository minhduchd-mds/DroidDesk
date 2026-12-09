'use strict';
const $=id=>document.getElementById(id);
const invoke=(name,args={})=>window.__TAURI__.core.invoke(name,args);
const desktop='com.droiddesk.workspace';
let device='',apps=[],selected='',sessions=[],busy=false,polling=false,ready=false,parts=[],pairing=false;
let revision=0,deviceEpoch=0,finderEpoch=0,finderSerial='',finderDeviceEpoch=-1,streamAvailable=true,reconnectTarget='';
function status(s){$('status').textContent=String(s)}
function controls(){for(const b of document.querySelectorAll('[data-device]'))b.disabled=!ready||busy;$('open').disabled=!ready||busy||!selected||$('apps-view').hidden;$('device').disabled=busy;$('refresh').disabled=busy;for(const id of ['desktop','open','reconnect'])if(!streamAvailable)$(id).disabled=true;$('stop-reconnect').disabled=busy||!reconnectTarget;}
function node(tag,text){const el=document.createElement(tag);if(text!==undefined)el.textContent=text;return el}
async function action(fn){if(busy)return;revision++;busy=true;controls();try{await fn()}catch(e){status(e)}finally{busy=false;controls()}}
function clearCatalog(){apps=[];selected='';appRows()}
function invalidateFinder(){finderEpoch++;finderSerial='';finderDeviceEpoch=-1;parts=[];if($('finder-dialog').open)$('finder-dialog').close();$('files').replaceChildren();$('folder').textContent=''}
function setDevice(next,nextReady){if(device!==next||ready!==nextReady){deviceEpoch++;device=next;ready=nextReady;invalidateFinder();clearCatalog()}else{device=next;ready=nextReady}controls()}
function appRows(){
 const q=$('search').value.trim().toLowerCase();const rows=apps.filter(a=>(a.label+' '+a.package).toLowerCase().includes(q)&&a.package!==desktop).sort((a,b)=>a.label.localeCompare(b.label,'vi'));
 const body=$('apps');body.replaceChildren();$('empty').hidden=rows.length>0;
 $('empty').textContent=!ready?'Kết nối điện thoại để tải ứng dụng.':apps.length?'Không tìm thấy ứng dụng.':'Chọn Tải ứng dụng.';
 if(!rows.some(a=>a.package===selected))selected='';
 const rowEpoch=deviceEpoch;
 for(const a of rows){const tr=node('tr');tr.tabIndex=0;tr.setAttribute('aria-selected',String(selected===a.package));const label=node('td');
 if(a.icon){const img=node('img');img.src='data:image/png;base64,'+a.icon;img.alt='';label.append(img)}label.append(document.createTextNode(a.label));tr.append(label,node('td',a.package));
 const pick=()=>{if(rowEpoch!==deviceEpoch||!ready||busy||!apps.some(p=>p.package===a.package))return;selected=a.package;for(const r of body.children)r.setAttribute('aria-selected',String(r===tr));controls()};tr.onclick=pick;tr.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();pick()}};body.append(tr)}
 controls()
}
function renderSessions(){const rows=sessions.filter(s=>s.serial===device);$('session-count').textContent=rows.length;$('desktop').firstChild.textContent=rows.some(s=>s.package===desktop)?'Desktop đang chạy ':'Mở Desktop Android ';const body=$('sessions');body.replaceChildren();
 for(const s of rows){const tr=node('tr');const td=node('td');const b=node('button','Đóng');b.onclick=()=>action(async()=>{if(s.serial!==device||!ready)return;if(!confirm('Đóng phiên? Hãy lưu dữ liệu trước.'))return;await invoke('close_session',{serial:s.serial,package:s.package});status('Đã yêu cầu đóng phiên.');await refresh()});td.append(b);tr.append(node('td',s.package),node('td',s.size),node('td',String(s.fps||'—')),td);body.append(tr)}}
async function refresh(){if(polling)return;polling=true;const generation=revision;try{
 const data=await invoke('snapshot',{serial:device||null});if(generation!==revision)return;const old=device;const list=$('device');list.replaceChildren(node('option','Chọn thiết bị'));list.firstChild.value='';
 for(const d of data.devices){const opt=node('option',d.serial+' · '+d.state);opt.value=d.serial;list.append(opt)}
 const next=data.devices.some(d=>d.serial===old)?old:(data.devices.find(d=>d.state==='device')?.serial||'');
 setDevice(next,data.devices.some(d=>d.serial===next&&d.state==='device'));list.value=device;
 streamAvailable=data.stream_available!==false;reconnectTarget=data.reconnect_target||'';
 $('connection-detail').textContent=!streamAvailable?'ADB hoạt động · thiếu scrcpy':reconnectTarget?'Tự kết nối Wi-Fi: '+reconnectTarget:ready?'ADB đã cấp quyền':'Chờ thiết bị / cấp quyền';
 if(!data.catalog_ready.includes(device))clearCatalog();
 $('ready').textContent=data.devices.filter(d=>d.state==='device').length+' sẵn sàng';$('waiting').textContent=data.devices.filter(d=>d.state==='unauthorized').length+' chờ cấp quyền';
 sessions=data.sessions;renderSessions();if(data.messages.length)status(data.messages.join('\n'));controls()
 }catch(e){if(generation===revision){setDevice(device,false);streamAvailable=false;clearCatalog();$('connection-detail').textContent='Không thể kiểm tra ADB';status(e)}}finally{polling=false}}
async function launch(pkg){if(!pkg||!ready||!streamAvailable||(pkg!==desktop&&!apps.some(a=>a.package===pkg)))return;const serial=device,epoch=deviceEpoch;await action(async()=>{if(serial!==device||epoch!==deviceEpoch||!ready)return;status(await invoke('launch',{serial,package:pkg,profile:$('profile').value,audioMode:$('audio-mode').value,codec:$('codec').value}));await refresh()})}
$('device').onchange=()=>{if(busy){$('device').value=device;return}revision++;setDevice($('device').value,false);refresh()};
$('refresh').onclick=()=>{if(!busy)return refresh()};$('sync').onclick=()=>action(async()=>{
 const serial=device,epoch=deviceEpoch;if(!ready)return;clearCatalog();status('Đang đồng bộ ứng dụng…');
 const rows=await invoke('sync_apps',{serial});
 if(serial===device&&epoch===deviceEpoch&&ready){apps=rows;appRows();status(rows.length+' ứng dụng đã đồng bộ.')}
});
$('desktop').onclick=()=>launch(desktop);$('open').onclick=()=>launch(selected);$('search').oninput=appRows;
$('reconnect').onclick=()=>action(async()=>{await invoke('audio',{serial:device,mode:$('audio-mode').value,codec:$('codec').value});status('Đã yêu cầu cập nhật âm thanh.');await refresh()});
$('diagnostics').onclick=()=>action(async()=>status(await invoke('diagnostics',{serial:device})));
$('host-check').onclick=()=>action(async()=>status(await invoke('host_check')));
$('stop-reconnect').onclick=()=>action(async()=>{await invoke('stop_reconnect');reconnectTarget='';status('Đã tắt tự kết nối Wi-Fi.');await refresh()});
for(const name of ['apps','sessions'])$('tab-'+name).onclick=()=>{for(const n of ['apps','sessions']){$(n+'-view').hidden=n!==name;$('tab-'+n).classList.toggle('selected',n===name)}$('search').hidden=name!=='apps';controls()};
for(const name of ['pair','wifi'])$(name).onclick=()=>{pairing=name==='pair';$('wifi-title').textContent=pairing?'Ghép cặp Wi-Fi':'Kết nối Wi-Fi';$('code-field').hidden=!pairing;$('auto-field').hidden=pairing;$('auto-reconnect').checked=false;$('code').value='';$('wifi-dialog').showModal()};
$('wifi-cancel').onclick=()=>$('wifi-dialog').close();$('wifi-confirm').onclick=()=>action(async()=>{const result=await invoke('wifi',{address:$('address').value,code:pairing?$('code').value:null,autoReconnect:!pairing&&$('auto-reconnect').checked});status(result.message);$('code').value='';$('wifi-dialog').close();await refresh()});
function finderValid(ctx){return ready&&$('finder-dialog').open&&ctx.serial===device&&ctx.serial===finderSerial&&ctx.deviceEpoch===deviceEpoch&&ctx.deviceEpoch===finderDeviceEpoch&&ctx.epoch===finderEpoch}
async function files(){
 const ctx={serial:finderSerial,deviceEpoch:finderDeviceEpoch,epoch:++finderEpoch,parts:[...parts]};
 if(!finderValid(ctx))return;
 $('folder').textContent=ctx.serial+' · '+(ctx.parts.join(' / ')||'Thư mục chia sẻ');
 const panel=$('files');panel.replaceChildren();
 const entries=ctx.parts.length?await invoke('list_files',{serial:ctx.serial,parts:ctx.parts}):['Download','Documents','DCIM','Pictures','Movies','Music'].map(name=>({name,directory:true}));
 if(!finderValid(ctx))return;
 for(const e of entries){
    const b=node('button',(e.directory?'▸ ':'↓ ')+e.name);
    b.onclick=()=>{if(!finderValid(ctx))return;return action(async()=>{
        if(!finderValid(ctx))return;
        const next=[...ctx.parts,e.name];
        if(e.directory){parts=next;await files()}
        else{const result=await invoke('download_file',{serial:ctx.serial,parts:next});if(finderValid(ctx))status(result)}
    })};
    panel.append(b)
 }
}
$('finder').onclick=()=>action(async()=>{if(!ready)return;invalidateFinder();finderSerial=device;finderDeviceEpoch=deviceEpoch;$('finder-dialog').showModal();await files()});
$('finder-close').onclick=invalidateFinder;
$('finder-dialog').oncancel=e=>{e.preventDefault();invalidateFinder()};
$('up').onclick=()=>action(async()=>{if(!ready||finderSerial!==device||finderDeviceEpoch!==deviceEpoch||!$('finder-dialog').open)return;parts.pop();await files()});
controls();refresh();setInterval(()=>{if(!busy)refresh()},2500);
