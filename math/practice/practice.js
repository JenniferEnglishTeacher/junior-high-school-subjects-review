(function(){
const groups=[...document.querySelectorAll('.q[data-ans],.opts.sub[data-ans]')];
function upd(){const d=groups.filter(g=>g.dataset.picked);const c=d.filter(g=>g.dataset.picked===g.dataset.ans).length;
 const a=document.getElementById('done'),b=document.getElementById('right');if(a)a.textContent=d.length;if(b)b.textContent=c;}
groups.forEach(g=>{const box=g.classList.contains('opts')?g:g.querySelector('.opts');if(!box)return;
 box.querySelectorAll('.opt').forEach(btn=>btn.addEventListener('click',()=>{
  if(g.dataset.picked)return;const k=btn.dataset.k,ans=g.dataset.ans;g.dataset.picked=k;box.classList.add('done');
  btn.classList.add(k===ans?'good':'bad');const r=box.querySelector('.opt[data-k="'+ans+'"]');if(r)r.classList.add('good');
  const v=document.createElement('span');v.className='verdict '+(k===ans?'ok':'no');v.textContent=k===ans?'答對了！':'正確答案 ('+ans+')';box.appendChild(v);
  const q=g.closest('.q');if(q&&!g.classList.contains('opts')){q.classList.add(k===ans?'correct':'incorrect');}
  if(q&&k!==ans){const s=q.querySelector('details.sol');if(s)s.open=true;}
  upd();}));});
upd();
})();
