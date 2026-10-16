export const S={user:null,users:[],token:sessionStorage.getItem('teaching_token')||'',navigate:()=>{},route:'',health:null};
export const h=(v)=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export const json=(v)=>h(JSON.stringify(v??{},null,2));
export const arr=v=>Array.isArray(v)?v:[];
export const roleName=v=>({teacher:'授课教师',reviewer:'案例审核',student:'学生',admin:'系统管理员'}[v]||v);
export const modeName=v=>({discussion:'案例研讨',focused:'专项实践',roles:'综合分岗'}[v]||v);
export const statusName=v=>({draft:'草稿',confirmed:'分析已确认',review:'审核 / 复盘中',approved:'已审定',active:'实践中',paused:'已暂停',completed:'已结课',pending:'待核对',rejected:'已退回'}[v]||v);
export const badge=v=>`<span class="badge ${h(v)}">${h(statusName(v))}</span>`;
export const name=id=>S.users.find(x=>x.id===id)?.name||id;
export const date=v=>v?new Date(v).toLocaleString('zh-CN',{hour12:false}):'—';
export const btn=(label,action,cls='',extra='')=>`<button type="button" class="${cls}" data-action="${action}" ${extra}>${label}</button>`;
export const empty=(title,text='')=>`<div class="empty"><span class="empty-symbol">◇</span><h3>${h(title)}</h3><p>${h(text)}</p></div>`;
export const field=(label,name,value='',type='text',extra='')=>`<label class="field"><span>${label}</span><input name="${h(name)}" type="${type}" value="${h(value)}" ${extra}></label>`;
export const area=(label,name,value='',extra='')=>`<label class="field"><span>${label}</span><textarea name="${h(name)}" ${extra}>${h(value)}</textarea></label>`;
export const select=(label,name,options,value,extra='')=>`<label class="field"><span>${label}</span><select name="${h(name)}" ${extra}>${options.map(([v,t])=>`<option value="${h(v)}" ${v===value?'selected':''}>${h(t)}</option>`).join('')}</select></label>`;
export const modeOptions=[['discussion','案例研讨'],['focused','专项实践'],['roles','综合分岗']];
export function textBlock(value){return `<div class="prose">${h(typeof value==='object'?JSON.stringify(value,null,2):value||'暂未填写')}</div>`;}
const pendingWrites=new Map();
export async function api(path,{method='GET',body,raw=false,key,...rest}={}){
 const headers={...(S.token?{Authorization:`Bearer ${S.token}`}:{})};
 let fingerprint='';
 if(body&&!(body instanceof FormData)){headers['Content-Type']='application/json';body=JSON.stringify(body);}
 if(method!=='GET'){
  const signature=body instanceof FormData?[...body.entries()].map(([k,v])=>k+':'+(v instanceof File?v.name+':'+v.size+':'+v.lastModified:v)).join('|'):body||'';
  fingerprint=[S.user?.id||'',method,path,signature].join('::');
  const requestKey=key||pendingWrites.get(fingerprint)||crypto.randomUUID();pendingWrites.set(fingerprint,requestKey);headers['Idempotency-Key']=requestKey;
 }
 let r;try{r=await fetch('/api'+path,{method,body,headers,...rest});}catch{throw new Error('连接未完成，请保留当前输入并重试。相同内容将复用请求标识，避免重复提交。');}
 if(!r.ok){if(fingerprint)pendingWrites.delete(fingerprint);let e;try{e=await r.json()}catch{e={detail:r.statusText}}if(r.status===401&&S.user){S.token='';S.user=null;sessionStorage.removeItem('teaching_token');S.navigate('#/login');}const detail=e.detail||e;throw new Error(typeof detail==='string'?detail:Array.isArray(detail)?detail.map(x=>typeof x==='string'?x:x.msg||JSON.stringify(x)).join('；'):detail.items?[detail.message,...detail.items].join('\n'):JSON.stringify(detail));}
 const result=raw?r:r.status===204?null:await r.json();if(fingerprint)pendingWrites.delete(fingerprint);return result;
}

export function toast(msg,error=false){const el=document.getElementById('toast');el.textContent=msg;el.className=error?'visible error':'visible';clearTimeout(toast.timer);toast.timer=setTimeout(()=>el.className='',6500);}
export function onAction(root,action,fn){root.querySelectorAll(`[data-action="${action}"]`).forEach(el=>el.addEventListener('click',()=>run(el,()=>fn(el))));}
export async function run(button,fn){if(button?.disabled)return;const label=button?.textContent;if(button){button.disabled=true;button.setAttribute('aria-busy','true');}try{return await fn()}catch(e){toast(e.message,true);const d=document.querySelector('dialog[open] .form-error');if(d){d.textContent=e.message;d.hidden=false;}}finally{if(button?.isConnected){button.disabled=false;button.removeAttribute('aria-busy');}}}
export async function save(path,body,msg='已保存',method='POST'){const result=await api(path,{method,body});toast(msg);return result;}
export function formData(form){return Object.fromEntries(new FormData(form));}
export function modal(title,body,onSubmit,{submit='保存',wide=false}={}){const d=document.getElementById('dialog');d.innerHTML=`<form><header><div><p class="eyebrow">应急案例教研</p><h2>${h(title)}</h2></div><button type="button" class="icon-button" data-close aria-label="关闭">×</button></header><div class="dialog-body">${body}<p class="form-error" role="alert" hidden></p></div><footer><button type="button" data-close>取消</button>${onSubmit?`<button class="primary" type="submit">${h(submit)}</button>`:''}</footer></form>`;d.classList.toggle('wide',wide);d.querySelectorAll('[data-close]').forEach(b=>b.onclick=()=>d.close());d.querySelector('form').onsubmit=e=>{e.preventDefault();run(d.querySelector('[type=submit]'),async()=>{await onSubmit(formData(e.target),e.target);d.close();});};if(!d.open)d.showModal();return d;}
export async function download(path,filename,method='GET'){const r=await api(path,{raw:true,method});const blob=await r.blob();const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);toast('文件已生成，请查看下载');}
export function showJSON(title,obj){modal(title,`<pre class="json-box">${json(obj)}</pre>`,null,{wide:true});}
export function refresh(){return S.navigate(location.hash||'#/home',true);}
export function formBind(root,id,fn){const form=root.querySelector(id);if(form)form.onsubmit=e=>{e.preventDefault();run(form.querySelector('[type=submit]'),()=>fn(formData(form),form));};}
export const stepper=(items,current)=>`<div class="stepper">${items.map((x,i)=>`<div class="step ${i===current?'current':i<current?'done':''}"><i>${i<current?'✓':i+1}</i><span>${h(x)}</span></div>`).join('')}</div>`;
