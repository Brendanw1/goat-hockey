// Builds the Word report from out/report.json. Run: NODE_MODULES=/path/to/node_modules node build.mjs
import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module'; import { fileURLToPath } from 'node:url';
const X=createRequire(path.join(process.env.NODE_MODULES,'x.js'))('docx'); const here=path.dirname(fileURLToPath(import.meta.url)), root=path.resolve(here,'../../..'), out=path.join(root,'docs/research/2026-12-before-after');
const R=JSON.parse(fs.readFileSync(path.join(here,'../out/report.json'))), N='1F3A5F', clean=s=>s.replace(/[\u2062\u2063]/g,'');
const foot={}, first={}; let nf=0;
const link=(s,size)=>{const u=s.match(/https?:\/\/\S+$/)[0]; return [new X.TextRun({text:s.slice(0,-u.length),size}),new X.ExternalHyperlink({link:u,children:[new X.TextRun({text:u,style:'Hyperlink',size})]})]};
const note=k=>{nf++; const s=R.src[k]; let t=s; if(first[k]) t=s.match(/^(.*?(?:\(\d{4}\)|\.))/)[1].replace(/\.?$/,'')+', see note '+first[k]+'. '+s.match(/https?:\/\/\S+$/)[0]; else first[k]=nf; foot[nf]={children:[new X.Paragraph({spacing:{after:20},children:link(' '+t,16)})]}; return new X.FootnoteReferenceRun(nf)};
const runs=(s,o={})=>clean(s).replace(/\](?=\[\^)/g,']\u0001').split(/(\[\^\w+\]|\u0001)/).filter(Boolean).map(q=>q==='\u0001'?new X.TextRun({text:',',superScript:true}):/^\[\^/.test(q)?note(q.slice(2,-1)):new X.TextRun({text:q,...o}));
const P=(c,o={})=>new X.Paragraph({children:c,...o});
const png=f=>{const b=fs.readFileSync(f); return [b,b.readUInt32BE(16),b.readUInt32BE(20)]};
const kids=[P([new X.TextRun({text:R.title,bold:true,size:40,color:N})],{spacing:{before:0,after:80}}),P([new X.TextRun({text:R.sub,size:26,color:'4A5560'})],{spacing:{after:140}}),
 P([new X.TextRun({text:'Brendan Waterval',bold:true})],{spacing:{after:20}}),P([new X.TextRun({text:'Draft for author review, December 24, 2026',color:'4A5560'})],{spacing:{after:200},border:{bottom:{style:X.BorderStyle.SINGLE,size:6,color:N,space:8}}})];
const line={style:X.BorderStyle.SINGLE,size:4,color:'B8C0C8'}, none={style:X.BorderStyle.NONE,size:0,color:'FFFFFF'};
for(const b of R.blocks){ const k=b[0];
 if(k==='h1') kids.push(new X.Paragraph({heading:X.HeadingLevel.HEADING_1,pageBreakBefore:/^(References|6\. Players under 25)/.test(b[1]),children:[new X.TextRun(b[1])]}));
 else if(k==='h2') kids.push(new X.Paragraph({heading:X.HeadingLevel.HEADING_2,pageBreakBefore:/^(Centers|Left wings|Right wings|Defensemen|This season so far)$/.test(b[1]),children:[new X.TextRun(b[1])]}));
 else if(k==='p') kids.push(P(runs(b[1])));
 else if(k==='eq') kids.push(P(runs(b[1]),{alignment:X.AlignmentType.CENTER,indent:{left:360,right:360},spacing:{before:60,after:180},shading:{type:X.ShadingType.CLEAR,fill:'EEF2F6'}}));
 else if(k==='ul') for(const t of b[1]) kids.push(P(runs(t),{numbering:{reference:'bul',level:0},spacing:{after:80}}));
 else if(k==='refs') for(const t of b[1]) kids.push(P(link(t,20),{indent:{left:400,hanging:400},spacing:{after:90}}));
 else if(k==='fig'){const [d,w,h]=png(path.join(out,'figures',b[1])),W=600; kids.push(P([new X.ImageRun({type:'png',data:d,transformation:{width:W,height:Math.round(W*h/w)},altText:{title:b[2].split('.')[0],description:b[3],name:b[1]}})],{keepNext:true,spacing:{before:140,after:60}}),P(runs(b[2],{size:19,color:'3C4650'}),{spacing:{after:220}}));}
 else if(k==='table'){const [,cap,w,rows]=b; kids.push(P([new X.TextRun({text:clean(cap),bold:true,size:20})],{keepNext:true,spacing:{before:140,after:80}}));
  kids.push(new X.Table({width:{size:w.reduce((a,c)=>a+c),type:X.WidthType.DXA},columnWidths:w,layout:X.TableLayoutType.FIXED,rows:rows.map((r,i)=>new X.TableRow({tableHeader:i===0,cantSplit:true,children:r.map((t,j)=>new X.TableCell({width:{size:w[j],type:X.WidthType.DXA},borders:{top:i?none:line,bottom:line,left:none,right:none},shading:{type:X.ShadingType.CLEAR,fill:i===0?'E4EAF0':'FFFFFF'},margins:{top:50,bottom:50,left:80,right:80},children:[P(runs(t,{size:18,bold:i===0||t==='Fail',...(t==='Fail'?{color:'A8481C'}:{})}),{spacing:{after:0,line:250}})]}))}))}),P([],{spacing:{after:80}}));}
}
const H=(id,name,size,before,after,lvl)=>({id,name,basedOn:'Normal',next:'Normal',quickFormat:true,run:{size,bold:true,font:'Arial',color:N},paragraph:{spacing:{before,after},outlineLevel:lvl,keepNext:true}});
const doc=new X.Document({creator:'Brendan Waterval',title:R.title,description:R.sub,footnotes:foot,styles:{default:{document:{run:{font:'Arial',size:21},paragraph:{spacing:{after:140,line:288}}}},paragraphStyles:[H('Heading1','Heading 1',29,320,120,0),H('Heading2','Heading 2',23,220,90,1)]},
 numbering:{config:[{reference:'bul',levels:[{level:0,format:X.LevelFormat.BULLET,text:'\u2022',alignment:X.AlignmentType.LEFT,style:{paragraph:{indent:{left:500,hanging:260}}}}]}]},
 sections:[{properties:{page:{size:{width:12240,height:15840},margin:{top:1300,right:1440,bottom:1300,left:1440}}},footers:{default:new X.Footer({children:[P([new X.TextRun({text:R.title+'  |  Draft  |  Page ',size:16,color:'6B7580'}),new X.TextRun({children:[X.PageNumber.CURRENT],size:16,color:'6B7580'})],{alignment:X.AlignmentType.RIGHT})]})},children:kids}]});
fs.writeFileSync(path.join(out,'goat-hockey-before-and-after.docx'),await X.Packer.toBuffer(doc)); console.log('footnotes',nf);
