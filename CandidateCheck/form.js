const byId = id => document.getElementById(id);
const form = document.forms[0], thread = byId('thread');
const keys = ['name','email','phone','address'];
const original = Object.fromEntries(keys.map(k=>[k,byId(k).value]));
const touched = new Set();
thread.scrollTop = thread.scrollHeight;
let version=0, timer;
function display(k, status, reason) {
  const el=byId(k), blank=!el.value.trim();
  let label='Pending', state='neutral', hint='';
  if (status==='Valid' || (saved.includes(k) && el.value===original[k])) {
    label='✓ Valid'; state='valid';
  } else if (status==='Unusual') {
    label='Confirm spelling'; state='warn'; hint=reason;
    if(k==='phone') label='Confirm number';
  } else if(!blank || reviewed || touched.has(k)) {
    label='Needs correction'; state='error';
    hint= status==='Missing' ? 'This field is required.' : reason;
  }
  byId('row-'+k).dataset.state=state;
  byId(k+'-state').textContent=label;
  byId(k+'-hint').textContent=hint;
  el.setAttribute('aria-invalid',String(state==='error'));
}
async function validate(ticket) {
  const payload=new URLSearchParams();
  payload.set('token',form.elements.token.value);
  keys.forEach(k=>payload.set(k,byId(k).value));
  try {
    const res=await fetch('/check',{method:'POST',body:payload});
    if(!res.ok) throw Error();
    const checks=await res.json();
    if(ticket!==version) return;
    keys.forEach(k=>display(k,...checks[k]));
    const count=document.querySelectorAll('section[data-state=valid]').length;
    byId('count').textContent=count+' of 4 valid';
    byId('bar').style.width=count*25+'%';
  } catch {
    if(ticket===version) byId('count').textContent='Checks unavailable · Reload';
  }
}
for(const k of keys) {
  byId(k).oninput=()=>{
    touched.add(k);
    byId(k+'-state').textContent='Checking…';
    byId('row-'+k).dataset.state='neutral';
    byId(k+'-hint').textContent='';
    clearTimeout(timer); const ticket=++version;
    timer=setTimeout(()=>validate(ticket),220);
  };
  byId(k).onkeydown=e=>{
    if(e.key==='Enter' && k!=='address'){
      e.preventDefault(); byId(keys[keys.indexOf(k)+1]).focus();
    }
  };
}
byId('fresh').onclick=e=>{
  if(keys.some(k=>byId(k).value) && !confirm('Start a blank candidate? Unsaved entries will be cleared.')) e.preventDefault();
};
validate(version);
