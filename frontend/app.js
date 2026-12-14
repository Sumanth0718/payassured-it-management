const app=document.querySelector('#app');
const escape=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const title=k=>({assigned_employee_id:'Assigned employee',employee_id:'Employee ID',asset_code:'Asset ID',auto_renewal:'Auto-renewal',sort:'Sort by'}[k]) || k.replaceAll('_',' ').replace(/^./,x=>x.toUpperCase());
const money=v=>Number(v).toLocaleString('en-IN',{style:'currency',currency:'INR',maximumFractionDigits:2});
const fields={
 employees:'employee_name employee_id email department employment_status',
 assets:'asset_name asset_code asset_category brand model serial_number purchase_date purchase_price warranty_expiry_date asset_status notes',
 subscriptions:'subscription_name service_provider subscription_category subscription_cost billing_cycle subscription_start_date next_renewal_date total_licenses used_licenses subscription_status auto_renewal notes'
};
const options={
 employment_status:['Active','Inactive'],asset_category:['Laptop','Desktop','Mobile Phone','Monitor','Networking Equipment','Accessories','Other'],
 asset_status:['Available','Under Maintenance','Retired'],subscription_category:['Productivity Software','Cloud Infrastructure','Artificial Intelligence','Developer Tools','Security','Domain and Hosting','Communication','Other'],
 billing_cycle:['Monthly','Quarterly','Half-Yearly','Yearly'],subscription_status:['Active','Expired','Cancelled'],auto_renewal:['false','true']
};
const names={employees:'Employee',assets:'Asset',subscriptions:'Subscription'};
const choices=(list,current)=>list.map(v=>'<option '+(String(v)===String(current)?'selected':'')+' value="'+escape(v)+'">'+escape(v==='true'?'Yes':v==='false'?'No':v==='purchase_date'?'Purchase date':v==='purchase_price'?'Purchase price':v==='asc'?'Ascending':v==='desc'?'Descending':v)+'</option>').join('');
async function api(path,method='GET',body){
 const r=await fetch('/api/'+path,{method,headers:{'Content-Type':'application/json'},body:body&&JSON.stringify(body)});
 if(!r.ok){const data=await r.json().catch(()=>({}));throw Error(data.error||'Unable to reach the API.')}
 return r.json();
}
let timer;
function notify(msg){const box=document.querySelector('#toast');box.textContent=msg;clearTimeout(timer);timer=setTimeout(()=>box.textContent='',4500)}
function table(head,rows){return '<div class="tablewrap"><table><thead><tr>'+head.map(h=>'<th>'+escape(h)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(c=>'<tr>'+c.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</tbody></table>'+(!rows.length?'<p>No matching records.</p>':'')+'</div>'}
const link=(t,r,label)=>'<a href="#'+t+'/'+r.id+'">'+escape(label)+'</a>';

function spending(categories) {
  const rows = Object.entries(categories).sort((a,b)=>b[1]-a[1]);
  const peak = Number(rows[0]?.[1]) || 1;
  return '<section><h2>Monthly spend by category</h2>' + (rows.map(([name,value]) =>
    '<div class="line"><span>'+escape(name)+'</span><strong>'+money(value)+'</strong></div>'+
    '<div class="bar"><span style="width:'+100*value/peak+'%"></span></div>'
  ).join('') || 'No active subscriptions.') + '</section>';
}

function distribution(statuses) {
  const palette = {'Assigned':'#9a91ff','Available':'#54e4cc','Under Maintenance':'#ffc276','Retired':'#596682'};
  const total = Object.values(statuses).reduce((a,b)=>a+b,0);
  let edge = 0;
  const slices = [];
  const legend = Object.entries(palette).map(([name,color])=>{
    const start = edge;
    edge += 100*statuses[name]/(total||1);
    slices.push(color+' '+start+'% '+edge+'%');
    return '<div class="line"><span><i style="background:'+color+'"></i>'+name+'</span><strong>'+statuses[name]+'</strong></div>';
  }).join('');
  const fill = total ? 'conic-gradient('+slices.join(',')+')' : '#29334a';
  return '<section><h2>Assets by status</h2><div class="distribution"><div class="ring" style="background:'+fill+'"><div><b>'+total+'</b>Total assets</div></div><div>'+legend+'</div></div></section>';
}

async function overview(app) {
  const [s,e,u]=await Promise.all(['summary','expenses','upcoming-renewals'].map(k=>api('dashboard/'+k)));
  const costs = {monthly_expenses:'Monthly recurring spend',annual_expenses:'Annual recurring spend',purchase_value:'Asset purchase value',unused_monthly_cost:'Unused licenses per month'};
  const counts = {assigned:'Assigned assets',available:'Available assets',maintenance:'Under maintenance',active_subscriptions:'Active subscriptions',unused_licenses:'Unused licenses'};
  const today = new Intl.DateTimeFormat('en-IN',{timeZone:'Asia/Kolkata',dateStyle:'medium'}).format(new Date());
  function upcoming(label,count,headers,rows) {
    return '<section><h2>'+label+' <em>'+count+'</em></h2><small>Next 30 days</small>'+table(headers,rows)+'</section>';
  }
  app.innerHTML = '<div class="heading"><h1>Technology overview</h1><time>'+today+' · IST</time></div>'+
    '<div class="cards">'+Object.entries(costs).map(([key,label])=>'<article><span>'+label+'</span><b>'+money(s[key])+'</b></article>').join('')+'</div>'+
    '<div class="counts">'+Object.entries(counts).map(([key,label])=>'<div><span>'+label+'</span><b>'+s[key]+'</b></div>').join('')+'</div>'+
    '<div class="pair">'+spending(e.categories)+distribution(e.statuses)+'</div>'+
    '<div class="pair">'+upcoming('Upcoming renewals',s.renewals,['Subscription','Renewal date'],u.renewals.map(r=>[link('subscriptions',r,r.subscription_name),escape(r.next_renewal_date)]))+
    upcoming('Expiring warranties',s.warranties,['Asset','Warranty expiry'],u.warranties.map(r=>[link('assets',r,r.asset_name),escape(r.warranty_expiry_date)]))+'</div>';
}
async function listing(app,t){
 const employees=t==='assets'||t==='employees'?await api('employees'):[];
 const filters=t==='assets'?{search:null,category:options.asset_category,status:[...options.asset_status,'Assigned'],assigned_employee_id:employees.map(e=>[e.id,e.employee_name]),sort:['purchase_price','purchase_date'],order:['asc','desc']}:t==='employees'?{department:[...new Set(employees.map(e=>e.department))]}:{status:options.subscription_status,billing_cycle:options.billing_cycle};
 app.innerHTML='<h1>'+title(t)+'</h1><a class="button" href="#'+t+'/new">Add '+names[t].toLowerCase()+'</a><div class="filters">'+Object.entries(filters).map(([k,v])=>'<label>'+title(k)+(v?'<select name="'+k+'"><option value="">Any</option>'+v.map(x=>Array.isArray(x)?'<option value="'+x[0]+'">'+escape(x[1])+'</option>':choices([x])).join('')+'</select>':'<input name="search" placeholder="Name, code or serial">')+'</label>').join('')+'</div><div id="records">Loading…</div>';
 const box=app.querySelector('#records'),controls=app.querySelector('.filters');
 let generation=0;
 async function refresh(){
 const seq=++generation,q=new URLSearchParams();
 controls.querySelectorAll('[name]').forEach(el=>el.value&&q.set(el.name,el.value));
 const rows=await api(t+'?'+q);
 const cols=t==='employees'?fields.employees.split(' '):t==='assets'?'asset_name asset_code asset_category brand purchase_price assigned_employee_id warranty_expiry_date asset_status'.split(' '):'subscription_name service_provider subscription_category subscription_cost billing_cycle next_renewal_date utilization subscription_status'.split(' ');
 if(seq===generation)box.innerHTML=table(cols.map(k=>k==='assigned_employee_id'?'Assigned employee':title(k)),rows.map(r=>cols.map((k,i)=>i===0?link(t,r,r[k]):k==='assigned_employee_id'?escape(employees.find(e=>e.id===r[k])?.employee_name||'—'):k==='utilization'?usage(r):/price|cost/.test(k)?money(r[k]):escape(r[k]))));
 }
 controls.oninput=()=>refresh().catch(e=>notify(e.message));await refresh();
}
const usage=r=>'<span class="'+(Number(r.utilization)<50?'low':'')+'">'+Number(r.utilization).toFixed(1)+'%'+(Number(r.utilization)<50?' · Low':'')+'</span>';
async function detail(app,t,id){
 const fresh=id==='new',r=fresh?{}:await api(t+'/'+id);
 const people=t==='assets'&&!fresh?await api('employees'):[];
 const assigned=t==='employees'&&!fresh?await api('assets?assigned_employee_id='+id):[];
 const keys=fields[t].split(' ');
 function input(k){
 const v=r[k]??'',type=k.includes('date')?'date':k==='email'?'email':/price|cost|licenses/.test(k)?'number':'text';
 if(k==='asset_status'&&v==='Assigned')return '<input disabled value="Assigned">';
 if(options[k])return '<select name="'+k+'">'+choices(options[k],v)+'</select>';
 return '<input name="'+k+'" type="'+type+'" value="'+escape(v)+'" '+(k==='notes'?'':'required')+(type==='number'?' min="'+(k==='used_licenses'?0:k.includes('licenses')?1:0.01)+'" step="'+(k.includes('licenses')?1:0.01)+'"':'')+'>';
 }
 app.innerHTML='<a href="#'+t+'">← '+title(t)+'</a><h1>'+escape(fresh?'New '+names[t].toLowerCase():r[keys[0]])+'</h1>'+
 (!fresh&&t==='subscriptions'?'<section>License utilization · '+usage(r)+' &nbsp; Monthly equivalent · '+money(r.monthly_cost)+' &nbsp; Unused license cost · '+money(r.unused_monthly_cost)+(r.subscription_status==='Active'?' <button id="renew">Renew subscription</button>':'')+'</section>':'')+
 (!fresh&&t==='assets'?'<section><h2>Assignment</h2>'+(r.assigned_employee_id?escape(people.find(e=>e.id===r.assigned_employee_id)?.employee_name)+' <button id="unassign">Unassign</button>':r.asset_status==='Available'?'<select id="owner" aria-label="Active employee">'+people.filter(e=>e.employment_status==='Active').map(e=>'<option value="'+e.id+'">'+escape(e.employee_name)+'</option>').join('')+'</select> <button id="assign">Assign asset</button>':escape(r.asset_status))+'</section>':'')+
 '<form>'+keys.map(k=>'<label>'+title(k)+input(k)+'</label>').join('')+'<div><button>Save '+names[t].toLowerCase()+'</button></div></form>'+
 (t==='employees'&&!fresh?'<h2>Assigned assets</h2>'+table(['Asset','Code'],assigned.map(a=>[link('assets',a,a.asset_name),escape(a.asset_code)])):'');
 const form = app.querySelector('form');
 function validate() {
   const fields = form.elements;
   if (fields.used_licenses) {
     fields.used_licenses.max = fields.total_licenses.value;
     fields.next_renewal_date.min = fields.subscription_start_date.value;
   }
   if (fields.purchase_date) fields.warranty_expiry_date.min = fields.purchase_date.value;
 }
 validate();
 form.oninput = validate;
 form.onsubmit=async ev=>{ev.preventDefault();try{const data=Object.fromEntries(new FormData(ev.target));if('auto_renewal' in data)data.auto_renewal=data.auto_renewal==='true';const saved=await api(t+(fresh?'':'/'+id),fresh?'POST':'PATCH',data);notify('Saved successfully');if(fresh)location.hash=t+'/'+saved.id;else await render()}catch(e){notify(e.message)}};
 for(const action of ['assign','unassign','renew']){const el=app.querySelector('#'+action);if(el)el.onclick=async()=>{el.disabled=true;try{await api(t+'/'+id+'/'+action,'POST',action==='assign'?{employee_id:Number(document.querySelector('#owner').value)}:undefined);notify('Updated successfully');await render()}catch(e){notify(e.message);el.disabled=false}}}
}
async function render(){const [t,id]=(location.hash.slice(1)||'dashboard').split('/');const view=document.createElement('div');app.replaceChildren(view);view.textContent='Loading…';document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('active',a.hash==='#'+t));try{if(t==='dashboard')await overview(view);else if(!Object.hasOwn(fields,t))throw Error('Page not found');else if(id)await detail(view,t,id);else await listing(view,t)}catch(e){view.textContent=e.message}}
window.addEventListener('hashchange',render);render();
