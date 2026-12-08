<script>
document.querySelectorAll('.gsteps').forEach(box=>{
  const steps=JSON.parse(box.dataset.steps);let i=0;
  const esc=s=>String(s).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
  function show(){
    if(i>=steps.length){box.insertAdjacentHTML('beforeend','<div class="gdone">✅ 步驟都想出來了！現在回到下面的選項作答吧。</div>');return}
    const [ask,ch0,ok0,hint,res]=steps[i];const n=i+1;const ord=ch0.map((_,k)=>k).sort(()=>Math.random()-.5);const ch=ord.map(k=>ch0[k]);const ok=ord.indexOf(ok0);
    const d=document.createElement('div');d.className='gstep';
    d.innerHTML=`<div class="ask"><b>步驟 ${n}／${steps.length}</b>　${esc(ask)}</div><div class="gchoices">${ch.map((c,k)=>`<button type="button" data-k="${k}">${esc(c)}</button>`).join('')}</div><div class="ghint" hidden></div>`;
    box.appendChild(d);
    d.querySelector('.gchoices').addEventListener('click',ev=>{const b=ev.target.closest('button');if(!b||d.dataset.done)return;
      if(+b.dataset.k===ok){b.classList.add('yes');d.dataset.done=1;d.querySelectorAll('.gchoices button').forEach(x=>x.disabled=true);
        const h=d.querySelector('.ghint');h.hidden=true;
        d.insertAdjacentHTML('beforeend',`<div class="gres">✏️ ${esc(res)}</div>`);i++;setTimeout(show,250)}
      else{b.classList.add('no');const h=d.querySelector('.ghint');h.hidden=false;h.textContent='💡 再想想：'+hint}});
  }
  show();
});
</script>