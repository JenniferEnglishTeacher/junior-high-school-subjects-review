// 題庫練習卷的引導解題（和 chapter.js 的做法相同）
document.querySelectorAll('.gsteps').forEach(box=>{const steps=JSON.parse(box.dataset.steps);let i=0;const esc=s=>String(s).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
  (function show(){if(i>=steps.length){box.insertAdjacentHTML('beforeend',`<div class="gdone">✅ 步驟都想出來了！${box.closest('.q').querySelector('.opts')?'現在點選項作答吧。':'自己完整算一次，再打開答案核對。'}</div>`);return}
    const [ask,ch,ok,hint,res]=steps[i];const ord=ch.map((_,k)=>k).sort(()=>Math.random()-.5);
    const d=document.createElement('div');d.className='gstep';
    d.innerHTML=`<div class="ask"><b>步驟 ${i+1}／${steps.length}</b>　${esc(ask)}</div><div class="gchoices">${ord.map(k=>`<button type="button" data-k="${k}">${esc(ch[k])}</button>`).join('')}</div><div class="ghint" hidden></div>`;
    box.append(d);
    d.querySelector('.gchoices').addEventListener('click',ev=>{const b=ev.target.closest('button');if(!b||d.dataset.done)return;const h=d.querySelector('.ghint');
      if(+b.dataset.k===ok){b.classList.add('yes');d.dataset.done=1;h.hidden=true;d.insertAdjacentHTML('beforeend',`<div class="gres">✏️ ${esc(res)}</div>`);i++;setTimeout(show,250)}
      else{b.classList.add('no');h.hidden=false;h.textContent='💡 再想想：'+(hint||'回題目找線索。')}})})()});
