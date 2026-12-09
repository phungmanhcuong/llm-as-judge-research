(()=>{
  const u=document.querySelector('user-query'); const q=u?u.textContent:'';
  const mark=q.match(/JOB (llj_[A-Za-z0-9_-]+)\./);
  if(!mark) return 'SKIP';                       // not a chat this task opened: read nothing from it
  const r=[...document.querySelectorAll('model-response')]; if(!r.length) return 'KEY '+mark[1]+' | NO-REPLY';
  const m=r[r.length-1]; const mc=m.querySelector('message-content')||m; const out=[];
  const walk=(el)=>{
    for(const n of el.childNodes){
      if(n.nodeType===3){const t=n.textContent.trim(); if(t) out.push(t); continue;}
      if(n.nodeType!==1) continue;
      const tag=n.tagName.toLowerCase();
      if(tag==='button'||tag==='mat-icon'||tag==='style'||tag==='script') continue;
      if(tag==='pre'){out.push('```'); out.push(n.textContent.replace(/\n+$/,'')); out.push('```'); continue;}
      if(tag==='table'){for(const tr of n.querySelectorAll('tr')) out.push([...tr.children].map(c=>c.textContent.replace(/\s+/g,' ').trim()).join('\t')); out.push(''); continue;}
      if(/^(p|li|h[1-6]|blockquote)$/.test(tag)){
        const t=n.textContent.replace(/[ \t]+/g,' ').trim();
        if(t) out.push((tag==='li'?'- ':'')+(/^h\d$/.test(tag)?'#'.repeat(+tag[1])+' ':'')+t);
        continue;}
      walk(n);
    }
  };
  walk(mc);
  const pk=(document.querySelector('button[aria-label^="Open mode picker"]')||{}).ariaLabel||'?';
  const ban=/a different model was used/i.test(document.body.textContent)?'FALLBACK-BANNER':'no-banner';
  const busy=!!document.querySelector('button[aria-label*="Stop"]');
  return 'KEY '+mark[1]+' | PICKER '+pk.replace('Open mode picker, ','')+' | '+ban+' | busy='+busy+' | len='+mc.textContent.length+'\n'+out.join('\n');
})()
