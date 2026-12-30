/* 會考英聽逐題練習引擎。頁面放 window.LISTEN（題目、字幕、時間、解析）後載入本檔。
   LISTEN={key,title,filename,tag,sections:[{id,title,rule,tips:[],intro,units:[{n,ans,img,alt,opts,opt_note,audio,off,dur,lines:[[說話者,英文,中譯,開始,結束]],key,wrong:[],ear,words:[[字,中譯]]}]}]}
   off：第二遍比第一遍晚幾秒。紀錄存在 localStorage 'mock-plus:'+key，格式與 mock-plus.js 相同（a 作答、s ★題目、w ★單字）。 */
(function(){
"use strict";
const D=window.LISTEN,KEY='mock-plus:'+D.key,$=(s,r=document)=>r.querySelector(s);
let st={a:{},s:{},w:{}};try{st=Object.assign(st,JSON.parse(localStorage.getItem(KEY)||'{}'));}catch(e){}
const pref=(k,d)=>{try{return localStorage.getItem('listen:'+k)||d;}catch(e){return d;}},setPref=(k,v)=>{try{localStorage.setItem('listen:'+k,v);}catch(e){}};
const save=()=>{try{localStorage.setItem(KEY,JSON.stringify(st));}catch(e){}};
const el=(t,c,h)=>{const e=document.createElement(t);if(c)e.className=c;if(h!=null)e.innerHTML=h;if(t==='button')e.type='button';return e;};
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const fmt=t=>{t=Math.max(0,t||0);return Math.floor(t/60)+':'+String(Math.floor(t%60)).padStart(2,'0');};
const PLAY='<svg viewBox="0 0 10 10" aria-hidden="true"><path d="M1 0l9 5-9 5z"/></svg>',PAUSE='<svg viewBox="0 0 10 10" aria-hidden="true"><path d="M1 0h3v10H1zM6 0h3v10H6z"/></svg>';
const aud=$('#aud'),app=$('#app'),units=[];
let cur=null,stopAt=null,queue=false,rate=+pref('rate','1')||1,subMode=pref('sub','hide'),zh=pref('zh','1')==='1',hov=pref('hover','1')==='1';

/* ---- 朗讀（單字、選項） ---- */
const syn=window.speechSynthesis;
function say(t){if(!syn)return;syn.cancel();const u=new SpeechSynthesisUtterance(t);u.lang='en-US';u.rate=.9;syn.speak(u);}
window.GW_SPEAK=w=>{if(aud.paused)say(w);};
window.GW_STAR={has:w=>!!st.w[w],toggle(w,z){if(st.w[w])delete st.w[w];else st.w[w]=z;save();paintWords();}};
window.GW_TARGETS=['#app'];window.GW_TAP_ONLY='.sub .ln,.opt';
let ht=null;
function hover(e,t){e.addEventListener('pointerenter',ev=>{if(ev.pointerType!=='mouse'||!hov||!aud.paused)return;clearTimeout(ht);ht=setTimeout(()=>say(t),350);});e.addEventListener('pointerleave',()=>clearTimeout(ht));}

/* ---- 播放 ---- */
function paint(U,on){U.btn.innerHTML=(on?PAUSE+'<span>暫停</span>':PLAY+'<span>播放這一題</span>');U.box.classList.toggle('playing',on);}
function load(U){if(cur===U&&aud.dataset.n===String(U.u.n))return;if(cur)paint(cur,false);cur=U;aud.src=U.u.audio;aud.dataset.n=U.u.n;}
function start(U,t,end){if(syn)syn.cancel();$$intro();const same=cur===U&&aud.dataset.n===String(U.u.n);load(U);stopAt=end==null?null:end;
  const go=()=>{try{aud.currentTime=t;}catch(e){}aud.playbackRate=rate;const p=aud.play();if(p)p.catch(err=>{if(err&&err.name==='AbortError')return;$('#now').textContent='音檔無法播放，請檢查網路後再按一次。';paint(U,false);});};
  if(same&&aud.readyState>=1)go();else{aud.addEventListener('loadedmetadata',go,{once:true});aud.load();}}
function toggle(U){if(cur===U&&!aud.paused){queue=false;paintQueue();aud.pause();return;}
  if(cur===U&&aud.currentTime>0&&!aud.ended&&aud.currentTime<U.u.dur-.3){start(U,aud.currentTime);return;}start(U,0);}
function $$intro(){document.querySelectorAll('#app audio').forEach(a=>a.pause());}
function mark(U,i){if(U.cur===i)return;U.cur=i;[...U.sub.querySelectorAll('.ln')].forEach((p,k)=>p.classList.toggle('cur',k===i));
  $('#now').textContent='第 '+U.u.n+' 題'+(i>=0&&(subMode==='show'||st.a[U.u.n])?'　'+U.u.lines[i][1]:'');}
function lineAt(U,t){const L=U.u.lines,o=U.u.off;for(const base of [0,o])for(let i=0;i<L.length;i++)if(t>=base+L[i][3]-.02&&t<base+L[i][4])return i;return -1;}
function tick(){if(!cur)return;const t=aud.currentTime;cur.prog.firstChild.style.width=Math.min(100,t/(aud.duration||cur.u.dur)*100)+'%';cur.time.textContent=fmt(t)+' / '+fmt(aud.duration||cur.u.dur);
  const i=lineAt(cur,t);if(i>=0||aud.paused)mark(cur,i);if(stopAt!=null&&t>=stopAt){stopAt=null;aud.pause();}}
function loop(){tick();if(!aud.paused)requestAnimationFrame(loop);}
aud.addEventListener('play',()=>{if(cur)paint(cur,true);loop();});
aud.addEventListener('pause',()=>{if(cur)paint(cur,false);tick();});
aud.addEventListener('timeupdate',tick);
aud.addEventListener('ended',()=>{if(cur){paint(cur,false);mark(cur,-1);}if(queue){const n=units[units.indexOf(cur)+1];if(n)setTimeout(()=>{if(queue){start(n,0);n.box.scrollIntoView({behavior:'smooth',block:'start'});}},1500);else{queue=false;paintQueue();}}});
function paintQueue(){$('#playall').textContent=queue?'■ 停止連續播放':'▶ 整份連續播放';}
function redraw(){[...document.querySelectorAll('[data-rate]')].forEach(b=>b.setAttribute('aria-pressed',+b.dataset.rate===rate));[...document.querySelectorAll('[data-sub]')].forEach(b=>b.setAttribute('aria-pressed',b.dataset.sub===subMode));
  app.classList.toggle('nozh',!zh);$('#zh').textContent='中譯：'+(zh?'開':'關');$('#hover').textContent='滑鼠朗讀：'+(hov?'開':'關');}

/* ---- 題目 ---- */
function setSub(U,on){U.sub.hidden=!on;U.tg.textContent=on?'隱藏字幕':'顯示字幕';}
function build(u){
  const U={u,cur:-2,sel:-1},box=U.box=el('div','unit');box.id='q'+u.n;
  const h=el('div','uhead','<h3>第 '+u.n+' 題</h3><span class="tag">'+esc(D.tag)+'</span>');U.star=el('button','starq');h.append(U.star);box.append(h);
  U.star.onclick=()=>{if(st.s[u.n])delete st.s[u.n];else st.s[u.n]=1;save();paintStar(U);upd();};
  const pl=el('div','player');U.btn=el('button','play');U.prog=el('div','prog','<i></i>');U.time=el('span','time','0:00 / '+fmt(u.dur));U.tg=el('button','mini');pl.append(U.btn,U.prog,U.time,U.tg);box.append(pl);
  U.btn.onclick=()=>toggle(U);U.prog.onclick=ev=>{const r=U.prog.getBoundingClientRect();start(U,(ev.clientX-r.left)/r.width*(cur===U&&aud.duration||u.dur));};
  U.tg.onclick=()=>setSub(U,U.sub.hidden);
  if(u.img){const f=el('div','fig'),im=el('img');im.src='./img/'+u.img;im.alt=u.alt||'第 '+u.n+' 題 (A)(B)(C) 三張圖';im.loading='lazy';f.append(im);box.append(f);}
  const sub=U.sub=el('div','sub','<div class="hint">點一句就從那句播放；「只播這句」或 Shift＋點，可以一句一句練。點有底線的單字看中譯。</div>');
  u.lines.forEach((l,i)=>{const p=el('div','ln','<span class="sp">'+esc(l[0])+'</span><span class="en" lang="en">'+esc(l[1])+'</span>'+(l[2]?'<span class="zh">'+esc(l[2])+'</span>':''));p.dataset.i=i;sub.append(p);});
  const one=el('button','mini','只播這句');one.disabled=true;sub.append(one);box.append(sub);
  sub.addEventListener('click',ev=>{const p=ev.target.closest('.ln');if(!p)return;const i=+p.dataset.i,L=u.lines[i];U.sel=i;one.disabled=false;[...sub.querySelectorAll('.ln')].forEach(x=>x.classList.toggle('sel',x===p));queue=false;paintQueue();start(U,L[3],ev.shiftKey?L[4]:null);});
  one.onclick=()=>{const L=u.lines[U.sel];if(L)start(U,L[3],L[4]);};
  U.opts=[];const o=el('div','opts'+(u.img?' pics':''));
  'ABC'.split('').forEach((k,i)=>{const b=el('button','opt','<span class="L">('+k+')</span>'+(u.opts?'<span lang="en">'+esc(u.opts[i])+'</span>':''));b.dataset.k=k;
    b.onclick=()=>{if(!st.a[u.n]){st.a[u.n]=k;save();grade(U,true);upd();}};U.opts.push(b);
    if(u.opts){const r=el('div','optrow'),s=el('button','spk','🔊');s.title='朗讀選項';s.setAttribute('aria-label','朗讀選項 '+k);s.onclick=()=>{aud.pause();say(u.opts[i]);};hover(b,u.opts[i]);r.append(b,s);o.append(r);}else o.append(b);});
  box.append(o);U.fb=el('div');box.append(U.fb);units.push(U);paint(U,false);paintStar(U);grade(U,false);return box;}
function paintStar(U){const on=!!st.s[U.u.n];U.star.textContent=on?'★':'☆';U.star.title=on?'取消標記':'標記這題不熟';U.star.setAttribute('aria-label',U.star.title);}
const optText=(u,k)=>'('+k+')'+(u.opts?' '+u.opts['ABC'.indexOf(k)]:' 見圖');
function grade(U,fresh){
  const u=U.u,k=st.a[u.n];U.box.classList.toggle('done',!!k);U.fb.innerHTML='';
  U.opts.forEach(b=>{b.classList.remove('good','bad');b.setAttribute('aria-disabled',!!k);if(k){if(b.dataset.k===u.ans)b.classList.add('good');else if(b.dataset.k===k)b.classList.add('bad');}
    if(!k)b.querySelectorAll('.gw').forEach(g=>g.replaceWith(g.textContent));});
  setSub(U,!!k||subMode==='show');if(!k)return;
  const ok=k===u.ans,n=el('div','notes');
  U.fb.append(el('p','verdict '+(ok?'ok':'bad'),ok?'✓ 答對了，答案是 '+esc(optText(u,u.ans)):'✗ 你選 '+esc(optText(u,k))+'，正確答案是 '+esc(optText(u,u.ans))));U.fb.lastChild.setAttribute('role','status');
  n.innerHTML='<span class="lab">答題關鍵</span><p>'+esc(u.key)+'</p>'+(u.off_note?'<span class="lab o">官方解析</span><p>'+esc(u.off_note)+'</p>':'')+'<span class="lab w">其他選項為什麼不對</span><ul>'+u.wrong.map(w=>'<li>'+esc(w)+'</li>').join('')+'</ul><span class="lab e">容易聽錯的地方</span><p>'+esc(u.ear)+'</p><span class="lab v">單字</span><div class="wds"></div>';
  u.words.forEach(([w,z])=>{const d=el('span','wd','<span><b lang="en">'+esc(w)+'</b> '+esc(z)+'</span>'),s=el('button',null,'🔊'),t=el('button','st');s.title='發音';s.setAttribute('aria-label',w+' 發音');s.onclick=()=>say(w.replace(/人|地點|＋|……/g,' '));t.dataset.w=w;t.onclick=()=>GW_STAR.toggle(w,z);hover(d,w.replace(/[^\x00-\x7f]/g,' '));d.append(s,t);$('.wds',n).append(d);});
  U.fb.append(n);paintWords(n);
  if(window.GWMark)U.opts.forEach(b=>GWMark(b));
}
function paintWords(r){(r||document).querySelectorAll('.st[data-w]').forEach(b=>{const on=!!st.w[b.dataset.w];b.textContent=on?'★':'☆';b.title=on?'取消標記':'標記這個單字不熟';b.setAttribute('aria-label',b.title);});}
const isWrong=U=>st.a[U.u.n]&&st.a[U.u.n]!==U.u.ans;
function upd(){const a=units.filter(U=>st.a[U.u.n]),r=a.filter(U=>!isWrong(U));$('#score').textContent='已作答 '+a.length+'／'+units.length+'　答對 '+r.length;
  units.forEach(U=>{const m=$('#m'+U.u.n);m.className=(st.a[U.u.n]?(isWrong(U)?'bad':'ok'):'')+(st.s[U.u.n]?' star':'');});}
function show(list){const v=$('#view').value;units.forEach(U=>U.box.hidden=!(list?list.includes(U):v==='all'||(v==='todo'&&!st.a[U.u.n])||(v==='wrong'&&isWrong(U))||(v==='star'&&st.s[U.u.n])));
  document.querySelectorAll('#app section').forEach(s=>s.hidden=![...s.querySelectorAll('.unit')].some(x=>!x.hidden));$('#empty').hidden=units.some(U=>!U.box.hidden);}
function clear(list){aud.pause();list.forEach(U=>{delete st.a[U.u.n];grade(U,false);});save();upd();}

/* ---- DOCX ---- */
async function img(n){try{const r=await fetch('./img/'+n);if(!r.ok)return null;const b=await r.blob(),im=await createImageBitmap(b);return{data:new Uint8Array(await b.arrayBuffer()),width:im.width,height:im.height};}catch(e){return null;}}
async function docx(list,name,extra){const items=[];
  for(const U of list){const u=U.u,q=u.lines[u.lines.length-1],hasQ=q[0]==='題目',k=st.a[u.n],im=u.img?await img(u.img):null;
    items.push({source:'原卷第 '+u.n+' 題'+(st.s[u.n]?' ★':''),box:u.lines.slice(0,hasQ?-1:undefined).map(l=>l[0]+'：'+l[1]+(l[2]?'　'+l[2]:'')),images:im?[im]:[],stem:hasQ?q[1]+(q[2]?'　'+q[2]:''):(u.img?'選出符合描述的圖片。':'選出最適合的回應。'),options:u.opts?'ABC'.split('').map(x=>optText(u,x)):[],
      selected:k?optText(u,k):'尚未作答',answer:optText(u,u.ans),explanation:'答題關鍵：'+esc(u.key)+'<br>其他選項：'+u.wrong.map(esc).join('　')+'<br>容易聽錯：'+esc(u.ear)+'<br>單字：'+u.words.map(w=>esc(w.join(' '))).join('；')});}
  MistakeDocx.download(Object.assign({title:D.title+' '+name,subtitle:'每題附聽力稿、中譯與解析',items,filename:D.filename+'_'+name},extra));}

/* ---- 組頁 ---- */
D.sections.forEach(s=>{const e=el('section','panel');e.id=s.id;e.innerHTML='<div class="section-head"><h2>'+esc(s.title)+'</h2></div><p class="hint">'+esc(s.rule)+'</p><details class="ref"><summary>這一大題怎麼聽</summary><ul>'+s.tips.map(t=>'<li>'+esc(t)+'</li>').join('')+'</ul></details>';
  if(s.intro){const d=el('details','ref','<summary>聽作答說明與例題（原音）</summary><audio controls preload="none" src="'+s.intro+'"></audio>');$('audio',d).addEventListener('play',()=>aud.pause());e.append(d);}
  s.units.forEach(u=>e.append(build(u)));app.append(e);});
units.forEach(U=>{const a=el('a',null,U.u.n);a.id='m'+U.u.n;a.href='#q'+U.u.n;a.setAttribute('aria-label','第 '+U.u.n+' 題');a.addEventListener('click',()=>{if(U.box.hidden){$('#view').value='all';show();}});$('#qmap').append(a);});
document.querySelectorAll('[data-rate]').forEach(b=>b.onclick=()=>{rate=+b.dataset.rate;aud.playbackRate=rate;setPref('rate',rate);redraw();});
document.querySelectorAll('[data-sub]').forEach(b=>b.onclick=()=>{subMode=b.dataset.sub;setPref('sub',subMode);units.forEach(U=>setSub(U,subMode==='show'||!!st.a[U.u.n]));redraw();});
$('#zh').onclick=()=>{zh=!zh;setPref('zh',zh?'1':'0');redraw();};$('#hover').onclick=()=>{hov=!hov;setPref('hover',hov?'1':'0');if(!hov&&syn)syn.cancel();redraw();};
$('#playall').onclick=()=>{if(queue){queue=false;aud.pause();}else{queue=true;const f=units.find(U=>!U.box.hidden&&!st.a[U.u.n])||units[0];start(f,0);f.box.scrollIntoView({behavior:'smooth',block:'start'});}paintQueue();};
$('#view').onchange=()=>show();
$('#redo').onclick=()=>{const w=units.filter(isWrong);if(!w.length){alert('目前沒有答錯的題目。');return;}clear(w);$('#view').value='all';show(w);$('#app').scrollIntoView();};
$('#reset').onclick=()=>{if(units.some(U=>st.a[U.u.n])&&!confirm('要清除這一份的全部作答嗎？★ 標記會保留。'))return;clear(units);$('#view').value='all';show();};
$('#dl').onclick=()=>{const w=units.filter(isWrong);if(!w.length){alert('目前沒有答錯的題目。先作答，答錯的題目才會收進 DOCX。');return;}docx(w,'錯題',{meta:[$('#score').textContent]});};
$('#dlstar').onclick=()=>{const s=units.filter(U=>st.s[U.u.n]),w=Object.entries(st.w);if(!s.length&&!w.length){alert('還沒有標記。點題目右上角或單字旁邊的 ☆，就會收進這份 DOCX。');return;}docx(s,'標記題',{meta:w.length?['★ 標記的單字',...w.map(([a,b])=>a+'　'+b)]:[],countLabel:'標記共',emptyText:'沒有標記題目。'});};
document.addEventListener('keydown',ev=>{if(ev.code!=='Space'||ev.target.closest('button,a,input,select,textarea,summary,audio'))return;ev.preventDefault();toggle(cur||units[0]);});
redraw();upd();show();paintQueue();
if(location.hash){const t=document.getElementById(location.hash.slice(1));if(t)setTimeout(()=>t.scrollIntoView(),50);}
})();
