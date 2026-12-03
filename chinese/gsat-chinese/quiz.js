/* 高中學測國文 三選一引擎：讀取 window.GSAT，網址 ?u=zy01 */
(function(){
const B=window.GSAT;const L='ABC';
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const uid=new URLSearchParams(location.search).get('u')||B.order[0];
const U=B.units[uid]||B.units[B.order[0]];
const gname=B.groups[U.group];
document.title=`${U.title}｜高中學測國文`;
document.getElementById('title').textContent=U.title;
document.getElementById('crumb').textContent=U.title;
document.getElementById('eyebrow').textContent=`高中學測國文 · ${gname}`;
document.getElementById('intro').textContent=`共 ${U.items.length} 題三選一，點選答案立即看詳解（含完整句）。全部作答完會自動下載錯題 DOCX，也可隨時按「下載錯題 DOCX」。`;
const main=document.getElementById('quiz');const state={};const total=U.items.length;let autoDone=false;
const nameEl=document.getElementById('studentName');
try{nameEl.value=localStorage.getItem('jhsStudentName')||''}catch(e){}
const nameOK=()=>nameEl.value.trim().length>0;
function syncName(){const ok=nameOK();document.querySelector('.student').classList.toggle('ok',ok);document.querySelector('.student-hint').textContent=ok?'可以開始作答了！':'輸入姓名後開始作答';main.classList.toggle('locked',!ok);try{localStorage.setItem('jhsStudentName',nameEl.value.trim())}catch(e){}}
nameEl.addEventListener('input',syncName);
const stemHTML=(s,fill)=>{let i=0;const parts=fill?fill.split('／'):[];return esc(s).replace(/（　）/g,()=>{const t=fill?esc(parts[i++]||''):'　';return `<span class="blank${fill?' filled':''}">${t}</span>`})};
let html=`<section class="panel"><div class="section-head"><div><p class="eyebrow">${esc(gname)}</p><h2>${esc(U.title)}</h2></div><span class="sec-score" id="ss">0 / ${total}</span></div>`;
U.items.forEach((q,i)=>{
  html+=`<div class="q" id="q-${i}" data-i="${i}"><div class="q-top"><span class="num">${i+1}</span><div class="stem">${stemHTML(q.stem)}</div></div>
  <div class="opts">${q.opts.map((o,oi)=>`<button class="opt" data-o="${oi}"><span class="L">(${L[oi]})</span><span class="txt">${esc(o)}</span></button>`).join('')}</div>
  <div class="fb"><div class="ans"></div><div class="exp">💡 ${esc(q.exp).replace(/\n/g,'<br>')}</div></div></div>`});
html+='</section>';main.innerHTML=html;
main.addEventListener('click',e=>{const b=e.target.closest('.opt');if(!b)return;const card=b.closest('.q');const i=+card.dataset.i;if(state[i]!==undefined)return;
  if(!nameOK()){nameEl.focus();nameEl.scrollIntoView({behavior:'smooth',block:'center'});return}
  const q=U.items[i];const pick=+b.dataset.o;state[i]=pick;const ok=pick===q.ans;
  card.classList.add('done',ok?'correct':'incorrect');b.classList.add(ok?'good':'bad');card.querySelector(`[data-o="${q.ans}"]`).classList.add('good');
  card.querySelector('.stem').innerHTML=stemHTML(q.stem,q.opts[q.ans]);
  card.querySelector('.ans').textContent=ok?`✔ 答對了！答案 (${L[q.ans]}) ${q.opts[q.ans]}`:`✘ 你選 (${L[pick]}) ${q.opts[pick]}，正確答案是 (${L[q.ans]}) ${q.opts[q.ans]}`;
  update()});
function update(){const done=Object.keys(state).length;const right=Object.keys(state).filter(i=>state[i]===U.items[i].ans).length;
  document.getElementById('ss').textContent=`答對 ${right} / ${total}`;
  document.getElementById('score').textContent=`已作答 ${done} / ${total}　答對 ${right}`;
  if(done===total){if(right===total)confetti();if(!autoDone){autoDone=true;setTimeout(download,600)}}}
function confetti(){const em=['🎉','🌸','✨','🎊','⭐'];for(let i=0;i<36;i++){const d=document.createElement('div');d.className='confetti';d.textContent=em[i%em.length];d.style.left=Math.random()*100+'vw';d.style.animationDelay=Math.random()*.8+'s';document.body.appendChild(d);setTimeout(()=>d.remove(),3600)}}
function download(){const items=[];let right=0,done=0;
  U.items.forEach((q,i)=>{const p=state[i];if(p===undefined)return;done++;if(p===q.ans){right++;return}
    items.push({source:`${U.title}　第 ${i+1} 題`,stem:q.stem,options:q.opts.map((o,k)=>`(${L[k]})${o}`),selected:`(${L[p]})${q.opts[p]}`,answer:`(${L[q.ans]})${q.opts[q.ans]}`,explanation:q.exp})});
  const nm=nameEl.value.trim()||'未填姓名';
  MistakeDocx.download({title:`${U.title} 成績與錯題詳解`,subtitle:'高中學測國文 · '+gname,meta:[`學生：${nm}`,`成績：已作答 ${done} / ${total} 題，答對 ${right} 題（${done?Math.round(right/done*100):0} 分）`],items,filename:`學測國文_${U.title}_${nm}`})}
document.getElementById('dl').addEventListener('click',download);
document.getElementById('reset').addEventListener('click',()=>{if(!confirm('確定要清除所有作答紀錄重新開始？'))return;for(const k in state)delete state[k];autoDone=false;
  document.querySelectorAll('.q').forEach((c,i)=>{c.classList.remove('done','correct','incorrect');c.querySelectorAll('.opt').forEach(o=>o.classList.remove('good','bad'));c.querySelector('.stem').innerHTML=stemHTML(U.items[i].stem)});update();window.scrollTo({top:0,behavior:'smooth'})});
const k=B.order.indexOf(uid);const prev=B.order[k-1],next=B.order[k+1];
document.getElementById('unitnav').innerHTML=(prev?`<a class="back" href="?u=${prev}">← ${esc(B.units[prev].title)}</a>`:'<span></span>')+(next?`<a class="back" href="?u=${next}">${esc(B.units[next].title)} →</a>`:'');
update();syncName();
})();
