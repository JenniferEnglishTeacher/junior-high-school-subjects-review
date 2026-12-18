// 生物會考總複習：章節清單（READY = 已上線章節）
const TOPICS=[["生命現象與細胞", 1], ["物質進出細胞與生物體的組成層次", 1], ["營養：酵素、光合作用與消化", 1], ["運輸：植物與人體的循環", 1], ["協調：神經與內分泌", 1], ["恆定：呼吸、排泄、體溫與血糖", 1], ["生殖：細胞分裂與生殖方式", 1], ["遺傳", 1], ["演化與化石", 0], ["生物的分類", 1], ["生態系", 1], ["生物多樣性與人類", 1]];
const READY=new Set([1,2,3,4,5,6,7,8,9,10,11,12]);
const GROUPS=[["一、生命的基本單位（七上）", 1, 2], ["二、生物體的運作（七上）", 3, 6], ["三、生殖、遺傳與演化（七下）", 7, 10], ["四、生物與環境（七下）", 11, 12]];
const CN_NUM=["一", "二", "三", "四", "五", "六", "七", "八", "九", "十", "十一", "十二"];
function topicFile(i){return "c"+String(i).padStart(2,"0")+".html"}
function pager(cur){const el=document.getElementById("pager");if(!el)return;let p=null,n=null;for(let i=cur-1;i>=1;i--)if(READY.has(i)){p=i;break}for(let i=cur+1;i<=TOPICS.length;i++)if(READY.has(i)){n=i;break}el.innerHTML=(p?`<a href="${topicFile(p)}">← 第${CN_NUM[p-1]}章 ${TOPICS[p-1][0]}</a>`:`<a class="off">←</a>`)+`<a href="index.html">總目錄</a>`+(n?`<a href="${topicFile(n)}">第${CN_NUM[n-1]}章 ${TOPICS[n-1][0]} →</a>`:`<a class="off">→</a>`)}
function buildIndex(){const box=document.getElementById("groups");for(const [h,a,b] of GROUPS){let html=`<h2>${h}</h2><div class="list">`;for(let i=a;i<=b;i++){const [name,star]=TOPICS[i-1],r=READY.has(i);const inner=`<span class="n">${i}</span><span><b>第${CN_NUM[i-1]}章　${name}${star?' <span class="star">★</span>':''}</b><small>${r?'已上線・點開閱讀':'製作中'}</small></span>`;html+=r?`<a class="item" href="${topicFile(i)}">${inner}</a>`:`<div class="item wait">${inner}</div>`}box.insertAdjacentHTML("beforeend",html+"</div>")}}
