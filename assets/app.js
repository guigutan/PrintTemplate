const sections=[...document.querySelectorAll('.spec-section')];
const links=[...document.querySelectorAll('[data-nav]')];
const search=document.querySelector('#search');
const results=document.querySelector('#results');
function filter(){
  const q=search.value.trim().toLocaleLowerCase();
  const terms=q.split(/\s+/).filter(Boolean);
  let count=0;
  sections.forEach((section,i)=>{
    const match=terms.every(t=>section.textContent.toLocaleLowerCase().includes(t));
    section.hidden=!match; links[i].hidden=!match;
    if(match) count++;
  });
  document.querySelector('#overview').hidden=Boolean(q);
  results.textContent=q ? (count ? `找到 ${count} 个相关章节 · 清空搜索可查看完整规范` : '没有匹配章节，请尝试“字体”“content”或“时间”。') : '';
}
search.addEventListener('input',filter);
document.addEventListener('keydown',e=>{
  if(e.key==='/'&&!['INPUT','TEXTAREA'].includes(document.activeElement.tagName)) {e.preventDefault();search.focus();}
  if(e.key==='Escape'&&document.activeElement===search){search.value='';filter();search.blur();}
});
document.querySelectorAll('.copy').forEach(button=>button.addEventListener('click',async()=>{
  const text=button.parentElement.nextElementSibling.textContent;
  try{
    if(navigator.clipboard&&window.isSecureContext) await navigator.clipboard.writeText(text);
    else {
      const area=document.createElement('textarea');area.value=text;area.style.position='fixed';area.style.opacity='0';document.body.append(area);area.select();
      const ok=document.execCommand('copy');area.remove();if(!ok)throw Error('copy');
    }
    button.textContent='已复制';
  }catch{button.textContent='请选择代码复制';}
  setTimeout(()=>button.textContent='复制',2000);
}));
const observer=new IntersectionObserver(entries=>{
  const visible=entries.filter(e=>e.isIntersecting).sort((a,b)=>a.boundingClientRect.top-b.boundingClientRect.top);
  if(visible.length)links.forEach(a=>{const active=a.dataset.nav===visible[0].target.id;a.classList.toggle('active',active);if(active)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current');});
},{rootMargin:'-90px 0px -60% 0px'});
sections.forEach(s=>observer.observe(s));
document.querySelector('#top').addEventListener('click',()=>window.scrollTo({top:0,behavior:'smooth'}));
