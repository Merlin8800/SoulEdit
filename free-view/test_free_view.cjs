const fs=require('fs'),vm=require('vm'),assert=require('assert');
function make(file,real=false){let nodes={};function node(){return {value:'20',checked:false,style:{},children:[],append(...x){this.children.push(...x)},replaceChildren(){this.children=[]},getBoundingClientRect(){return {width:1400,height:1000,left:0,top:0}},getContext(){return new Proxy({},{get:()=>()=>{}})}}}
 let cv=node();cv.getBoundingClientRect=()=>({width:1400,height:1000,left:0,top:0});nodes.c=cv;nodes.glc=node();nodes.profile=node();nodes.profile.value='viewer';class FakeGPU{constructor(){this.stats={triangles:0,vertices:0,uploads:0}}sync(){}render(){}invalidate(){}}class FakeImage{constructor(){this.complete=false}set src(v){this._src=v}get src(){return this._src}}let c={SoulEditWebGLRenderer:FakeGPU,Image:FakeImage,URLSearchParams,location:{search:''},document:{body:{innerHTML:''},getElementById(id){const fresh=!nodes[id];let n=nodes[id]??=node();if(fresh&&id==='radius')n.value='50';if(fresh&&id==='iconSize')n.value='12';if(fresh&&id==='range')n.checked=true;return n},createElement:node,createTextNode:x=>x},window:{},alert(){},console};vm.createContext(c);vm.runInContext(fs.readFileSync(require('path').join(__dirname,'..','viewer_asset_registry.js'),'utf8'),c);vm.runInContext(fs.readFileSync(require('path').join(__dirname,'master-furnishings.js'),'utf8'),c);vm.runInContext(fs.readFileSync(require('path').join(__dirname,'world-objects.js'),'utf8'),c);vm.runInContext(fs.readFileSync(file,'utf8').split('<script>')[1].split('</script>')[0],c);vm.runInContext('load(SAMPLE)',c);return {c,nodes,cv}}
const {c,nodes,cv}=make(require('path').join(__dirname,'viewer.html'),true);
vm.runInContext(`
if(parts.length!==408)throw Error('count');
if(parts.filter(o=>o.group==='Chest').length!==13)throw Error('storage');
if(parts.find(o=>o.id==='399').group!=='Ropeways / Power Mine')throw Error('windmill');
if(parts.find(o=>o.id==='398').group!=='Bonfire')throw Error('fire');
if(parts.some(o=>o.polys.flat().flat().some(x=>!Number.isFinite(x))))throw Error('finite');
for(let id of ['320','321','406','407']){let o=parts.find(o=>o.id===id),v=mesh(o).flat();let max=i=>Math.max(...v.map(p=>p[i])),min=i=>Math.min(...v.map(p=>p[i]));if(max(0)-min(0)!==3||max(1)-min(1)!==3)throw Error('stair footprint');if(max(2)!==1.5||min(2)<-1.71)throw Error('stair rise')}
let o=parts.find(o=>o.id==='406'),renamed={...o,name:'Renamed Chest'};if(JSON.stringify(mesh(o))!==JSON.stringify(mesh(renamed)))throw Error('display name changed geometry');
if(category({...o,bp:'BP_Unknown',name:'Nightstone Wall'})!=='Unknown/Unmapped (Experimental)')throw Error('unknown guessed');
if(PALETTE[8][0]!=='Gold'||PALETTE[3][0]!=='Brown'||PALETTE[11])throw Error('palette');
$('all').onclick();if(selected.has('398')||selected.has('399')||selected.has('402'))throw Error('painting markers');let save=parts.find(o=>selected.has(o.id));let prev=save.color;$('dye').value='5';$('apply').onclick();if(save.color!==PALETTE[5][1])throw Error('paint');$('undo').onclick();
`,c);
vm.runInContext(`if(save.color!==prev)throw Error('undo');selected.clear();draw();`,c);
console.log('PASS: expanded house classification, geometry, palette and preview controls');vm.runInContext(`
const coverage=window.soulEditAnalyzeBonfireCoverage();
if(coverage.threshold!==.70||coverage.radius!==50||coverage.applicable<=0)throw Error('bonfire geometry coverage');
if(coverage.missed.includes('399'))throw Error('ropeway counted in bonfire coverage');
if(!(uncoveredSections instanceof Set))throw Error('uncovered highlight set');
$('radius').value='55';const moddedCoverage=window.soulEditAnalyzeBonfireCoverage();if(moddedCoverage.radius!==55)throw Error('custom bonfire radius reset');$('radius').value='50';
window.soulEditSetComfortHotspots([{point:[1,2,3],total:9000,level:10},{point:[4,5,6],total:7000,level:9},{point:[7,8,9],total:5500,level:8},{point:[10,11,12],total:4200,level:7},{point:[13,14,15],total:3000,level:6}]);
if(comfortHotspots.length!==4||comfortHotspots[0].total!==9000)throw Error('comfort hotspot overlay');
`,c);
console.log('PASS combined 70% geometry bonfire coverage and uncovered-section highlighting');vm.runInContext(`
for(const [id,name] of Object.entries({350:'Purple',351:'Blue',352:'Brown',354:'Orange',361:'Black',362:'White',363:'Pink',366:'Yellow'})){let o=parts.find(p=>p.id===id);if(PALETTE[o.f.JianZhuColorTypeID][0]!==name)throw Error('dye '+id)}
for(let o of parts){let fn=null;if(o.id==='399')fn=([x,y,z])=>[x,y,z+.5];if(['243','244'].includes(o.id)){let tip=mesh(o)[0].reduce((a,b)=>b[2]<a[2]?b:a);fn=([x,y,z])=>[tip[0]-x,tip[1]-y,z]}if(o.group==='Door/Window'&&/window/.test(lookup[o.bp]?.shape||''))fn=([x,y,z])=>[x,y,z-.5];if(fn&&JSON.stringify(calibratedMesh(o))!==JSON.stringify(mesh(o).map(f=>f.map(fn))))throw Error('offset '+o.id)}
selected.clear();$('letters').checked=true;
for(let o of parts.filter(o=>['Stair','Door/Window'].includes(o.group))){if(!['D','W','S'].includes(pieceLabel(o)))throw Error('letter');$('letters').checked=false;if(pieceLabel(o)!=='')throw Error('toggle');selected.add(o.id);if(pieceLabel(o)!=='['+o.id+']')throw Error('selected ID');selected.clear();$('letters').checked=true}
`,c);
console.log('PASS: corrected dyes, offsets and D/W/S toggle');
for(const filename of ['MissingFurnishings1.ini','MissingFurnishings2.ini','MissingFurnishings3.ini','MissingFurnishings5.ini','MissingTestCheck.ini','MissingTestCheck(1).ini']){
 c.worldFixture=fs.readFileSync(require('path').join(__dirname,'fixtures',filename),'utf8');vm.runInContext(`load(worldFixture);if(parts.some(o=>!o.bp))throw Error('fixture parse');`,c);
}
vm.runInContext(`
const cases={BP_SiWangBaoGuo:'Death Package',BP_SiWangBaoGuo_Boss:'Death Package',BP_BaoXiang_S_YJ_ManRen_05C:'World NPC Storage',BP_BaoXiang_ZhiHui_DaXingBuLuo_HuAnSenLin_Jin:'World NPC Storage',BP_RuinsBox_Sand_NO25_B:'World NPC Storage',BP_TribeBox_MediumTribe_DesertWolf01_Rare:'World NPC Storage',BP_Treasure_Weather_Duststorm_Luxury:'World NPC Storage',BP_JianZhu_YiJiMianJuXiuFu_000:'Mysterious Table (Wild)',BP_JianZhu_DiXiaCheng_002:'Dungeon',BP_Portal_DungeonEgypt_Lv50:'Dungeon',BP_JianZhuJingJiChang_ZL00:'Arena (World)',BP_ShuJuKu_muzhiming002:'Ancient Casket',BP_NoteBox_DLC_001:'Ancient Note Box',BP_JianZhu_ShiBei101:'Ancient Tablet',BP_Building_Tablet_008:'Ancient Tablet',BP_Building_HolyTablet_001:'Ancient Tablet',BP_AreaChuanSongMen_ZhaoZeDi_01:'Map Regional Portal',BP_RegionalPortal_AreaNO11:'Map Regional Portal',BP_JianZhu_KuangMai_Copper1:'Copper Vein',BP_JianZhu_KuangMai_Tin:'Tin Vein',BP_JianZhu_KuangMai_Coal1:'Coal Vein',BP_JianZhu_KuangMai_Iron2:'Iron Vein',BP_BuLuo_JiTan_Base:'Tribal Sacrifice Altar',BP_BuLuo_JiTan_DLC:'Shifting Sands Tribal Sacrifice Altar',BP_JianZhu_KuaFu:'Temple Top Portal',BP_JianZhu_KuaDiTu:'Giant Cross-World Map Portal'};
for(const [bp,label] of Object.entries(cases)){const s=worldObjectSpec(bp);if(!s||s.label!==label||category({bp})!==WORLD_CATEGORY)throw Error('world rule '+bp)}
for(const bp of ['BP_ZhongZhi_ZuoWu_Pumpkin_Crop_R','BP_Plant_Crop_Potato_L']){const s=worldObjectSpec(bp);if(!s||s.label!=='Agricultural Growth'||s.category!=='Agricultural Growth'||category({bp})!=='Agricultural Growth')throw Error('growth rule '+bp)}
if(worldObjectSpec('BP_GongZuoTai_JinShuXiang')||worldObjectSpec('BP_JianZhuChuanSongMenLevel1')||worldObjectSpec('BP_JianZhu_KuaFu_ZhanChangList'))throw Error('world/player conflict');
for(const bp of ['BP_JianZhu_ZhuangShi_Flowers_1','BP_JianZhu_ZhuangShi_Flowers_2']){const m=MASTER_FURNISHINGS[bp];if(!m||m.group!=='Decorative Greenery - Flowers'||m.value!==50||m.stack!==4)throw Error('flower group')}
let ladder={bp:'BP_JianZhu_PaTi_2'},vs=mesh(ladder).flat(),lo=[0,1,2].map(i=>Math.min(...vs.map(v=>v[i]))),hi=[0,1,2].map(i=>Math.max(...vs.map(v=>v[i])));if(category(ladder)!=='Stair'||Math.abs((hi[1]-lo[1])-1)>1e-9||lo[2]!==-3||hi[2]!==0)throw Error('ladder model');
if(Number($('iconSize').value)!==12)throw Error('icon default');
`,c);
console.log('PASS world exact/regex precedence, six fixtures, player conflicts, flowers, ladder and icon scale');
for(const filename of ['PlantGrowth_250.png','WorldNPCChest_250.png','AncientCasket_250.png','AncientTablet_250.png','BP_BuLuo_JiTan_Base_250.png','BP_BuLuo_JiTan_DLC_250.png','BP_JianZhu_KuaDiTu_250.png','BP_JianZhu_KuaFu_250.png','DeathPackageLostItems_250.png','map-regional-portal.png']){
 const data=fs.readFileSync(require('path').join(__dirname,'assets',filename));
 if(data.toString('ascii',1,4)!=='PNG'||data.readUInt32BE(16)>250||data.readUInt32BE(20)>250)throw Error('asset bounds '+filename);
}
console.log('PASS ten persistent icon assets are valid PNGs within 250x250');
c.compassFixture=fs.readFileSync(require('path').join(__dirname,'fixtures','CompassTest.ini'),'utf8');
vm.runInContext(`{
 const compass=parse(compassFixture);referenceYaw=compass.referenceYaw;
 if(Math.abs(referenceYaw+91.334023)>1e-6||Math.abs(compassNorthLocalDeg()-1.334023)>1e-6)throw Error('compass reference yaw');
 const foundation=compass.find(o=>o.id==='0'),wall=compass.find(o=>o.id==='1'),wallBearing=Math.atan2(wall.p[1]-foundation.p[1],wall.p[0]-foundation.p[0])*180/Math.PI;
 if(Math.abs(normalizeDeg(wallBearing-compassNorthLocalDeg()))>.05)throw Error('north calibration');
 load(compassFixture);draw();if(Math.abs(referenceYaw+91.334023)>1e-6)throw Error('compass load');load(SAMPLE);
}`,c);
console.log('PASS compass absolute-north calibration against north-wall fixture (within 0.05 degrees)');
vm.runInContext('load(SAMPLE)',c);

vm.runInContext(`
let cutBefore=$('cut').value,fire=parts.find(o=>o.group==='Bonfire');$('cut').value=-1000;
$('keepBonfire').checked=false;if(visible(fire))throw Error('cutaway fire');
$('keepBonfire').checked=true;if(!visible(fire))throw Error('keep fire');
enabled.delete('Bonfire');if(visible(fire))throw Error('bonfire layer');enabled.add('Bonfire');
$('cut').value=cutBefore;draw();
`,c);
console.log('PASS bonfire cutaway exemption and layer control');
c.stoneSample=fs.readFileSync(require('path').join(__dirname,'3dHouseTest-Stone.ini'),'utf8');
vm.runInContext(`
const originalParts=parts,stoneRecords=parse(stoneSample),stoneFields=JSON.stringify(stoneRecords.map(o=>o.f));load(stoneSample);
if(parts.length!==originalParts.length)throw Error('tier count');
for(let i=0;i<parts.length;i++){let a=originalParts[i],b=parts[i];if(a.id!==b.id||a.group!==b.group||a.color!==b.color||JSON.stringify(a.polys)!==JSON.stringify(b.polys))throw Error('tier mismatch '+b.id)}
if(JSON.stringify(parts.map(o=>o.f))!==stoneFields)throw Error('stone fields mutated');
if(parts.filter(o=>o.group==='Chest').length!==13)throw Error('stone storage');
load(SAMPLE);
`,c);
console.log('PASS all 408 stone meshes, categories and colors match; source fields preserved');
vm.runInContext(`
for(const sample of [SAMPLE,stoneSample]){load(sample);for(const id of ['243','244']){const o=parts.find(p=>p.id===id),raw=mesh(o)[0],out=calibratedMesh(o)[0],i=raw.findIndex(p=>p[2]===Math.min(...raw.map(v=>v[2])));if(JSON.stringify(out[i])!==JSON.stringify([0,0,raw[i][2]]))throw Error('lower tip not at anchor '+id);for(let j=0;j<raw.length;j++){for(let axis=0;axis<2;axis++)if(Math.abs((raw[j][axis]-raw[i][axis])+(out[j][axis]-out[i][axis]))>1e-9)throw Error('pivot yaw');if(raw[j][2]!==out[j][2])throw Error('roof height changed')}}}
load(SAMPLE);
`,c);
console.log('PASS inverted roof lower tips at BP anchors and 180-degree yaw verified in both tiers');
vm.runInContext(`
for(const [id,neighbors] of [['243',['242','241']],['244',['240','242']]]){const o=parts.find(p=>p.id===id),top=o.polys[0],low=top.reduce((a,b)=>a[2]<b[2]?a:b);if(Math.hypot(...low.map((q,i)=>q-o.p[i]))>1e-8)throw Error('world anchor '+id);for(const n of neighbors){const peak=parts.find(p=>p.id===n).polys[0].reduce((a,b)=>a[2]>b[2]?a:b);if(!top.some(p=>Math.hypot(...p.map((q,i)=>q-peak[i]))<.003))throw Error('neighbor seam '+id+' '+n)}}
`,c);
console.log('PASS roof attachment tips and neighboring roof seams (within 3mm)');
if(process.argv.includes('--large')){
 vm.runInContext(String.raw`
 let template=parts[0].f,text='[Overview]\n[JiZhunDian]\nJiZhunDianScale=1,1,1\n';
 for(let i=0;i<12000;i++){const f={...template,RelativeLocation:((i%120)*300)+','+(Math.floor(i/120)*300)+',0'};text+='['+i+']\n'+Object.entries(f).map(([k,v])=>k+'='+v).join('\n')+'\n'}
 load(text);if(parts.length!==12000||!Number.isFinite(zoom))throw Error('large fit');reset();draw();
 `,c);
 console.log('PASS 12000-piece synthetic load, camera fit/reset and draw');
}
vm.runInContext(`
load(SAMPLE);az+=.11;draw();preparePickFaces();
for(const o of parts){if(!visible(o)||OBJECT_ICONS[o.bp]||['Unknown/Unmapped (Experimental)','Bonfire'].includes(o.group))continue;for(let i=0;i<o.render.vertices.length;i++){const expected=project(o.render.vertices[i]);if(expected.some((v,j)=>Math.abs(v-o.render.screen[i][j])>1e-8))throw Error('cached projection')}}
`,c);
const pending=[];c.requestAnimationFrame=fn=>pending.push(fn);vm.runInContext('requestDraw();requestDraw();requestDraw()',c);assert.equal(pending.length,1);pending.shift()();delete c.requestAnimationFrame;
console.log('PASS click-time projections and coalesced GPU camera redraw scheduling');
for(const filename of ['WoodenBarrierSet.ini','StoneBarrierSet.ini','BlackStoneBarrierSet.ini','SandStoneBarrierSet.ini','CarveStoneBarrierSet.ini']){
 c.barrierSample=fs.readFileSync(require('path').join(__dirname,filename),'utf8');
 vm.runInContext(`
 {load(barrierSample);const rawFields=JSON.stringify(parse(barrierSample).map(o=>o.f));
 for(const o of parts){const spec=BARRIERS[o.bp];if(!spec)continue;
  const vs=mesh(o).flat(),lo=[0,1,2].map(i=>Math.min(...vs.map(v=>v[i]))),hi=[0,1,2].map(i=>Math.max(...vs.map(v=>v[i]))),size=hi.map((v,i)=>v-lo[i]);
  const expect=spec.kind==='wall'?[3,6,spec.height]:spec.kind==='frame'?[3,6,spec.peak?10:9]:spec.kind==='gate'?[.1,4.8,7.2]:[3,3,spec.height];
  if(size.some((v,i)=>Math.abs(v-expect[i])>1e-9))throw Error('barrier size '+o.bp);
  if(category({...o,name:'Wrong swapped display label'})!==o.group||JSON.stringify(mesh({...o,name:'Wrong swapped display label'}))!==JSON.stringify(mesh(o)))throw Error('barrier name dependence');
  const fixed=calibratedMesh(o);for(let f=0;f<fixed.length;f++)for(let i=0;i<fixed[f].length;i++){const a=mesh(o)[f][i],b=fixed[f][i];if(a[0]!==b[0]||a[1]!==b[1]||Math.abs(b[2]-(a[2]-3))>1e-9)throw Error('barrier anchor offset');}
  if(spec.kind==='gate'){const frame=parts.find(p=>BARRIERS[p.bp]?.kind==='frame'),minZ=Math.min(...o.polys.flat().map(v=>v[2])),frameBottom=Math.min(...frame.polys.flat().map(v=>v[2]));if(Math.abs(minZ-frameBottom)>1e-5)throw Error('gate pivot')}
 }
 if(parts.some(o=>o.group==='Unknown/Unmapped (Experimental)'))throw Error('unknown barrier sample');
 if(JSON.stringify(parts.map(o=>o.f))!==rawFields)throw Error('barrier fields changed');}
 `,c);
}
vm.runInContext('load(SAMPLE)',c);
console.log('PASS five barrier sets, dimensions, name-independent BP mapping, gate offsets and source preservation');
c.missingSample=fs.readFileSync(require('path').join(__dirname,'MissingPieces.ini'),'utf8');
vm.runInContext(`
{load(missingSample);if(parts.length!==22)throw Error('missing piece count');
const extent=o=>{let v=o.polys.flat();return [Math.min(...v.map(p=>p[2])),Math.max(...v.map(p=>p[2]))]};
const frame=parts.find(o=>o.id==='15'),door=parts.find(o=>o.id==='19'),pillar=parts.find(o=>o.id==='16'),foundation=parts.find(o=>o.id==='14');
for(const [o,dims] of [[frame,[.2,3,4.5]],[door,[.1,2.4,3.6]],[pillar,[.5,.5,6]]]){const v=mesh(o).flat();for(let i=0;i<3;i++)if(Math.abs(Math.max(...v.map(p=>p[i]))-Math.min(...v.map(p=>p[i]))-dims[i])>1e-8)throw Error('tall dimensions');if(JSON.stringify(mesh(o))!==JSON.stringify(mesh({...o,name:'Wrong label'})))throw Error('special label')}
if(Math.abs(extent(door)[0]-extent(frame)[0])>1e-5)throw Error('tall door foot');
if(Math.abs(extent(pillar)[0]-extent(foundation)[1])>1e-5)throw Error('pillar foot');
for(const id of ['20','21'])if(Math.abs(extent(parts.find(o=>o.id===id))[1]-extent(frame)[1])>1e-5)throw Error('4.5m alignment');
if(JSON.stringify(parts.map(o=>o.f))!==JSON.stringify(parse(missingSample).map(o=>o.f)))throw Error('missing fields');load(SAMPLE)}
`,c);
console.log('PASS tall dimensions, foundation/door pivots and wall-stack alignment');
c.inlaySample=fs.readFileSync(require('path').join(__dirname,'MissingPieces2.ini'),'utf8');
vm.runInContext(`
{load(inlaySample);if(parts.length!==46||parts.some(o=>o.group==='Unknown/Unmapped (Experimental)'))throw Error('inlay fixture classification');const before=JSON.stringify(parts.map(o=>o.f)),trap=parts.find(o=>o.id==='9');
const bounds=vs=>[0,1,2].map(i=>[Math.min(...vs.map(v=>v[i])),Math.max(...vs.map(v=>v[i]))]);
for(const o of parts){if(INLAYS[o.bp]){const spec=INLAYS[o.bp],b=bounds(mesh(o).flat()),expect=spec.corner?[spec.height,spec.height,spec.height]:[spec.height,3,spec.height];for(let i=0;i<3;i++)if(Math.abs(b[i][1]-b[i][0]-expect[i])>1e-8)throw Error('inlay dims');if(b[2][0]!==0)throw Error('inlay anchor')}
 if(VALVE_TRAPS.has(o.bp)){const b=bounds(mesh(o).flat());if(b[0][1]-b[0][0]!==3||b[1][1]-b[1][0]!==3||b[2][0]!==-2.6)throw Error('open trap');const floor=parts.find(p=>p.id===String(Number(o.id)-5));if(Math.abs(o.p[2]-Math.max(...floor.polys.flat().map(v=>v[2])))>1e-5)throw Error('trap level')}}
selected=new Set(['9']);trap.color='#123456';const otherGeometry=JSON.stringify(parts.filter(o=>!VALVE_TRAPS.has(o.bp)).map(o=>o.polys));
$('trapsOpen').checked=false;$('trapsOpen').onchange();if(bounds(mesh(trap).flat())[2][0]!==-.2)throw Error('closed trap');
if(trap.color!=='#123456'||!selected.has('9'))throw Error('preview loses edit');
if(JSON.stringify(parts.filter(o=>!VALVE_TRAPS.has(o.bp)).map(o=>o.polys))!==otherGeometry||JSON.stringify(parts.map(o=>o.f))!==before)throw Error('preview mutates source');
$('trapsOpen').checked=true;$('trapsOpen').onchange();load(SAMPLE)}
`,c);
console.log('PASS valve preview toggle, floor alignment, inlay dimensions, and edit/source preservation');
vm.runInContext(`
{const standard=parts.find(o=>o.group==='Pillar'&&!/half/.test(lookup[o.bp]?.shape||''));
for(const [bp,kind] of Object.entries(SANDSTONE_SEGMENTS)){const o={...standard,bp,name:'Ignored label',group:'Pillar'},v=calibratedMesh(o).flat(),diameter=kind==='square'?1:2.4;
for(let i=0;i<2;i++)if(Math.abs(Math.max(...v.map(p=>p[i]))-Math.min(...v.map(p=>p[i]))-diameter)>1e-9)throw Error('segment diameter');
if(Math.abs(Math.min(...v.map(p=>p[2]))+2.7)>1e-9||Math.abs(Math.max(...v.map(p=>p[2]))-.3)>1e-9)throw Error('pillar anchor');
if(category(o)!=='Pillar')throw Error('pillar layer');
if(kind==='round'&&v.some(p=>Math.abs(Math.hypot(p[0],p[1])-1.2)>1e-9))throw Error('pillar radius');
}}
`,c);
console.log('PASS six Sandstone segment BP widths/radii, pillar anchors and classification');
c.storageSample=fs.readFileSync(require('path').join(__dirname,'FinalStorageTest.ini'),'utf8');
vm.runInContext(`
{load(storageSample);const storage=parts.filter(o=>o.group==='Chest');
if(parts.length!==55||storage.length!==35||new Set(storage.map(o=>o.bp)).size!==11)throw Error('storage coverage');
for(const o of storage){const spec=STORAGE_VISUALS[o.bp],m=storageModel(o);if(!spec||structural(o))throw Error('storage classification');
if(m.styles.length!==m.polys.length)throw Error('storage face styles');
if(spec.h){const vs=m.polys.slice(0,6).flat(),extent=i=>Math.max(...vs.map(v=>v[i]))-Math.min(...vs.map(v=>v[i]));
if(Math.abs(extent(0)-spec.d)>1e-8||Math.abs(extent(1)-spec.w)>1e-8)throw Error('storage footprint');
const all=m.polys.flat(),top=Math.max(...all.map(v=>v[2])),bottom=Math.min(...all.map(v=>v[2]));if(Math.abs(bottom)>1e-8||Math.abs(top-spec.h)>.01)throw Error('storage height');}
}
for(const [top,bottom,h] of [[23,22,2],[29,28,1],[35,34,1],[41,40,.5],[47,44,.5]]){if(Math.abs(parts.find(o=>o.id===String(top)).p[2]-parts.find(o=>o.id===String(bottom)).p[2]-h)>1e-5)throw Error('stack spacing');}
for(const id of ['49','50']){draw();const hit=spriteHits.find(s=>s.o.id===id);if(!hit)throw Error('stash sprite');drag={move:0};c.onpointerup({clientX:hit.x,clientY:hit.y,ctrlKey:false});if(!selected.has(id))throw Error('stash selection');}
if(JSON.stringify(parts.map(o=>o.f))!==JSON.stringify(parse(storageSample).map(o=>o.f)))throw Error('storage source mutation');load(SAMPLE);}
`,c);
console.log('PASS 35 storage objects, 11 BP classes, dimensions, stacking, stash picking and source preservation');

vm.runInContext(`
{const base=parts.find(o=>o.id==='243');
for(const bp of ['BP_JianZhu_DaoZhiSanJiaoXieWuDing_4_1','BP_JianZhu_DaoZhiSanJiaoXieWuDing26_4_1']){
for(const yaw of [0,90,180,270]){const o={...base,bp,r:[0,yaw,0]},before=JSON.stringify([o.f,o.p,o.r,o.s]),raw=mesh(o),out=calibratedMesh(o),tip=raw[0].reduce((a,b)=>b[2]<a[2]?b:a);
if(Math.abs(Math.max(...out.flat().map(v=>v[2]))-(bp.includes('26_')?1.5:3))>1e-9)throw Error('gable rise');
for(let f=0;f<raw.length;f++)for(let i=0;i<raw[f].length;i++){const a=raw[f][i],b=out[f][i];if(Math.abs(b[0]-(tip[0]-a[0]))>1e-9||Math.abs(b[1]-(tip[1]-a[1]))>1e-9||b[2]!==a[2])throw Error('gable anchor rotation');}
const i=raw[0].indexOf(tip),world=transform(out[0][i],o);if(Math.hypot(...world.map((v,k)=>v-o.p[k]))>1e-8)throw Error('gable world tip');
if(before!==JSON.stringify([o.f,o.p,o.r,o.s]))throw Error('gable mutates record');
}}}
`,c);
console.log('PASS full/half inverted gable tip anchoring across four rotations; heights and source unchanged');
for(const name of ['RopewayTests.ini','PowerMine.ini']){
 c.utilitySample=fs.readFileSync(require('path').join(__dirname,name),'utf8');
 vm.runInContext(`{load(utilitySample);const before=JSON.stringify(parts.map(o=>o.f)),utility=parts.filter(o=>ROPEWAYS[o.bp]||o.bp===POWER_MINE);
 if(utility.length!==(parts.length===35?8:1))throw Error('utility fixture coverage');
 for(const o of utility){if(o.group!=='Ropeways / Power Mine'||structural(o)||!visible(o))throw Error('utility layer');
 if(ROPEWAYS[o.bp]){const spec=ROPEWAYS[o.bp],v=mesh(o).flat();const lo=Math.min(...v.map(p=>p[2])),hi=Math.max(...v.map(p=>p[2]));if(lo!==0||hi!==spec.height)throw Error('ropeway height');if(Math.abs(Math.max(...v.map(p=>Math.hypot(p[0],p[1])))-(spec.cap?1:.75))>1e-8)throw Error('ropeway radius');if(category({...o,name:'Wrong name'})!==o.group)throw Error('name dependency');
 if(JSON.stringify(calibratedMesh(o))!==JSON.stringify(mesh(o)))throw Error('unwanted ropeway calibration');
 }else{draw();const hit=spriteHits.find(s=>s.o===o);if(!hit)throw Error('mine icon missing');drag={move:0};c.onpointerup({clientX:hit.x,clientY:hit.y,ctrlKey:false});if(!selected.has(o.id))throw Error('mine picking');}}
 enabled.delete('Ropeways / Power Mine');draw();if(utility.some(visible)||faces.some(f=>utility.includes(f.o))||spriteHits.some(s=>utility.includes(s.o)))throw Error('utility toggle');enabled.add('Ropeways / Power Mine');
 {const ropeChests=parts.filter(o=>o.bp==='BP_Conveyor_DaMuXiang');if(ropeChests.some(o=>o.group!=='Chest')||!STORAGE.BP_Conveyor_DaMuXiang.restart_notice)throw Error('ropeway chest mapping');}
 if(JSON.stringify(parts.map(o=>o.f))!==before)throw Error('utility source changed');load(SAMPLE);}`,c);
}
console.log('PASS ropeway BP dimensions/anchors, shared layer, ropeway chest mapping, mine icon picking and source preservation');
vm.runInContext(`{
 load(FLOAT_SAMPLE);if(parts.length!==2628)throw Error('FloatTest count');const rainforest=parts.find(o=>o.id==='2597');if(!rainforest||rainforest.bp!=='BP_JianZhu_ZhuangShi_Plant_Rainforest_3'||rainforest.group!=='Mapped Furnishings'||MASTER_FURNISHINGS[rainforest.bp].group!=='Decorative Greenery - Rainforest'||MASTER_FURNISHINGS[rainforest.bp].value!==50||MASTER_FURNISHINGS[rainforest.bp].stack!==4)throw Error('master furnishing catalog connection');
 const before=JSON.stringify(parts.map(o=>o.f)),floats=parts.filter(o=>o.bp===FLOAT_FOUNDATION),glass=parts.filter(o=>GLASS_WALLS[o.bp]),icons=parts.filter(o=>SPECIAL_ICONS[o.bp]);
 if(floats.length!==72||glass.length!==5||icons.length!==4)throw Error('float coverage');
 const dims=v=>[0,1,2].map(i=>Math.max(...v.map(p=>p[i]))-Math.min(...v.map(p=>p[i])));
 for(const o of floats){if(JSON.stringify(dims(mesh(o).flat()))!=='[3,3,3]'||paintable(o))throw Error('floating dims/paint');if(mesh(o)[0].some(v=>v[2]!==0)||mesh(o)[1][2][2]!==-3)throw Error('floating downward');
 if(baseColor({...o,f:{...o.f,bJianZhuColorChanged:'True',JianZhuColorTypeID:'1'}})!=='#454e58')throw Error('floating dye');}
 for(const o of glass){if(JSON.stringify(dims(mesh(o).flat()))!==JSON.stringify([.2,3,GLASS_WALLS[o.bp]])||!paintable(o)||surfaceAlpha(o,false)>=1||surfaceAlpha(o,false)<=0)throw Error('glass dims/alpha');}
 const o=glass[0];o.f={...o.f,bJianZhuColorChanged:'True',JianZhuColorTypeID:'1'};o.original=o.color=baseColor(o);
 $('showPaint').checked=true;if(savedPaintVisibleColor(o)!==PALETTE[1][1])throw Error('saved dye on');
 $('showPaint').checked=false;if(savedPaintVisibleColor(o)!=='#aecdd7')throw Error('saved dye off');
 o.color='#123456';if(savedPaintVisibleColor(o)!=='#123456')throw Error('preview lost');
 if(baseColor({...o,f:{...o.f,bJianZhuColorChanged:'False'}})!=='#aecdd7')throw Error('false paint flag');
 load(FLOAT_SAMPLE);selected=new Set(floats.map(o=>o.id));$('apply').onclick();if(parts.filter(o=>o.bp===FLOAT_FOUNDATION).some(o=>o.color!=='#454e58'))throw Error('floating preview painting');
 for(const icon of parts.filter(o=>SPECIAL_ICONS[o.bp])){draw();const h=spriteHits.find(s=>s.o===icon);if(!h)throw Error('special icon');drag={move:0};c.onpointerup({clientX:h.x,clientY:h.y,ctrlKey:false});if(!selected.has(icon.id))throw Error('special picking');}
 enabled.delete('Special objects');draw();if(spriteHits.some(s=>SPECIAL_ICONS[s.o.bp]))throw Error('special layer toggle');enabled.add('Special objects');
 if(JSON.stringify(parts.map(o=>o.f))!==before)throw Error('float fields changed');
 const tree={...parts[0],bp:TREE_FOUNDATION,group:'Foundation'},m=mesh(tree),v=m.flat();
 if(m.length!==38||JSON.stringify(dims(v))!=='[3,3,3]'||!paintable(tree))throw Error('tree geometry');
 if(m[0].some(p=>p[2]!==.3)||m[1].some(p=>p[2]!==-2.7))throw Error('tree top bottom');
 for(let side=0;side<4;side++){const face=m[2+side*9],axis=side%2,d=dims(face);if(Math.abs(d[1-axis]-2.7)>1e-8||Math.abs(d[2]-2.7)>1e-8||face.some(p=>Math.abs(Math.abs(p[axis])-1.4)>1e-8))throw Error('tree inset dimensions/depth');}
 for(const spec of Object.values(ROPEWAYS).filter(s=>s.cap)){const v=ropewayMesh(spec).flat().filter(p=>p[2]===spec.height);if(v.some(p=>Math.abs(Math.hypot(p[0],p[1])-1)>1e-8))throw Error('ropeway flat wide top');}
 $('showPaint').checked=true;load(SAMPLE);
}`,c);
console.log('PASS FloatTest classes, floating paint exclusion, glass translucency, saved-paint toggle, icon selection, tree recesses and ropeway frustums');
for(const name of ['TreeFoundation.ini','FloatingFoundations.ini']){
 c.foundationSample=fs.readFileSync(require('path').join(__dirname,name),'utf8');
 vm.runInContext(`{load(foundationSample);const before=JSON.stringify(parse(foundationSample).map(o=>o.f));for(const o of parts){if(o.bp===FLOAT_FOUNDATION){const floor=parts.find(p=>p.id==='3'),top=o.polys[0];if(top.some(v=>Math.abs(v[2]-floor.p[2])>1e-8))throw Error('floating top floor alignment');}if(o.bp===TREE_FOUNDATION&&o.group!=='Foundation')throw Error('tree classification');}if(JSON.stringify(parts.map(o=>o.f))!==before)throw Error('foundation source mutation');load(SAMPLE);}`,c);
}
console.log('PASS tree/floating fixtures and floating-to-floor top alignment');
vm.runInContext(`{
 load(FLOAT_SAMPLE);const source=JSON.stringify(parts.map(o=>o.f));
 for(const id of ['2153','2154','2421','2422']){const o=parts.find(p=>p.id===id),raw=mesh(o),fixed=calibratedMesh(o),wall=id==='2153'||id==='2154';for(let i=0;i<raw.length;i++)for(let j=0;j<raw[i].length;j++){const a=raw[i][j],b=fixed[i][j],expect=wall?[-a[0],-a[1],a[2]-1.5]:[a[0],a[1],a[2]+1.5];if(b.some((v,k)=>Math.abs(v-expect[k])>1e-9))throw Error('Carvestone local correction '+id);}}
 const all=parts,target=parts.find(o=>GLASS_WALLS[o.bp]);parts=[target];reset();$('profile').value='dye';$('profile').onchange();$('clickPaint').checked=true;$('dye').value='1';
 const click=()=>{draw();preparePickFaces();const face=faces[faces.length-1],x=face.ps.reduce((s,p)=>s+p[0],0)/face.ps.length,y=face.ps.reduce((s,p)=>s+p[1],0)/face.ps.length;drag={move:0};c.onpointerup({clientX:x,clientY:y,ctrlKey:false});};
 const original=target.color;click();if(target.color!==PALETTE[1][1]||history.length!==1||!selected.has(target.id))throw Error('click paint '+target.color+' '+history.length+' '+selected.has(target.id)+' '+profile());
 click();if(history.length!==1)throw Error('redundant undo entry');$('undo').onclick();if(target.color!==original)throw Error('click undo');
 $('clickPaint').checked=false;click();if(target.color!==original||history.length)throw Error('normal selection paints');
 $('clickPaint').checked=true;const floating=all.find(o=>o.bp===FLOAT_FOUNDATION);parts=[floating];reset();const old=floating.color;draw();preparePickFaces();if(faces.length||!profileVisible(floating)||profilePickable(floating)||floating.color!==old||history.length)throw Error('protected dye reference surface');
 parts=[target];reset();draw();preparePickFaces();const face=faces[faces.length-1];drag={move:10};c.onpointerup({clientX:face.ps[0][0],clientY:face.ps[0][1],ctrlKey:false});if(target.color!==original)throw Error('drag paints');
 parts=all;if(JSON.stringify(parts.map(o=>o.f))!==source)throw Error('click changed source');$('clickPaint').checked=false;load(SAMPLE);
}`,c);
console.log('PASS Carvestone fixture corrections, click painting/selection/undo, protected surfaces, drag safety and source preservation');
vm.runInContext(`{
 load(SAMPLE);const all=parts,target=parts.find(o=>paintable(o));parts=[target];reset();$('profile').value='viewer';$('profile').onchange();$('clickPaint').checked=true;$('dye').value='2';draw();preparePickFaces();const face=faces[faces.length-1],x=face.ps.reduce((s,p)=>s+p[0],0)/face.ps.length,y=face.ps.reduce((s,p)=>s+p[1],0)/face.ps.length;drag={move:0};c.onpointerup({clientX:x,clientY:y,ctrlKey:false});if(target.previewDyeId!=='2'||target.color!==PALETTE['2'][1])throw Error('Free View click-to-dye');parts=all;$('clickPaint').checked=false;load(SAMPLE);
}`,c);
console.log('PASS Free View click-to-dye without the future Dye profile');
vm.runInContext(`{
 load(SAMPLE);const o=parts.find(p=>paintable(p)),source=JSON.stringify(parts.map(p=>p.f)),original=o.color;
 o.f={...o.f,bJianZhuColorChanged:'False',JianZhuColorTypeID:'-1'};o.original=o.color=baseColor(o);const clean=o.color;
 for(const id of Object.keys(PALETTE)){$('dye').value=id;applyPreviewPaint([o]);if(o.previewDyeId!==id||o.color!==PALETTE[id][1])throw Error('dye ID/color');const count=history.length;applyPreviewPaint([o]);if(history.length!==count)throw Error('duplicate dye undo');}
 const previous=o.previewDyeId,color=o.color,count=history.length;$('dye').value='#123456';applyPreviewPaint([o]);if(o.color!==color||history.length!==count)throw Error('arbitrary RGB accepted');
 $('restore').onclick();if(o.previewDyeId!==null||o.color!==clean)throw Error('dye reset');$('undo').onclick();if(o.previewDyeId!==previous||o.color!==color)throw Error('reset undo dye ID');
 $('showPaint').checked=false;if(savedPaintVisibleColor(o)!==color)throw Error('pending dye hidden');
 load(SAMPLE);const unchanged=JSON.stringify(parts.map(p=>p.f)),target=parts.find(p=>paintable(p));$('dye').value='5';applyPreviewPaint([target]);$('undo').onclick();if(target.previewDyeId!==null||JSON.stringify(parts.map(p=>p.f))!==unchanged)throw Error('dye source preservation');
}`,c);
assert(!fs.readFileSync(require('path').join(__dirname,'viewer.html'),'utf8').includes('type="color"'));
console.log('PASS palette-only dye IDs, invalid color rejection, undo/reset metadata, visibility and source preservation');
vm.runInContext(`{
 const roofs=Object.entries(lookup).filter(([bp,v])=>v.shape==='roof');
 if(roofs.length!==7)throw Error('roof tier coverage');
 for(const [bp] of roofs){const o={...parts[0],bp,group:'Roof',name:'Ignored name'},before=JSON.stringify([o.f,o.p,o.r,o.s]),raw=mesh(o),out=calibratedMesh(o);
 if(geometryBP(bp)!=='BP_JianZhu_WuDing_4_1')throw Error('roof canonical mapping');
 for(let f=0;f<raw.length;f++)for(let i=0;i<raw[f].length;i++){const a=raw[f][i],b=out[f][i];if(a[0]!==b[0]||a[1]!==b[1]||Math.abs(b[2]-a[2]-3)>1e-9)throw Error('full roof lift '+bp);}
 if(before!==JSON.stringify([o.f,o.p,o.r,o.s]))throw Error('roof source mutated');
 }
}`,c);
console.log('PASS standard roof 3m lift across all seven tiers, unchanged XY and source transforms');
vm.runInContext(`{
 $('profile').value='viewer';$('profile').onchange();const base=parts[0];if(groups.includes('Furnishing')||enabled.has('Unknown/Unmapped (Experimental)'))throw Error('category cleanup');
 for(const [bp,kind] of Object.entries(OBJECT_ICONS)){
  const o={...base,bp,id:'test',p:[0,0,0],name:kind,f:{...base.f},render:null};o.group=category(o);o.color=baseColor(o);o.polys=calibratedMesh(o).map(f=>f.map(v=>transform(v,o)));compileRender(o);parts=[o];reset();
  if(paintable(o))throw Error('icon dyeable');const expected=bp===ARENA?'Arena':bp===PARROT?'Parrot racks':bp===WINDMILL?'Ropeways / Power Mine':'Special objects';if(o.group!==expected)throw Error('icon layer');
  draw();let h=spriteHits.find(h=>h.o===o);if(!h)throw Error('icon missing');drag={move:0};c.onpointerup({clientX:h.x,clientY:h.y,ctrlKey:false});if(!selected.has(o.id))throw Error('icon selection');
  $('parrotRange').checked=true;draw();if(faces.some(f=>f.o===o)||spriteHits.length!==1)throw Error('range hit geometry');
  if(bp===ARENA&&objectRangeSpec(o)!==null)throw Error('arena range retained');
  if(bp===PARROT){for(const n of [10,20,50]){$('parrotRadius').value=String(n);const r=objectRangeSpec(o);if(r.radius!==n||r.sides!==48||r.height!==4.5||r.color!=='#ffffff')throw Error('parrot range');}$('parrotRange').checked=false;if(objectRangeSpec(o)!==null)throw Error('parrot range off');}
  enabled.delete(expected);draw();if(spriteHits.length)throw Error('hidden icon hit');enabled.add(expected);selected.clear();
 }
 $('parrotRange').checked=false;load(SAMPLE);
}`,c);
console.log('PASS object icons, categories, picking, dye exclusions, parrot radius options and arena range removal');
vm.runInContext(`{
 load(FLOAT2_SAMPLE);const source=JSON.stringify(parts.map(o=>o.f)),mapped=parts.filter(o=>FARM_OBJECTS[o.bp]);
 if(mapped.length!==20||Object.keys(FARM_OBJECTS).length!==24)throw Error('farm coverage');
 for(const o of mapped){if(paintable(o)||o.group!==FARM_OBJECTS[o.bp].group)throw Error('farm category');draw();const hit=spriteHits.find(s=>s.o===o);if(!hit)throw Error('farm icon');}
 for(const [bp,entry] of Object.entries(FARM_OBJECTS)){
  const o={...mapped[0],bp,group:entry.group},spec=FARM_RANGES[entry.icon];
  if(!spec)continue;
  $('coverage_'+entry.icon).checked=false;if(objectRangeSpec(o)!==null)throw Error('range off');
  $('coverage_'+entry.icon).checked=true;
  for(const radius of spec.choices||[spec.fixed]){
   if(spec.choices)$('radius_'+entry.icon).value=String(radius);const r=objectRangeSpec(o);
   if(r.radius!==radius||r.bottom!==(spec.symmetric?-radius:0)||r.height!==(spec.symmetric?radius:4.5)||r.color!==spec.color||r.sides!==48)throw Error('farm range bounds '+bp);
  }
  $('coverage_'+entry.icon).checked=false;
 }
 for(const group of ['Animal Husbandry','Agricultural Production','Temperature Control','Faith Worship']){enabled.delete(group);draw();if(spriteHits.some(s=>s.o.group===group))throw Error('farm layer hiding');enabled.add(group);}
 for(const o of mapped){const all=parts;parts=[o];reset();draw();const hit=spriteHits[0];drag={move:0};c.onpointerup({clientX:hit.x,clientY:hit.y,ctrlKey:false});if(!selected.has(o.id))throw Error('farm picking');selected.clear();parts=all;}
 if(JSON.stringify(parts.map(o=>o.f))!==source)throw Error('farm source mutation');load(SAMPLE);
}`,c);
console.log('PASS 20 fixture objects, 24 BP mappings, all range choices and vertical extents, layers/picking/source preservation');
c.overlook=fs.readFileSync(require('path').join(__dirname,'Default-Overlook.ini'),'utf8');
vm.runInContext(`load(overlook);$('radius').value='50';const overlookCoverage=window.soulEditAnalyzeBonfireCoverage();if(overlookCoverage.applicable<5000)throw Error('Overlook applicable count');if(overlookCoverage.covered+overlookCoverage.missed.length!==overlookCoverage.applicable)throw Error('Overlook coverage accounting');globalThis.overlookSummary=overlookCoverage;`,c);
console.log(`PASS Overlook default preview and coverage audit: ${c.overlookSummary.covered}/${c.overlookSummary.applicable} covered, ${c.overlookSummary.excluded} excluded`);
