/* 錯題詳解 DOCX 產生器（純前端，不需外部套件）
   用法：MistakeDocx.download({title, subtitle, meta:[],  items:[{number, source, box:[], table:[[...]], stem, options:[], selected, answer, explanation}], filename})
   題目可另附 images:[{data:Uint8Array(PNG), width, height}] */
(function(){
const enc=new TextEncoder();
const le16=n=>new Uint8Array([n&255,(n>>>8)&255]);
const le32=n=>new Uint8Array([n&255,(n>>>8)&255,(n>>>16)&255,(n>>>24)&255]);
const join=cs=>{const o=new Uint8Array(cs.reduce((s,c)=>s+c.length,0));let a=0;for(const c of cs){o.set(c,a);a+=c.length}return o};
const T=(()=>{const t=new Uint32Array(256);for(let n=0;n<256;n++){let c=n;for(let k=0;k<8;k++)c=(c&1)?0xedb88320^(c>>>1):c>>>1;t[n]=c>>>0}return t})();
const crc32=d=>{let c=0xffffffff;for(const b of d)c=T[(c^b)&255]^(c>>>8);return(c^0xffffffff)>>>0};
function stamp(){const d=new Date(),y=Math.max(1980,d.getFullYear());return{time:(d.getHours()<<11)|(d.getMinutes()<<5)|(d.getSeconds()>>1),date:((y-1980)<<9)|((d.getMonth()+1)<<5)|d.getDate()}}
function zip(files){const L=[],C=[];let off=0;const s=stamp();
  for(const[name,text]of files){const nb=enc.encode(name),d=text instanceof Uint8Array?text:enc.encode(text),c=crc32(d);
    const l=join([le32(0x04034b50),le16(20),le16(0x0800),le16(0),le16(s.time),le16(s.date),le32(c),le32(d.length),le32(d.length),le16(nb.length),le16(0),nb,d]);
    const ce=join([le32(0x02014b50),le16(20),le16(20),le16(0x0800),le16(0),le16(s.time),le16(s.date),le32(c),le32(d.length),le32(d.length),le16(nb.length),le16(0),le16(0),le16(0),le16(0),le32(0),le32(off),nb]);
    L.push(l);C.push(ce);off+=l.length}
  const cd=join(C),end=join([le32(0x06054b50),le16(0),le16(0),le16(files.length),le16(files.length),le32(cd.length),le32(off),le16(0)]);
  return new Blob([...L,cd,end],{type:'application/vnd.openxmlformats-officedocument.wordprocessingml.document'})}
const x=s=>String(s??'').replace(/<br\s*\/?>/gi,'\n').replace(/<[^>]+>/g,'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
function run(t,o={}){const rp=`<w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:eastAsia="Microsoft JhengHei"/>${o.bold?'<w:b/>':''}${o.color?`<w:color w:val="${o.color}"/>`:''}<w:sz w:val="${o.size||22}"/><w:szCs w:val="${o.size||22}"/></w:rPr>`;
  return String(t).split('\n').map((ln,i)=>`${i?'<w:r><w:br/></w:r>':''}<w:r>${rp}<w:t xml:space="preserve">${x(ln)}</w:t></w:r>`).join('')}
// 「」內文字以紅色標示
function rich(t,o={}){const parts=String(t??'').replace(/<br\s*\/?>/gi,'\n').replace(/<[^>]+>/g,'').split(/(「[^」]{1,24}」)/);
  return parts.map(p=>{const m=p.match(/^「(.*)」$/);return m?run('「',o)+run(m[1],{...o,color:'C0392B',bold:true})+run('」',o):run(p,o)}).join('')}
function para(inner,o={}){const sh=o.shade?`<w:shd w:val="clear" w:color="auto" w:fill="${o.shade}"/>`:'';const bd=o.border?`<w:pBdr><w:left w:val="single" w:sz="18" w:space="6" w:color="${o.border}"/></w:pBdr>`:'';
  return `<w:p><w:pPr>${bd}${sh}<w:spacing w:before="${o.before||0}" w:after="${o.after??80}" w:line="300" w:lineRule="auto"/>${o.ind?`<w:ind w:left="${o.ind}"/>`:''}</w:pPr>${inner}</w:p>`}
function table(rows){if(!rows||!rows.length)return'';const cell=(c,h)=>`<w:tc><w:tcPr><w:tcBorders>${['top','left','bottom','right'].map(s=>`<w:${s} w:val="single" w:sz="4" w:color="999999"/>`).join('')}</w:tcBorders>${h?'<w:shd w:val="clear" w:color="auto" w:fill="E6F2F1"/>':''}</w:tcPr><w:p><w:pPr><w:jc w:val="center"/><w:spacing w:after="0"/></w:pPr>${rich(c,{size:20,bold:h})}</w:p></w:tc>`;
  return `<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/><w:jc w:val="center"/></w:tblPr>${rows.map((r,i)=>`<w:tr>${r.map(c=>cell(c,i===0)).join('')}</w:tr>`).join('')}</w:tbl>`+para('',{after:60})}
function picture(im,n){const k=Math.min(1,600/im.width,560/im.height),cx=Math.round(im.width*k*9525),cy=Math.round(im.height*k*9525);
  return `<w:p><w:pPr><w:jc w:val="center"/><w:spacing w:after="80"/></w:pPr><w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="${cx}" cy="${cy}"/><wp:docPr id="${n}" name="image${n}"/><a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:nvPicPr><pic:cNvPr id="${n}" name="image${n}.png"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="rImg${n}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="${cx}" cy="${cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>`}
function build({title,subtitle,meta,items,countLabel,emptyText}){
  items=(items||[]).filter(m=>m&&m.selected&&m.selected!=='未作答'); // 只收「有作答但答錯」的題目
  const pics=[];
  let b=para(run(title,{bold:true,size:34,color:'0F6E6E'}),{after:100});
  if(subtitle)b+=para(run(subtitle,{size:21,color:'555555'}),{after:60});
  (meta||[]).forEach(t=>b+=para(run(t,{bold:true,size:22,color:'1F3B3B'}),{after:40,shade:'EEF6F5'}));
  b+=para(run(`${countLabel||'答錯共'} ${items.length} 題　｜　下載時間：${new Date().toLocaleString('zh-TW')}`,{bold:true,size:21,color:'A33A35'}),{after:200});
  if(!items.length)b+=para(run(emptyText||'這次作答的題目沒有答錯，沒有需要訂正的題目。',{size:24}),{after:120});
  items.forEach((m,i)=>{
    b+=para(run(`第 ${i+1} 題　${m.source||''}`,{bold:true,size:24,color:'0F6E6E'}),{before:i?240:0,after:80,border:'0F6E6E'});
    (m.box||[]).forEach(t=>b+=para(rich(t,{size:20,color:'444444'}),{shade:'FFF6E6',after:30}));
    b+=table(m.table);
    (m.images||[]).forEach(im=>{pics.push(im);b+=picture(im,pics.length)});
    if(m.stem)b+=para(rich(m.stem,{bold:true,size:22}),{after:80});
    (m.options||[]).forEach(o=>b+=para(rich(o,{size:21}),{after:30,ind:240}));
    b+=para(run('你的答案：',{bold:true,size:21,color:'A33A35'})+rich(m.selected||'未作答',{size:21,color:'A33A35'}),{before:80,after:30});
    b+=para(run('正確答案：',{bold:true,size:21,color:'0B6B57'})+rich(m.answer,{size:21,color:'0B6B57',bold:true}),{after:40});
    b+=para(run('詳解：',{bold:true,size:21})+rich(m.explanation,{size:21}),{shade:'F2F7F7',after:60});
  });
  const doc=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"><w:body>${b}<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1000" w:right="1000" w:bottom="1000" w:left="1000" w:header="500" w:footer="500" w:gutter="0"/></w:sectPr></w:body></w:document>`;
  const ct=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>${pics.length?'<Default Extension="png" ContentType="image/png"/>':''}<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>`;
  const rels=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>`;
  const files=[['[Content_Types].xml',ct],['_rels/.rels',rels],['word/document.xml',doc]];
  if(pics.length){
    files.push(['word/_rels/document.xml.rels',`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">${pics.map((_,i)=>`<Relationship Id="rImg${i+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/image${i+1}.png"/>`).join('')}</Relationships>`]);
    pics.forEach((im,i)=>files.push([`word/media/image${i+1}.png`,im.data]));
  }
  return zip(files);
}
function download(opts){const blob=build(opts);const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=(opts.filename||opts.title||'錯題詳解')+'.docx';document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1500)}
window.MistakeDocx={build,download};
})();
