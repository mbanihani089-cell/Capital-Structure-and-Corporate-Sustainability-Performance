// MSX annual-report text coding: the functions used to build the CSP, GI and climate-risk
// text measures (1_raw_data/annual_report_text_codes.csv).
//
// How it was run: in a browser tab on https://www.msx.om (the page supplies JSZip; pdf.js is
// loaded from the site's own /js/libs/pdf.min.js). Each firm-year's audited annual filing is
// the ZIP file https://www.msx.om/MSMDOCS/FinancialReports/<filing_zip> listed in
// 3_documentation/source_document_index.csv. The narrative reports inside it (board of
// directors / chairman's report, management discussion and analysis, corporate governance
// report) are converted to text and scored with scoreText().
//
// Usage (paste this file into the browser console on www.msx.om, then):
//   await codeFiling('AACT', 2021, 'AACT_2021_Yearly_e.zip')
// returns {words, gi_GPD1..gi_GPC4, gi_hits, cre_trans, cre_phys, cre_gen, csp_E1..csp_G9, ...}.
// A firm-year enters the analysis only when words > 800 (see build_vars.py).

if(!window.LIB){ if(!window.pdfjsLib){ await new Promise((res,rej)=>{const s=document.createElement('script'); s.src='/js/libs/pdf.min.js'; s.onload=res; s.onerror=rej; document.head.appendChild(s);}); } window.LIB=window.pdfjsLib||window['pdfjs-dist/build/pdf']; }

// ---- keyword dictionaries, PDF text extraction and scoring --------------------------------
const R=a=>a.map(s=>new RegExp('\\b'+s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&'),'g'));
window.DICT={
 GI:{GPD1:R(['environmentally friendly material','eco-friendly material','recycled material','recyclable material','biodegradable','sustainable material','green material','low-carbon material','low carbon material']),
     GPD2:R(['eco-design','green product','environmentally friendly product','eco-friendly product','green building','energy efficient product','energy-efficient product','low carbon product','low-carbon product','sustainable product']),
     GPD3:R(['recycl','reuse','re-use','circular economy','waste-to-energy','upcycl']),
     GPD4:R(['renewable energy','solar','wind energy','wind power','green hydrogen','clean energy','clean technology','electric vehicle','ev charging']),
     GPC1:R(['emission reduction','emissions reduction','reduce emission','reducing emission','reduction in emission','reduce carbon','carbon footprint','decarboni','flaring']),
     GPC2:R(['energy efficiency','energy saving','energy-saving','reduce energy','water conservation','water saving','water recycling','reduce water','led lighting']),
     GPC3:R(['waste management','waste reduction','waste treatment','wastewater treatment','effluent treatment','pollution control','pollution prevention','hazardous waste']),
     GPC4:R(['cleaner production','iso 14001','environmental management system','green technolog','environmental technolog','green innovation','eco-innovation','environmental innovation'])},
 CRE:{TRANS:R(['carbon tax','carbon price','carbon pricing','net zero','net-zero','decarboni','energy transition','paris agreement','cop28','cop 28','carbon neutral','low carbon','low-carbon','emission target','emissions target','climate polic','emissions trading','carbon market']),
      PHYS:R(['cyclone','flood','extreme heat','heat stress','rising temperature','sea level','drought','water scarcity','sandstorm','dust storm','extreme weather','natural disaster','shaheen','gonu','heavy rain']),
      GEN:R(['climate change','climate risk','global warming','climate-related','climate related'])},
 CSP:{E1:R(['scope 1','scope 2','scope 3','ghg emission','greenhouse gas','co2 emission','carbon emission','tco2']),E2:R(['emission intensity','emissions intensity','carbon intensity','ghg intensity']),
      E3:R(['energy consumption','energy usage','energy consumed','mwh','gigajoule']),E4:R(['energy intensity']),E5:R(['energy mix','renewable energy','solar']),
      E6:R(['water consumption','water usage','water consumed','water withdrawal']),E7:R(['environmental policy','recycling','waste management','energy management system','iso 50001','iso 14001']),
      E8:R(['sustainability team','sustainability department','sustainability function','esg team','esg function','hse department','hsse department']),
      E9:R(['sustainability committee','esg committee','board oversight of sustainab','board oversight of esg','board sustainab']),
      E10:R(['climate-related investment','climate resilience','climate change adaptation','climate-related infrastructure','climate change']),
      S1:R(['ceo pay ratio','ceo compensation','ceo remuneration','remuneration of the ceo','chief executive officer remuneration']),S2:R(['gender pay','pay gap','equal pay','pay equity']),
      S3:R(['employee turnover','staff turnover','attrition']),S4:R(['female employees','women employees','gender diversity','female staff','female workforce','women in the workforce']),
      S5:R(['temporary worker','contract worker','part-time','outsourced staff','contract staff']),S6:R(['non-discrimination','discrimination','equal opportunit']),
      S7:R(['lost time injur','ltif','ltir','injury rate','recordable injur','trir','fatalit']),S8:R(['health and safety','occupational health','hse policy','hsse']),
      S9:R(['child labour','child labor','forced labour','forced labor']),S10:R(['human rights']),S11:R(['community investment','corporate social responsibility','csr','donation','social investment','community development']),
      G1:R(['female director','women on the board','female board','board diversity','woman director','female member of the board']),G2:R(['independent director','independent non-executive','independent member']),
      G3:R(['sustainability-linked','esg-linked','linked to sustainability','esg kpi','sustainability kpi']),G4:R(['supplier code of conduct','vendor code of conduct','code of conduct for suppliers','supplier code']),
      G5:R(['anti-corruption','anti-bribery','code of ethics','whistleblow','whistle-blow','whistle blow']),G6:R(['data privacy','data protection','personal data','gdpr']),
      G7:R(['sustainability report','esg report']),G8:R(['gri','global reporting initiative','sustainable development goal','sdgs','tcfd','sasb','global compact']),
      G9:R(['external assurance','independent assurance','assurance provider','limited assurance','reasonable assurance'])}};
window.QUANT=new Set(['E1','E2','E3','E4','E5','E6','E10','S1','S2','S3','S4','S5','S7','S11','G1','G2','G4']);
window.pdfText=async function(data,maxPages=80){ try{ const doc=await LIB.getDocument({data, disableWorker:true}).promise; if(doc.numPages>maxPages){doc.destroy&&doc.destroy(); return null;} let t=''; for(let p=1;p<=doc.numPages;p++){ const c=await (await doc.getPage(p)).getTextContent(); t+=c.items.map(i=>i.str).join(' ')+'\n'; } doc.destroy&&doc.destroy(); return t; }catch(e){ return null; } };
window.scoreText=function(t){
 const low=t.toLowerCase().replace(/\s+/g,' '); const words=(low.match(/[a-z]{2,}/g)||[]).length; const out={words};
 const cnt=(res)=>res.reduce((a,re)=>a+((low.match(re)||[]).length),0);
 let giHits=0,giItems=0; for(const [k,res] of Object.entries(DICT.GI)){ const c=cnt(res); out['gi_'+k]=c>0?1:0; giHits+=c; giItems+=c>0?1:0; }
 out.gi_hits=giHits; out.gi_items=giItems;
 for(const [k,res] of Object.entries(DICT.CRE)){ out['cre_'+k.toLowerCase()]=cnt(res); }
 const sents=low.split(/(?<=[.;:])\s+/);
 let csp=0; for(const [k,res] of Object.entries(DICT.CSP)){ let s=0; const hitS=sents.filter(x=>res.some(re=>{re.lastIndex=0; return re.test(x);})); if(hitS.length){ s=1; if(QUANT.has(k) && hitS.some(x=>/\d/.test(x.replace(/\b(19|20)\d{2}\b/g,'').replace(/\b(scope|iso|cop|g|e|s)\s?\d+/g,'')))) s=2; } out['csp_'+k]=s; csp+=s; }
 out.csp_total=csp; out.iso14001=/\biso\s?14001/.test(low)?1:0;
 return out; };

// ---- text extraction from legacy Word (.doc) files used in pre-2019 filings ---------------
window.docText=function(u8){
 const dv=new DataView(u8.buffer,u8.byteOffset,u8.byteLength);
 if(dv.getUint32(0,true)!==0xE011CFD0) return null;
 const ss=1<<dv.getUint16(0x1E,true), mss=1<<dv.getUint16(0x20,true);
 const nFat=dv.getUint32(0x2C,true), dirStart=dv.getUint32(0x30,true), cutoff=dv.getUint32(0x38,true), mfStart=dv.getUint32(0x3C,true), difStart=dv.getUint32(0x44,true), nDif=dv.getUint32(0x48,true);
 const so=s=>(s+1)*ss;
 const difat=[]; for(let i=0;i<109;i++){const v=dv.getUint32(0x4C+i*4,true); if(v<0xFFFFFFFA) difat.push(v);}
 let ds=difStart; for(let k=0;k<nDif && ds<0xFFFFFFFA;k++){ for(let i=0;i<ss/4-1;i++){const v=dv.getUint32(so(ds)+i*4,true); if(v<0xFFFFFFFA) difat.push(v);} ds=dv.getUint32(so(ds)+ss-4,true); }
 const fat=[]; for(const s of difat.slice(0,nFat)){ for(let i=0;i<ss/4;i++) fat.push(dv.getUint32(so(s)+i*4,true)); }
 const chain=(s)=>{const c=[]; let g=0; while(s<0xFFFFFFFA && g++<1e6){c.push(s); s=fat[s];} return c;};
 const readBig=(s,size)=>{const out=new Uint8Array(chain(s).length*ss); chain(s).forEach((x,i)=>out.set(u8.subarray(so(x),so(x)+ss),i*ss)); return out.subarray(0,size);};
 const dirB=readBig(dirStart, chain(dirStart).length*ss); const dd=new DataView(dirB.buffer,dirB.byteOffset,dirB.byteLength);
 const ents=[]; for(let o=0;o+128<=dirB.length;o+=128){ const nl=dd.getUint16(o+0x40,true); let nm=''; for(let i=0;i<nl/2-1;i++) nm+=String.fromCharCode(dd.getUint16(o+i*2,true)); ents.push({nm,type:dirB[o+0x42],start:dd.getUint32(o+0x74,true),size:dd.getUint32(o+0x78,true)}); }
 const root=ents[0]; const ministream=readBig(root.start,root.size);
 const mfat=[]; if(mfStart<0xFFFFFFFA){ for(const s of chain(mfStart)) for(let i=0;i<ss/4;i++) mfat.push(dv.getUint32(so(s)+i*4,true)); }
 const readStream=(e)=>{ if(e.size>=cutoff) return readBig(e.start,e.size); const out=new Uint8Array(e.size); let s=e.start,p=0; while(s<0xFFFFFFFA && p<e.size){ out.set(ministream.subarray(s*mss, s*mss+Math.min(mss,e.size-p)),p); p+=mss; s=mfat[s]; } return out; };
 const get=n=>{const e=ents.find(x=>x.nm===n); return e?readStream(e):null;};
 const wd=get('WordDocument'); if(!wd) return null; const wv=new DataView(wd.buffer,wd.byteOffset,wd.byteLength);
 const flags=wv.getUint16(0x0A,true); const tbl=get((flags&0x0200)?'1Table':'0Table'); if(!tbl) return null;
 const fcClx=wv.getUint32(0x1A2,true), lcbClx=wv.getUint32(0x1A6,true); const tv=new DataView(tbl.buffer,tbl.byteOffset,tbl.byteLength);
 let p=fcClx; while(tbl[p]===1){ p+=3+tv.getUint16(p+1,true); } if(tbl[p]!==2) return null; const lcb=tv.getUint32(p+1,true); p+=5;
 const n=(lcb-4)/12; const cps=[]; for(let i=0;i<=n;i++) cps.push(tv.getUint32(p+i*4,true)); const pcdO=p+(n+1)*4;
 let txt=''; for(let i=0;i<n;i++){ const fc=tv.getUint32(pcdO+i*8+2,true); const len=cps[i+1]-cps[i]; if(fc&0x40000000){ const o=(fc&0x3FFFFFFF)/2; for(let k=0;k<len;k++){ const b=wd[o+k]; txt+= b<128?String.fromCharCode(b):(b===0x92?"'":(b===0x96||b===0x97?'-':String.fromCharCode(b))); } } else { for(let k=0;k<len;k++) txt+=String.fromCharCode(wv.getUint16(fc+k*2,true)); } }
 return txt;
};

window.fileText=async function(z,n,maxP=80){ const u=z.file(n).asUint8Array(); if(u[0]===0xD0){ const t=docText(u); return t?t.replace(/[\x07\r]/g,' '):null;} if(u[0]===0x25) return await pdfText(u,maxP); return null; };
// ---- choice of narrative files inside a filing ----------------------------------------------
// Fiscal years 2009-2018 (companies' own file names):
window.pickFiles=function(names){
 const nm=names.filter(n=>!/\/$/.test(n));
 const f=(re,ex)=>nm.filter(n=>re.test(n.split('/').pop()) && !(ex&&ex.test(n.split('/').pop())));
 return {bs:f(/balance|^bs[\s._]|financial position|^2_/i, /notes|audit/i)[0], is:f(/income|profit|^pl[\s._]|^pl\.pdf|loss|^3_|comprehensive/i,/notes|audit|cash/i)[0], cf:f(/cash\s?flow|^cfs?[\s._]|^4_/i,/notes|audit/i)[0],
   txt:f(/chairman|director|board report|company ?report|^1_|mgmt|management|md\s?&\s?a|mda|governance|^7_|^9_|cg report|corporate gov/i,/audit|auditor|opinion|cg audit|^8_/i),
   aud:f(/audit|opinion|^10_/i,/governance|cg|^8_/i)[0]};};

// Fiscal years 2019 onwards (MSX standard e-filing names):
window.TEXT_FILES_2019=/CompanyReport|ManagementDi|Chairman|Director|Mgmt|Management Discussion|MD&A|MDA|CooporateGovernanceReport|Corporate Governance Report|CG report|Governance Report/i;
window.TEXT_EXCLUDE_2019=/Auditor|audit opinion|CG audit/i;

// ---- one filing -----------------------------------------------------------------------------
window.codeFiling=async function(symbol, fy, filingZip){
 const z=new JSZip(await (await fetch('/MSMDOCS/FinancialReports/'+encodeURIComponent(filingZip))).arrayBuffer());
 const names=Object.keys(z.files); let txt='', parts=[];
 if(fy>=2019){
  for(const n of names){ if(TEXT_FILES_2019.test(n) && !TEXT_EXCLUDE_2019.test(n)){ const tx=await pdfText(z.file(n).asUint8Array()); if(tx){ txt+=tx+'\n'; parts.push(n.slice(0,40)); } } }
 } else {
  const files=names.filter(n=>!/\/$/.test(n)&&/\.(pdf|docx?)$/i.test(n)); const p=pickFiles(files);
  for(const n of (p.txt||[])){ try{ const tx=await fileText(z,n); if(tx){ txt+=tx+'\n'; parts.push(n.split('/').pop().slice(0,30)); } }catch(e){} }
 }
 return {sym:symbol, fy, ...scoreText(txt), parts:parts.join('|')};
};
