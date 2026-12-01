/* Produce an editable PowerPoint from the PDF deck's layout record. */
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const target=path.resolve(process.argv[2]||path.join(root,'files','Centerland_Presentation.pptx'));
let toolkit;
try {toolkit=await import('@oai/artifact-tool');}
catch(err){
  const base=process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES;
  if(!base)throw err;
  toolkit=await import(pathToFileURL(path.join(base,'@oai/artifact-tool/dist/artifact_tool.mjs')));
}
const {Presentation,PresentationFile}=toolkit;
const scene=JSON.parse(await fs.readFile(path.join(root,'outputs','slide_scene.json'),'utf8'));
const pres=Presentation.create({slideSize:{width:1280,height:720}});
const unit=4/3;
const pos=(x,y,w,h)=>({left:x*unit,top:y*unit,width:w*unit,height:h*unit});
const invisible={fill:'none',width:0,style:'solid'};
for (const [i,items] of scene.entries()){
  const sl=pres.slides.add();
  sl.background.fill=items[0].fill;
  for(const [j,item] of items.entries()){
    if(j===0)continue;
    if(item.kind==='rect'){
      sl.shapes.add({name:'Fill '+j,geometry:'rect',position:pos(item.x,item.y,item.w,item.h),fill:item.fill,line:invisible});
    }else if(item.kind==='line'){
      const dx=item.x2-item.x,dy=item.y2-item.y;
      if(dx===0||dy===0){
        sl.shapes.add({name:'Rule '+j,geometry:'rect',position:pos(Math.min(item.x,item.x2)-(dx===0?item.lw/2:0),Math.min(item.y,item.y2)-(dy===0?item.lw/2:0),Math.abs(dx)||item.lw,Math.abs(dy)||item.lw),fill:item.fill,line:invisible});
      }else{
        const len=Math.hypot(dx,dy),x=(item.x+item.x2)/2,y=(item.y+item.y2)/2;
        sl.shapes.add({name:'Forecast segment '+j,geometry:'rect',position:{...pos(x-len/2,y-item.lw/2,len,item.lw),rotation:Math.atan2(dy,dx)*180/Math.PI},fill:item.fill,line:invisible});
      }
    }else if(item.kind==='image'){
      const bytes=new Uint8Array(await fs.readFile(path.join(root,item.path)));
      sl.images.add({blob:bytes,contentType:'image/png',alt:'Decision-support dashboard scenario',position:pos(item.x,item.y,item.w,item.h)});
    }else{
      const serif=item.face==='Times-Roman';
      const el=sl.shapes.add({name:item.text.slice(0,65)||('Text '+j),geometry:'textbox',position:pos(item.x,item.y-item.size*1.025,Math.max(item.w*1.06+5,15),item.size*1.38),fill:'none',line:invisible});
      el.text=item.text;
      el.text.style={typeface:serif?'Times New Roman':item.face==='Courier'?'Courier New':'DejaVu Sans',fontSize:item.size*unit,color:item.fill,bold:item.face==='Bold',italic:item.face==='Italic',alignment:'left',verticalAlignment:'top',autoFit:'none',wrap:'none',insets:0};
    }
  }
}
await fs.mkdir(path.dirname(target),{recursive:true});
const file=await PresentationFile.exportPptx(pres);await file.save(target);
console.log('Created '+target);
