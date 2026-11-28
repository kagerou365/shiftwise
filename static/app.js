'use strict';
const $ = id => document.getElementById(id);
const key='shiftwise-roster-v1';
let shifts=[], editing=-1, busy=false;
function validSavedShift(s){
  if(!s || typeof s.name!=='string' || !s.name.trim() || s.name.length>80 || /[\u0000-\u001f]/.test(s.name))return false;
  if(typeof s.day!=='string' || !/^\d{4}-\d{2}-\d{2}$/.test(s.day))return false;
  const d=new Date(s.day+'T00:00:00Z');
  if(!Number.isFinite(d.getTime()) || d.toISOString().slice(0,10)!==s.day)return false;
  const time=/^(?:[01]\d|2[0-3]):[0-5]\d(?::00)?$/;
  if(!time.test(s.start) || !time.test(s.end))return false;
  const minute=t=>Number(t.slice(0,2))*60+Number(t.slice(3,5));
  const start=minute(s.start), end=minute(s.end), gross=(end-start+1440)%1440;
  return Number.isInteger(s.break_minutes) && s.break_minutes>=0 && s.break_minutes<gross && s.work_minutes===gross-s.break_minutes && s.overnight===(end<start);
}
try { const saved=JSON.parse(localStorage.getItem(key)||'[]'); if(Array.isArray(saved)) shifts=saved.filter(validSavedShift).slice(0,500); } catch(e){}
function today(){ const d=new Date();return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`; }
$('day').value=today();
function notify(message,error=false){$('notice').textContent=message;$('notice').classList.toggle('error',error);}
function save(){try{localStorage.setItem(key,JSON.stringify(shifts));}catch(e){notify('Browser storage unavailable; export before leaving.',true);}}
function render(){
  $('count').textContent=shifts.length;
  $('hours').textContent=(shifts.reduce((sum,s)=>sum+s.work_minutes,0)/60).toFixed(2)+' h';
  $('people').textContent=new Set(shifts.map(s=>s.name.toLowerCase())).size;
  $('rowcount').textContent=`${shifts.length} ${shifts.length===1?'entry':'entries'}`;
  $('empty').hidden=shifts.length>0; $('export').disabled=busy||!shifts.length; $('clear').disabled=busy||!shifts.length; $('demo').disabled=busy;
  $('rows').replaceChildren();
  shifts.forEach((s,i)=>{
    const tr=document.createElement('tr');
    [s.name,s.day,s.start.slice(0,5),s.end.slice(0,5)+(s.overnight?' (+1)':''),s.break_minutes+' min',(s.work_minutes/60).toFixed(2)+' h'].forEach(v=>{const td=document.createElement('td');td.textContent=v;tr.append(td);});
    const cell=document.createElement('td');
    [['Edit',()=>edit(i)],['Delete',()=>{if(editing!==-1)reset();shifts.splice(i,1);save();render();notify('Shift removed.');}]].forEach(([label,action])=>{const b=document.createElement('button');b.type='button';b.textContent=label;b.className=label==='Delete'?'remove':'';b.disabled=busy;b.setAttribute('aria-label',label+' '+s.name+' '+s.day);b.addEventListener('click',action);cell.append(b);});
    tr.append(cell);$('rows').append(tr);
  });
  $('add').disabled=busy; $('cancel').disabled=busy;
}
function reset(){editing=-1;$('form-title').textContent='Add a shift';$('add').textContent='+ Add shift';$('cancel').hidden=true;$('name').value='';$('day').value=today();$('start').value='08:00';$('end').value='17:00';$('break').value=30;}
function edit(i){editing=i;const s=shifts[i];$('name').value=s.name;$('day').value=s.day;$('start').value=s.start.slice(0,5);$('end').value=s.end.slice(0,5);$('break').value=s.break_minutes;$('form-title').textContent='Edit shift';$('add').textContent='Save changes';$('cancel').hidden=false;$('name').focus();notify('Editing selected shift.');}
async function post(path,data){const r=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});if(!r.ok){let d;try{d=(await r.json()).detail;}catch(e){}throw new Error(typeof d==='string'?d:'Invalid input or server error. Check your details.');}return r;}
$('shift-form').addEventListener('submit',async e=>{e.preventDefault();if(busy)return;if(editing<0&&shifts.length>=500){notify('Maximum 500 shifts.',true);return;}busy=true;render();try{const data={name:$('name').value,day:$('day').value,start:$('start').value,end:$('end').value,break_minutes:Number($('break').value)};const r=await post('/api/calculate',data);const s=await r.json();const wasEditing=editing>=0;if(wasEditing)shifts[editing]=s;else shifts.push(s);reset();notify(wasEditing?'Shift updated.':'Shift added.');save();}catch(e){notify(e.message,true);}finally{busy=false;render();}});
$('cancel').addEventListener('click',()=>{reset();notify('Edit cancelled.');});
$('clear').addEventListener('click',()=>{if(confirm('Remove all shifts from this browser?')){shifts=[];reset();save();render();notify('Roster cleared.');}});
$('demo').addEventListener('click',async()=>{if(busy)return;if(shifts.length>497){notify('Not enough room for sample shifts.',true);return;}busy=true;render();try{const samples=[{name:'Alex Smith',day:today(),start:'08:00',end:'17:00',break_minutes:30},{name:'Jamie Lee',day:today(),start:'09:00',end:'15:30',break_minutes:30},{name:'Taylor Morgan',day:today(),start:'22:00',end:'06:00',break_minutes:30}];const rows=await Promise.all(samples.map(async s=>(await post('/api/calculate',s)).json()));shifts.push(...rows);notify('Three fictional shifts added.');save();}catch(e){notify(e.message,true);}finally{busy=false;render();}});
$('export').addEventListener('click',async()=>{if(busy)return;busy=true;render();try{const r=await post('/api/export',{shifts:shifts.map(({name,day,start,end,break_minutes})=>({name,day,start,end,break_minutes}))});const url=URL.createObjectURL(await r.blob());const a=document.createElement('a');a.href=url;a.download='shift-roster.xlsx';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);notify('Excel file generated.');}catch(e){notify(e.message,true);}finally{busy=false;render();}});
function setTheme(dark){document.documentElement.dataset.theme=dark?'dark':'light';$('theme').textContent=dark?'☀ Light mode':'◐ Dark mode';$('theme').setAttribute('aria-pressed',String(dark));}
setTheme(document.cookie.split('; ').includes('shiftwise_theme=dark'));
$('theme').addEventListener('click',()=>{const dark=document.documentElement.dataset.theme!=='dark';document.cookie=`shiftwise_theme=${dark?'dark':'light'}; Path=/; Max-Age=31536000; SameSite=Lax${location.protocol==='https:'?'; Secure':''}`;setTheme(dark);});
render();
