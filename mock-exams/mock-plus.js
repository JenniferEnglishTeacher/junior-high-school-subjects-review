/* 模考頁共用功能。用法：MockPlus.init({key, title, filename, tts:true})，需先載入 shared/mistake-docx.js
   - 點選即批改；作答與 ☆ 標記存在本機瀏覽器，重開頁面會保留
   - 題幹裡的表格、資料框加上 data-box，下載 DOCX 時會排成獨立段落
   - 篩選：全部／未作答／答錯／☆ 標記；「重做錯題」只清掉答錯的題目
   - tts：.say 旁有 🔊，滑鼠停留也會朗讀
   - 聽力：.q 或 .intro 內的 <audio>，#playall 依序連續播放 */
(function(){
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
function init(cfg){
 const qs=$$('.q[data-ans]'),N=qs.length,KEY='mock-plus:'+cfg.key;
 let st={a:{},s:{},w:{}};try{st=Object.assign(st,JSON.parse(localStorage.getItem(KEY)||'{}'));}catch(e){}
 const save=()=>{try{localStorage.setItem(KEY,JSON.stringify(st));}catch(e){}};
 const id=q=>q.id.slice(1);
 function upd(){const d=qs.filter(q=>st.a[id(q)]),c=d.filter(q=>st.a[id(q)]===q.dataset.ans).length;
  $('#score').textContent='已作答 '+d.length+'／'+N+'　答對 '+c+(d.length===N?'　答對率 '+Math.round(c*100/N)+'%':'');}
 const optText=(q,k)=>{const o=$('.opt[data-k="'+k+'"]',q),i=$('img',o);return '('+k+') '+(i?'見圖 ('+k+')':o.lastElementChild.textContent);};
 function fillBlank(q,on){const b=document.getElementById('b'+id(q));if(!b)return;b.classList.toggle('ok',on);
  b.textContent=on?$('.opt[data-k="'+q.dataset.ans+'"]',q).lastElementChild.textContent:id(q);}
 function grade(q,k){const ans=q.dataset.ans;q.classList.add('done');if(k)q.classList.add(k===ans?'correct':'incorrect');
  if(k&&k!==ans)$('.opt[data-k="'+k+'"]',q).classList.add('bad');$('.opt[data-k="'+ans+'"]',q).classList.add('good');
  $('.ans',q).textContent=(k?(k===ans?'答對了！':'你選 ('+k+')，'):'')+'正確答案 ('+ans+')';fillBlank(q,true);}
 function clear(q){q.classList.remove('done','correct','incorrect');$$('.opt',q).forEach(b=>b.classList.remove('good','bad'));fillBlank(q,false);delete st.a[id(q)];}
 qs.forEach(q=>{
  $$('.opt',q).forEach(b=>b.addEventListener('click',()=>{if(q.classList.contains('done'))return;st.a[id(q)]=b.dataset.k;save();grade(q,b.dataset.k);upd();}));
  const s=document.createElement('button');s.type='button';s.className='star';$('.q-top',q).append(s);
  const draw=()=>{const on=!!st.s[id(q)];s.textContent=on?'★':'☆';s.classList.toggle('on',on);q.classList.toggle('starred',on);s.title=on?'取消標記':'標記這題（不熟）';s.setAttribute('aria-label',s.title);};
  s.onclick=()=>{if(st.s[id(q)])delete st.s[id(q)];else st.s[id(q)]=1;save();draw();};draw();
  if(st.a[id(q)])grade(q,st.a[id(q)]);});
 // 單字標記：<span data-w="laundry" data-z="洗衣店">
 $$('.gloss [data-w]').forEach(g=>{const w=g.dataset.w,s=document.createElement('button');s.type='button';s.className='star';g.append(s);
  g._draw=()=>{const on=!!st.w[w];s.textContent=on?'★':'☆';s.classList.toggle('on',on);g.classList.toggle('on',on);s.title=on?'取消標記':'標記這個單字';s.setAttribute('aria-label',s.title);};
  s.onclick=()=>{if(st.w[w])delete st.w[w];else st.w[w]=g.dataset.z;save();$$('.gloss [data-w]').forEach(x=>x._draw());};g._draw();});
 // 篩選
 const view=$('#view');
 function show(){const v=view.value,has=q=>v==='all'||(v==='todo'&&!st.a[id(q)])||(v==='wrong'&&st.a[id(q)]&&st.a[id(q)]!==q.dataset.ans)||(v==='star'&&st.s[id(q)]);
  qs.forEach(q=>q.classList.toggle('hide',!has(q)));
  $$('[data-qs]').forEach(p=>p.hidden=!p.dataset.qs.split(',').some(n=>!document.getElementById('q'+n).classList.contains('hide')));
  let n=qs.filter(q=>!q.classList.contains('hide')).length;$('#empty').hidden=n>0;}
 view.onchange=()=>{show();scrollTo(0,0);};
 $('#reset').onclick=()=>{qs.forEach(clear);save();upd();view.value='all';show();scrollTo(0,0);};
 $('#redo').onclick=()=>{const w=qs.filter(q=>st.a[id(q)]&&st.a[id(q)]!==q.dataset.ans);if(!w.length){alert('目前沒有答錯的題目。');return;}
  w.forEach(clear);save();upd();view.value='all';show();qs.forEach(q=>q.classList.toggle('hide',!w.includes(q)));
  $$('[data-qs]').forEach(p=>p.hidden=!p.dataset.qs.split(',').some(n=>w.some(q=>id(q)===n)));scrollTo(0,0);};
 $('#showall').onclick=()=>{qs.forEach(q=>{if(!q.classList.contains('done'))grade(q,null);});};
 // DOCX
 const lines=p=>{const out=[];$$('p,li,tr,.msg,h3',p).forEach(e=>{if(e.closest('details')||(e.matches('p')&&e.closest('.msg')))return;
  const c=e.cloneNode(true);$$('button',c).forEach(b=>b.remove());$$('.blank',c).forEach(b=>b.textContent='__'+b.id.slice(1)+'__');const t=e.matches('tr')?[...c.children].map(x=>x.textContent.trim()).join(' | '):e.matches('.msg')?$('b',c).textContent+': '+$('.bub',c).textContent:c.textContent;if(t.trim())out.push(t.trim());});return out;};
 async function img(name){try{const r=await fetch('./img/'+name);if(!r.ok)return null;const b=await r.blob(),im=await createImageBitmap(b);return{data:new Uint8Array(await b.arrayBuffer()),width:im.width,height:im.height};}catch(e){return null;}}
 async function docx(list,o){const seen=new Set(),items=[];
  for(const q of list){const p=q.dataset.p&&document.getElementById(q.dataset.p),first=p&&!seen.has(p.id);if(first)seen.add(p.id);
   const names=[...(first&&p.dataset.fig?p.dataset.fig.split(','):[]),...(q.dataset.fig?[q.dataset.fig]:[])];
   const images=(await Promise.all(names.map(img))).filter(Boolean);
   const s=$('.stem',q).cloneNode(true);const bx=$$('[data-box]',s).flatMap(b=>{const l=lines(b);b.remove();return l;});$$('button,.gloss,.fig,audio',s).forEach(b=>b.remove());
   const e=$('.exp',q).cloneNode(true);$$('button',e).forEach(b=>b.remove());$$('p',e).forEach(x=>x.append(document.createElement('br')));
   const k=st.a[id(q)];
   items.push({source:'原卷第 '+id(q)+' 題'+(st.s[id(q)]?' ★':''),box:[...(first?lines(p):[]),...bx],images,stem:s.innerHTML,options:$$('.opt',q).map(b=>optText(q,b.dataset.k)),
    selected:k?optText(q,k):'尚未作答',answer:optText(q,q.dataset.ans),explanation:e.innerHTML});}
  MistakeDocx.download(Object.assign({title:cfg.title+' '+o.name,subtitle:'同一題組的文章只附在該題組的第一題',items,filename:cfg.filename+'_'+o.name},o.extra));}
 $('#dl').onclick=()=>{const w=qs.filter(q=>st.a[id(q)]&&st.a[id(q)]!==q.dataset.ans);if(!w.length){alert('目前沒有答錯的題目。先作答，答錯的題目才會收進 DOCX。');return;}
  docx(w,{name:'錯題',extra:{meta:[$('#score').textContent]}});};
 $('#dlstar').onclick=()=>{const s=qs.filter(q=>st.s[id(q)]),w=Object.entries(st.w);if(!s.length&&!w.length){alert('還沒有標記。點題目右上角或單字旁邊的 ☆，就會收進這份 DOCX。');return;}
  docx(s,{name:'標記題',extra:{meta:w.length?['★ 標記的單字',...w.map(([a,b])=>a+'　'+b)]:[],countLabel:'標記共',emptyText:'沒有標記題目。'}});};
 // 朗讀
 if(cfg.tts&&'speechSynthesis' in window){const syn=speechSynthesis;let cur=null,timer=null,hov=true;try{hov=localStorage.getItem('mock-plus:hover')!=='0';}catch(e){}
  const voice=()=>{const v=syn.getVoices().filter(x=>/^en[-_]US/i.test(x.lang));return v.find(x=>/natural|google|aria|jenny|samantha/i.test(x.name))||v[0]||null;};
  const text=el=>{const c=el.cloneNode(true),q=el.closest('.q');$$('button,.gloss,.fig,img',c).forEach(b=>b.remove());$$('br',c).forEach(b=>b.replaceWith('\n'));
   let t=c.textContent;if(/_{3,}/.test(t)){const a=q&&q.classList.contains('done')?$('.opt[data-k="'+q.dataset.ans+'"]',q).lastElementChild.textContent:'blank';t=t.replace(/_{3,}/g,' '+a+' ');}
   return t.replace(/^\s*[A-Z][a-z]+:/gm,'').replace(/→/g,', ').replace(/\b(4\d)\b(?=\s*\.)/g,'blank').replace(/[\u3000-\u9fff\uff00-\uffef]+/g,' ').trim();};
  const stop=()=>{syn.cancel();if(cur)cur.classList.remove('reading');cur=null;};
  const say=el=>{const t=text(el);if(!t)return;stop();const u=new SpeechSynthesisUtterance(t);u.lang='en-US';u.rate=.9;const v=voice();if(v)u.voice=v;cur=el;el.classList.add('reading');
   u.onend=u.onerror=()=>{if(cur===el){el.classList.remove('reading');cur=null;}};syn.speak(u);};
  $$('.say').forEach(el=>{
   if(!el.closest('.opt')){const b=document.createElement('button');b.type='button';b.className='spk';b.textContent='🔊';b.title='朗讀';b.setAttribute('aria-label','朗讀');b.onclick=e=>{e.stopPropagation();cur===el?stop():say(el);};
    const g=$('.gloss',el);g?g.before(b):el.append(b);}
   el.addEventListener('pointerenter',e=>{if(!hov||e.pointerType!=='mouse')return;clearTimeout(timer);timer=setTimeout(()=>{if(cur!==el)say(el);},450);});
   el.addEventListener('pointerleave',e=>{if(e.pointerType!=='mouse')return;clearTimeout(timer);if(hov&&cur===el)stop();});});
  const h=$('#hover');if(h){const d=()=>h.textContent='滑鼠朗讀：'+(hov?'開':'關');d();h.onclick=()=>{hov=!hov;try{localStorage.setItem('mock-plus:hover',hov?'1':'0');}catch(e){}if(!hov)stop();d();};}
 }else if($('#hover'))$('#hover').hidden=true;
 // 聽力音檔
 const au=$$('audio'),all=$('#playall');if(au.length){let seq=false;const box=a=>a.closest('.q,.intro');
  const label=()=>all.textContent=seq?'■ 停止連續播放':'▶ 整份連續播放';
  au.forEach((a,i)=>{a.addEventListener('play',()=>{au.forEach(b=>{if(b!==a)b.pause();});box(a).classList.add('playing');});
   a.addEventListener('pause',()=>box(a).classList.remove('playing'));
   a.addEventListener('ended',()=>{box(a).classList.remove('playing');if(!seq)return;const n=au[i+1];if(!n){seq=false;label();return;}n.currentTime=0;box(n).scrollIntoView({behavior:'smooth',block:'center'});n.play();});});
  all.onclick=()=>{seq=!seq;label();if(seq){view.value='all';show();const a=au[0];a.currentTime=0;box(a).scrollIntoView({behavior:'smooth',block:'center'});a.play();}else au.forEach(a=>a.pause());};label();}
 upd();show();
}
window.MockPlus={init};
})();
