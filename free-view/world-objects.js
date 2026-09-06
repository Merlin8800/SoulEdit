'use strict';
const WORLD_CATEGORY='World Spawned NPC Owned',AGRICULTURAL_GROWTH='Agricultural Growth';
const WORLD_EXACT={
 BP_DiuQiBaoGuo:{label:'Lost Items',icon:'deathItems',color:true},
 BP_DiuQiBaoGuo_Festival_1:{label:'Festival Gift Box 1',icon:'gift'},BP_DiuQiBaoGuo_Festival_2:{label:'Festival Gift Box 2',icon:'gift'},
 BP_DiuQiBaoGuo_Festival_Spring_1:{label:'Spring Festival Gift Box 1',icon:'gift'},BP_DiuQiBaoGuo_Festival_Spring_2:{label:'Spring Festival Gift Box 2',icon:'gift'},
 BP_GongZuoTai_GouHuo_YeWai:{label:'Campfire (Wild)',icon:'campfire'},
 BP_JianZhu_Summon_JianChiHu:{label:'Saber-toothed Predator Altar',icon:'saber'},BP_JianZhu_Summon_MoGuiWa:{label:'Fogfrog Altar',icon:'frog'},
 BP_JianZhu_Summon_JinGangYuan:{label:'Vajra Ape Altar',icon:'ape'},BP_JianZhu_Summon_JuFengJiu:{label:'Tempest Griffin Altar',icon:'griffin'},
 BP_JianZhu_Summon_MengMaXiang:{label:'Mammoth Altar',icon:'mammoth'},
 BP_BuLuo_JiTan_Base:{label:'Tribal Sacrifice Altar',icon:'altarBase'},BP_BuLuo_JiTan_DLC:{label:'Shifting Sands Tribal Sacrifice Altar',icon:'altarDlc'},
 BP_JianZhu_KuaFu:{label:'Temple Top Portal',icon:'temple',color:true},BP_JianZhu_KuaDiTu:{label:'Giant Cross-World Map Portal',icon:'crossworld',color:true}
};
const WORLD_RULES=[
 [/^BP_SiWangBaoGuo(?:_.+)?$/,{label:'Death Package',icon:'deathItems',color:true}],
 [/^BP_BaoXiang_.+$/,{label:'World NPC Storage',icon:'worldChest',color:true,useDisplay:true}],
 [/^BP_RuinsBox_.+$/,{label:'World NPC Storage',icon:'worldChest',color:true,useDisplay:true}],
 [/^BP_TribeBox_.+$/,{label:'World NPC Storage',icon:'worldChest',color:true,useDisplay:true}],
 [/^BP_Treasure_.+$/,{label:'World NPC Storage',icon:'worldChest',color:true,useDisplay:true}],
 [/^BP_ShuJuKu_.+$/,{label:'Ancient Casket',icon:'ancientCasket',color:true,useDisplay:true}],
 [/^BP_NoteBox_.+$/,{label:'Ancient Note Box',icon:'ancientCasket',color:true,useDisplay:true}],
 [/^BP_JianZhu_YiJiMianJuXiuFu_[0-9]+$/,{label:'Mysterious Table (Wild)',icon:'mysterious',nativeAsset:'Mysterious Stone Table'}],
 [/^BP_JianZhu_DiXiaCheng_[0-9]+$/,{label:'Dungeon',icon:'portal',nativeAsset:'Basic Portal'}],
 [/^BP_Portal_DungeonEgypt_.+$/,{label:'Dungeon',icon:'portal',nativeAsset:'Basic Portal'}],
 [/^BP_JianZhuJingJiChang_.+$/,{label:'Arena (World)',icon:'arena',nativeAsset:'Arena'}],
 [/^BP_Building_Tablet_[0-9]+$/,{label:'Ancient Tablet',icon:'ancientTablet'}],
 [/^BP_Building_HolyTablet_[0-9]+$/,{label:'Ancient Tablet',icon:'ancientTablet'}],
 [/^BP_JianZhu_ShiBei[0-9]+$/,{label:'Ancient Tablet',icon:'ancientTablet'}],
 [/^BP_AreaChuanSongMen_.+$/,{label:'Map Regional Portal',icon:'regional',color:true}],
 [/^BP_RegionalPortal_.+$/,{label:'Map Regional Portal',icon:'regional',color:true}],
 [/^BP_JianZhu_KuangMai_Copper[0-9]*$/,{label:'Copper Vein',icon:'oreCopper',color:true,nativeAsset:'Copper Ore'}],
 [/^BP_JianZhu_KuangMai_Tin[0-9]*$/,{label:'Tin Vein',icon:'oreTin',color:true,nativeAsset:'Tin Ore'}],
 [/^BP_JianZhu_KuangMai_Coal[0-9]*$/,{label:'Coal Vein',icon:'oreCoal',color:true,nativeAsset:'Coal Ore'}],
 [/^BP_JianZhu_KuangMai_Iron[0-9]*$/,{label:'Iron Vein',icon:'oreIron',color:true,nativeAsset:'Iron Ore'}],
 [/^BP_ZhongZhi_ZuoWu_.+$/,{label:'Agricultural Growth',icon:'plantGrowth',color:true,category:AGRICULTURAL_GROWTH}],
 [/^BP_Plant_Crop_.+$/,{label:'Agricultural Growth',icon:'plantGrowth',color:true,category:AGRICULTURAL_GROWTH}]
];
function worldObjectSpec(bp){if(WORLD_EXACT[bp])return {...WORLD_EXACT[bp],category:WORLD_EXACT[bp].category||WORLD_CATEGORY,exact:true};for(const entry of WORLD_RULES)if(entry[0].test(bp))return {...entry[1],category:entry[1].category||WORLD_CATEGORY,exact:false};return null}
const EXTRA_OBJECTS={
 BP_JianZhu_JianTa_Stone:{label:'Stone Arrow Tower',category:'Special objects',icon:'tower'},BP_Fireworks_1_V:{label:'Festival Fireworks_V',category:'Mapped Furnishings',icon:'fireworks'},
 BP_SiYangJuan_Ma:{label:'Stable',category:'Animal Husbandry',icon:'stable'},BP_GongZuoTai_NuJi:{label:'Guard Post',category:'Special objects',icon:'guard'},
 BP_GongFang_FaMuChang:{label:'Logging Yard',category:'Agricultural Production',icon:'logging'}
};
if(typeof MASTER_FURNISHINGS!=='undefined')for(const [bp,name] of [['BP_JianZhu_ZhuangShi_Flowers_1','Decorative Greenery - Flowers 1'],['BP_JianZhu_ZhuangShi_Flowers_2','Decorative Greenery - Flowers 2']])MASTER_FURNISHINGS[bp]={name,group:'Decorative Greenery - Flowers',value:50,stack:4,icon:'Decorative Greenery - Flowers'};
const ICON_SOURCES={regional:'map-regional-portal.png',plantGrowth:'PlantGrowth_250.png',worldChest:'WorldNPCChest_250.png',ancientCasket:'AncientCasket_250.png',ancientTablet:'AncientTablet_250.png',altarBase:'BP_BuLuo_JiTan_Base_250.png',altarDlc:'BP_BuLuo_JiTan_DLC_250.png',crossworld:'BP_JianZhu_KuaDiTu_250.png',temple:'BP_JianZhu_KuaFu_250.png',deathItems:'DeathPackageLostItems_250.png'};
const CATALOG_IMAGES={};if(typeof Image!=='undefined')for(const [key,file] of Object.entries(ICON_SOURCES)){const img=CATALOG_IMAGES[key]=new Image();img.onload=()=>typeof requestDraw==='function'&&requestDraw();img.src='assets/'+file}
function drawCatalogIcon(kind,fullColor=false){
 ctx.save();const img=CATALOG_IMAGES[kind];if(img?.complete){if(!fullColor)ctx.filter='grayscale(1)';ctx.drawImage(img,-16,-16,32,32);ctx.restore();return}
 ctx.lineWidth=2;ctx.lineJoin='round';ctx.strokeStyle=fullColor?'#8deaff':'#d6dde2';ctx.fillStyle=fullColor?'#247aa8':'#68737b';
 if(kind.startsWith('ore')){const colors={oreCopper:'#b86e43',oreTin:'#b7c4cb',oreCoal:'#30363b',oreIron:'#8d5144'};ctx.fillStyle=colors[kind];ctx.beginPath();ctx.moveTo(-13,7);ctx.lineTo(-9,-8);ctx.lineTo(1,-13);ctx.lineTo(13,-5);ctx.lineTo(10,10);ctx.closePath();ctx.fill();ctx.stroke()}
 else if(kind==='gift'){ctx.fillStyle='#777';ctx.fillRect(-11,-8,22,17);ctx.strokeRect(-11,-8,22,17);ctx.fillStyle='#ddd';ctx.fillRect(-2,-8,4,17);ctx.fillRect(-11,-2,22,4)}
 else if(kind==='campfire'){ctx.beginPath();ctx.moveTo(0,-13);ctx.quadraticCurveTo(12,2,0,11);ctx.quadraticCurveTo(-11,2,0,-13);ctx.fill();ctx.stroke()}
 else if(['saber','frog','ape','griffin','mammoth'].includes(kind)){ctx.beginPath();ctx.arc(0,0,10,0,Math.PI*2);ctx.fill();ctx.stroke()}
 else if(kind==='portal'){ctx.lineWidth=4;ctx.beginPath();ctx.arc(0,0,11,0,Math.PI*1.75);ctx.stroke()}
 else if(kind==='arena'){ctx.lineWidth=3;ctx.beginPath();ctx.ellipse(0,2,13,8,0,0,Math.PI*2);ctx.stroke();ctx.beginPath();ctx.ellipse(0,-4,10,6,0,Math.PI,Math.PI*2);ctx.stroke()}
 else if(kind==='mysterious'||kind==='guard'||kind==='logging'||kind==='stable'||kind==='tower'||kind==='fireworks'){ctx.font='bold 22px system-ui';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillStyle=fullColor?'#8deaff':'#d7dde1';ctx.fillText(({mysterious:'M',guard:'G',logging:'L',stable:'♞',tower:'▲',fireworks:'✦'})[kind],0,0)}
 ctx.restore();
}
if(typeof module!=='undefined')module.exports={WORLD_CATEGORY,AGRICULTURAL_GROWTH,WORLD_EXACT,WORLD_RULES,EXTRA_OBJECTS,ICON_SOURCES,worldObjectSpec};
