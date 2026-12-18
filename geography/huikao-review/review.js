// 地理會考總複習：主題清單（ready=true 表示已上線）
const GEO_TOPICS=[
["位置與地圖",0],["全球海陸分布與重要航線",1],["全球經緯度座標系統",0],["時區時差計算",0],["臺灣位置與範圍",1],
["地形成因與臺灣地形分布",1],["地形的表示方法",1],["臺灣的海岸與島嶼",1],["臺灣國家公園",0],["臺灣天氣與氣候",1],
["臺灣的水資源",1],["臺灣人口、族群、文化",1],["臺灣產業、聚落與交通",1],["臺灣區域特色與區域差異",0],["臺灣地名與食品安全",0],
["中國的位置與地形",0],["中國的氣候與傳統維生方式",0],["中國的人口與產業經濟",0],["世界各國的地理位置",0],["世界地形",1],
["世界氣候",1],["世界農業",1],["全球經濟與產業發展",0],["國際組織與區域整合",0],["世界的人口、族群與文化",1],
["世界環境問題",0],["綜合試題題組",0]];
const GEO_READY=new Set([1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27]);
const CN_NUM=["一","二","三","四","五","六","七","八","九","十","十一","十二","十三","十四","十五","十六","十七","十八","十九","二十","二十一","二十二","二十三","二十四","二十五","二十六","二十七"];
function geoFile(i){return "t"+String(i).padStart(2,"0")+".html"}
function geoPager(cur){
  const el=document.getElementById("pager"); if(!el) return;
  let prev=null,next=null;
  for(let i=cur-1;i>=1;i--) if(GEO_READY.has(i)){prev=i;break}
  for(let i=cur+1;i<=27;i++) if(GEO_READY.has(i)){next=i;break}
  el.innerHTML=(prev?`<a href="${geoFile(prev)}">← ${CN_NUM[prev-1]}、${GEO_TOPICS[prev-1][0]}</a>`:`<a class="off">←</a>`)+
    `<a href="index.html">總目錄</a>`+
    (next?`<a href="${geoFile(next)}">${CN_NUM[next-1]}、${GEO_TOPICS[next-1][0]} →</a>`:`<a class="off">→</a>`);
}
