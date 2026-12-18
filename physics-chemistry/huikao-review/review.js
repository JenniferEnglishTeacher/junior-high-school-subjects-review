// 理化會考總複習：章節清單（READY = 已上線章節）
const TOPICS=[["基本測量與科學概念", 0], ["認識物質", 1], ["波動與聲音", 1], ["光、影像與顏色", 1], ["溫度與熱", 1], ["物質的基本結構", 1], ["化學反應", 1], ["氧化還原反應", 1], ["電解質和酸鹼鹽", 1], ["反應速率與平衡", 1], ["有機化合物", 0], ["力與壓力", 1], ["直線運動", 1], ["力與運動", 1], ["功與能", 1], ["電流、電壓與歐姆定律", 1], ["電流的熱效應與化學反應", 1], ["電與磁", 1]];
const READY=new Set([1,2,3,4,5,6,7]);
const GROUPS=[["一、八年級上學期", 1, 6], ["二、八年級下學期", 7, 12], ["三、九年級上學期", 13, 16], ["四、九年級下學期", 17, 18]];
const CN_NUM=["一", "二", "三", "四", "五", "六", "七", "八", "九", "十", "十一", "十二", "十三", "十四", "十五", "十六", "十七", "十八"];
function topicFile(i){return "c"+String(i).padStart(2,"0")+".html"}
function pager(cur){const el=document.getElementById("pager");if(!el)return;let p=null,n=null;for(let i=cur-1;i>=1;i--)if(READY.has(i)){p=i;break}for(let i=cur+1;i<=TOPICS.length;i++)if(READY.has(i)){n=i;break}el.innerHTML=(p?`<a href="${topicFile(p)}">← 第${CN_NUM[p-1]}章 ${TOPICS[p-1][0]}</a>`:`<a class="off">←</a>`)+`<a href="index.html">總目錄</a>`+(n?`<a href="${topicFile(n)}">第${CN_NUM[n-1]}章 ${TOPICS[n-1][0]} →</a>`:`<a class="off">→</a>`)}
function buildIndex(){const box=document.getElementById("groups");for(const [h,a,b] of GROUPS){let html=`<h2>${h}</h2><div class="list">`;for(let i=a;i<=b;i++){const [name,star]=TOPICS[i-1],r=READY.has(i);const inner=`<span class="n">${i}</span><span><b>第${CN_NUM[i-1]}章　${name}${star?' <span class="star">★</span>':''}</b><small>${r?'已上線・點開閱讀':'製作中'}</small></span>`;html+=r?`<a class="item" href="${topicFile(i)}">${inner}</a>`:`<div class="item wait">${inner}</div>`}box.insertAdjacentHTML("beforeend",html+"</div>")}}
