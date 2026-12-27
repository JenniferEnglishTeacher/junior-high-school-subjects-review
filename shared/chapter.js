/* 各科章節頁共用：影片點擊播放、作答批改、引導解題、錯題 DOCX、目錄搜尋 */
(function(){
const $$=(s,r=document)=>[...r.querySelectorAll(s)];
// 影片：點縮圖才載入播放器，手機不會一次載很多影片
$$('.play').forEach(b=>b.addEventListener('click',()=>{const d=document.createElement('div');d.className='frame';
  const f=document.createElement('iframe');f.src='https://www.youtube.com/embed/'+b.dataset.v+'?autoplay=1&rel=0';f.title=b.getAttribute('aria-label');
  f.allow='autoplay; encrypted-media; picture-in-picture; fullscreen';f.allowFullscreen=true;f.referrerPolicy='strict-origin-when-cross-origin';d.append(f);b.replaceWith(d)}));
// 目錄搜尋
const find=document.getElementById('find');
if(find)find.addEventListener('input',()=>{const k=find.value.trim().toLowerCase();
  $$('.ch').forEach(a=>a.hidden=!!k&&!(a.dataset.s+a.textContent).toLowerCase().includes(k));
  $$('.grp').forEach(g=>g.hidden=!$$('.ch',g).some(a=>!a.hidden))});
// 引導解題
$$('.gsteps').forEach(box=>{const steps=JSON.parse(box.dataset.steps);let i=0;const esc=s=>String(s).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
  (function show(){if(i>=steps.length){box.insertAdjacentHTML('beforeend',`<div class="gdone">✅ 步驟都想出來了！${box.closest('article.pq')?'自己完整算一次，再打開答案核對。':'現在回到下面的選項作答吧。'}</div>`);return}
    const [ask,ch,ok,hint,res]=steps[i];const ord=ch.map((_,k)=>k).sort(()=>Math.random()-.5);
    const d=document.createElement('div');d.className='gstep';
    d.innerHTML=`<div class="ask"><b>步驟 ${i+1}／${steps.length}</b>　${esc(ask)}</div><div class="gchoices">${ord.map(k=>`<button type="button" data-k="${k}">${esc(ch[k])}</button>`).join('')}</div><div class="ghint" hidden></div>`;
    box.append(d);
    d.querySelector('.gchoices').addEventListener('click',ev=>{const b=ev.target.closest('button');if(!b||d.dataset.done)return;const h=d.querySelector('.ghint');
      if(+b.dataset.k===ok){b.classList.add('yes');d.dataset.done=1;h.hidden=true;d.insertAdjacentHTML('beforeend',`<div class="gres">✏️ ${esc(res)}</div>`);i++;setTimeout(show,250)}
      else{b.classList.add('no');h.hidden=false;h.textContent='💡 再想想：'+(hint||'回題目找線索。')}})})()});
// 作答
const qs=$$('article.q'),score=document.getElementById('score'),docx=document.getElementById('docx');if(!score)return;
function upd(){const d=qs.filter(q=>q.dataset.pick),r=d.filter(q=>q.dataset.pick===q.dataset.ans).length;
  score.textContent=`已作答 ${d.length} / ${qs.length}　答對 ${r} 題`;docx.hidden=!d.length;docx.textContent=d.length-r?`下載 ${d.length-r} 題錯題詳解 DOCX`:'下載作答紀錄 DOCX'}
qs.forEach(q=>q.addEventListener('click',ev=>{const b=ev.target.closest('.opt');if(!b||q.dataset.pick)return;const ans=q.dataset.ans,ok=b.dataset.k===ans;
  q.dataset.pick=b.dataset.k;q.classList.add('done',ok?'right':'miss');if(!ok)b.classList.add('bad');q.querySelector(`.opt[data-k="${ans}"]`).classList.add('good');
  q.querySelector('.ans').textContent=ok?`答對了！答案是 (${ans})`:`你選 (${b.dataset.k})，正確答案是 (${ans})`;upd()}));
document.getElementById('reset').addEventListener('click',()=>{qs.forEach(q=>{delete q.dataset.pick;q.classList.remove('done','right','miss');$$('.opt',q).forEach(o=>o.classList.remove('good','bad'))});upd()});
// 圖片轉 PNG（SVG 也可以），放進 DOCX
async function png(img){await img.decode().catch(()=>{});const w=img.naturalWidth||800,h=img.naturalHeight||500;const c=document.createElement('canvas');c.width=w;c.height=h;
  const g=c.getContext('2d');g.fillStyle='#fff';g.fillRect(0,0,w,h);g.drawImage(img,0,0,w,h);const b=await new Promise(r=>c.toBlob(r,'image/png'));return{data:new Uint8Array(await b.arrayBuffer()),width:w,height:h}}
const txt=n=>n?n.innerText.trim():'';
docx.addEventListener('click',async()=>{const t=docx.textContent;docx.disabled=true;docx.textContent='產生中…';
  try{const miss=qs.filter(q=>q.dataset.pick&&q.dataset.pick!==q.dataset.ans),items=[];
    for(const q of miss){const o=k=>{const b=q.querySelector(`.opt[data-k="${k}"]`),s=b.querySelectorAll('span');return `(${k})`+(s.length>1?' '+s[1].innerText.trim():'')};
      const images=[];for(const im of $$('img',q)){im.loading='eager';try{images.push(await png(im))}catch(e){console.warn('圖片略過',im.src)}}
      const stem=q.querySelector('.stem'),opt=$$('.opt',q);
      items.push({source:q.querySelector('.src').innerText+(q.querySelector('h3')?'　'+q.querySelector('h3').innerText:''),box:$$('.context',q).map(txt),
        stem:txt(stem)||'（題目見圖）',options:q.querySelector('.opts.row')?[]:opt.map(b=>o(b.dataset.k)),selected:o(q.dataset.pick),answer:o(q.dataset.ans),
        explanation:$$('.fb>p:not(.ans),.fb>.exp',q).filter((n,i,a)=>a.indexOf(n)===i).map(txt).join('\n')||'詳解見圖',images})}
    const h=document.querySelector('h1').innerText,r=qs.filter(q=>q.dataset.pick===q.dataset.ans).length;
    MistakeDocx.download({title:h+' 錯題詳解',subtitle:document.querySelector('.eyebrow').innerText,meta:[`已作答 ${qs.filter(q=>q.dataset.pick).length} / ${qs.length} 題，答對 ${r} 題`],items,filename:h+' 錯題詳解'})
  }catch(e){console.error(e);alert('DOCX 產生失敗，請再試一次。')}
  docx.disabled=false;docx.textContent=t});
})();
