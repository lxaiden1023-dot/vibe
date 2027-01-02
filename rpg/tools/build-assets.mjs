// Packs the CC0 KayKit models the game uses into assets.js.
// and the CC0 Quaternius people and weapons.
// Usage: node build-assets.mjs <folder with the four KayKit repos> <out file> <quaternius-showcase/public/glb>
import {NodeIO,Document} from '@gltf-transform/core';
import {ALL_EXTENSIONS} from '@gltf-transform/extensions';
import {prune,quantize,resample,dedup,weld} from '@gltf-transform/functions';
import sharp from 'sharp';
import fs from 'fs';import path from 'path';
const [,,SRC,OUT,QSRC]=process.argv;
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS);
const files={};(function walk(d){for(const e of fs.readdirSync(d,{withFileTypes:true})){if(e.name==='.git')continue;const p=path.join(d,e.name);if(e.isDirectory())walk(p);else if(/\.(glb|gltf)$/.test(e.name)){const r=p.includes('halloween')?'h:':p.includes('dungeon')?'d:':'c:';files[r+e.name.replace(/(\.gltf)?\.(glb|gltf)$/,'')]??=p}}})(SRC);
const b64=a=>Buffer.from(a.buffer,a.byteOffset,a.byteLength).toString('base64');
const out={chars:{},props:{},tex:{}};
async function tex(name,t){if(out.tex[name])return;const b=await sharp(Buffer.from(t.getImage())).resize(512,512,{kernel:'nearest'}).png({compressionLevel:9,palette:true,quality:100}).toBuffer();out.tex[name]='data:image/png;base64,'+b.toString('base64')}

const CH={
 Skeleton_Minion:0,Skeleton_Warrior:0,Skeleton_Rogue:0,Skeleton_Mage:0};
for(const [n,keep] of Object.entries(CH)){
  const d=await io.read(files['c:'+n]),r=d.getRoot();
  await tex(n.startsWith('Skel')?'skeleton':n,r.listTextures()[0]);
  r.listAnimations().forEach(a=>{a.listChannels().forEach(c=>c.dispose());a.listSamplers().forEach(s=>s.dispose());a.dispose()});r.listTextures().forEach(t=>t.dispose());
  if(keep)for(const nd of r.listNodes())if(nd.getMesh()&&!nd.getSkin()&&!keep.includes(nd.getName()))nd.dispose();
  for(const nd of r.listNodes())if(/IK|control-/.test(nd.getName())&&!r.listSkins().some(s=>s.listJoints().includes(nd)))nd.dispose();
  await d.transform(dedup(),prune({keepLeaves:true,keepAttributes:true}),quantize({pattern:/^(NORMAL|TEXCOORD|WEIGHTS|JOINTS)(_\d+)?$/,quantizeNormal:8,quantizeTexcoord:12}));
  out.chars[n]=b64(await io.writeBinary(d));
}
{ const AN='1H_Melee_Attack_Chop 1H_Melee_Attack_Slice_Diagonal 1H_Melee_Attack_Slice_Horizontal 1H_Melee_Attack_Stab 1H_Melee_Attack_Jump_Chop 2H_Melee_Attack_Chop 2H_Melee_Attack_Slice 2H_Melee_Attack_Spin 2H_Melee_Attack_Spinning 2H_Melee_Idle 1H_Ranged_Shoot 2H_Ranged_Shoot Cheer Death_A Death_C_Skeletons Dodge_Forward Hit_A Idle Idle_Combat Interact Running_A Running_B Running_C Walking_A Walking_D_Skeletons Skeletons_Awaken_Floor Spawn_Ground_Skeletons Spellcast_Long Spellcast_Raise Spellcast_Shoot Spellcast_Summon Taunt Taunt_Longer Use_Item Sit_Floor_Idle Unarmed_Idle'.split(' ');
  const d=await io.read(files['c:Skeleton_Warrior']),r=d.getRoot();
  for(const a of r.listAnimations()){const k=AN.includes(a.getName());for(const c of a.listChannels()){const t=c.getTargetNode(),p=c.getTargetPath();if(!k||!t||/IK|control-/.test(t.getName())||p==='scale'||(p==='translation'&&!/hips|root|Rig/.test(t.getName()))){const s=c.getSampler();c.dispose();s?.dispose()}}if(!k)a.dispose()}
  r.listNodes().forEach(n=>{if(n.getMesh())n.dispose()});r.listMeshes().forEach(m=>m.dispose());r.listSkins().forEach(s=>s.dispose());r.listMaterials().forEach(m=>m.dispose());r.listTextures().forEach(t=>t.dispose());
  await d.transform(resample({tolerance:2e-3}),dedup(),prune({keepLeaves:true}));
  for(const a of r.listAnimations())for(const s of a.listSamplers()){const o=s.getOutput();if(o.getType()==='VEC4'&&o.getComponentType()===5126){const f=o.getArray();o.setArray(Int16Array.from(f,v=>Math.round(Math.max(-1,Math.min(1,v))*32767))).setNormalized(true)}}
  out.anims=b64(await io.writeBinary(d)); }
// Quaternius: colours live in materials; normals are rebuilt (smoothed) by the game
out.q={};
const QP={King:['modular_men/King',/./],Adventurer:['modular_men/Adventurer',/Head/],Punk:['modular_men/Punk',/Body|Head/],Farmer:['modular_men/Farmer',/./],Medieval:['modular_women/Medieval',/./],Witch:['modular_women/Witch',/./],
 Sword:['medieval_weapons_pack/Sword',/./],SwordBig:['medieval_weapons_pack/Sword_Big',/./],Shield:['medieval_weapons_pack/Shield_Heater',/./],Axe:['medieval_weapons_pack/Axe_Double',/./]};
for(const [n,[f,re]] of Object.entries(QP)){const d=await io.read(path.join(QSRC,f+'.glb')),r=d.getRoot();
  r.listAnimations().forEach(a=>a.dispose());for(const nd of r.listNodes())if(nd.getMesh()&&!re.test(nd.getName()))nd.setMesh(null);
  for(const m of r.listMeshes())for(const p of m.listPrimitives())for(const k of p.listSemantics())if(!/POSITION|JOINTS_0|WEIGHTS_0/.test(k))p.setAttribute(k,null);
  await d.transform(prune({keepLeaves:true}),weld(),quantize({pattern:/^(WEIGHTS|JOINTS)(_\d+)?$/}),dedup({propertyTypes:['Accessor']}),prune({keepLeaves:true}));out.q[n]=b64(await io.writeBinary(d))}
const PR=`c:Skeleton_Blade c:Skeleton_Axe c:Skeleton_Staff c:Skeleton_Crossbow c:Skeleton_Shield_Large_A c:Skeleton_Shield_Small_A c:Skeleton_Arrow
h:arch h:arch_gate h:bench h:bone_A h:bone_B h:coffin h:crypt h:fence h:fence_broken h:fence_pillar h:grave_A h:grave_A_destroyed h:grave_B h:gravemarker_A h:gravemarker_B h:gravestone h:lantern_standing h:path_A h:path_B h:path_C h:path_D h:pillar h:post_lantern h:post_skull h:pumpkin_orange h:pumpkin_orange_jackolantern h:pumpkin_orange_small h:ribcage h:shrine_candles h:skull h:skull_candle h:tree_dead_large h:tree_dead_medium h:tree_dead_small h:tree_pine_orange_large h:tree_pine_orange_medium h:tree_pine_orange_small h:tree_pine_yellow_large h:tree_pine_yellow_medium
d:banner_patternA_red d:banner_shield_red d:banner_triple_red d:banner_patternA_blue d:banner_shield_blue d:barrel_large d:barrel_small_stack d:barrier d:bed_floor d:box_large d:box_stacked d:chest_gold d:coin_stack_large d:column d:crates_stacked d:floor_tile_large d:floor_tile_large_rocks d:floor_tile_small_broken_A d:floor_wood_large d:keg d:pillar d:pillar_decorated d:rubble_half d:rubble_large d:shelf_small_candles d:stairs_wide d:stool d:sword_shield d:table_long_decorated_A d:table_medium_tablecloth_decorated_B d:torch_lit d:torch_mounted d:trunk_medium_A d:wall d:wall_arched d:wall_broken d:wall_corner d:wall_cracked d:wall_doorway_scaffold d:wall_endcap d:wall_half d:wall_pillar d:wall_window_open d:wall_archedwindow_open`.split(/\s+/);
for(const k of PR){ if(!files[k]){console.log('missing',k);continue}
  const d=await io.read(files[k]),r=d.getRoot(),P=[],N=[],U=[],I=[];
  const ts=r.listTextures();if(ts.length!==1)console.log('tex count',k,ts.length);
  const atlas=k[0]==='c'?'skeleton':k[0]==='h'?'hallow':'dungeon';await tex(atlas,ts[0]);
  const parts=[];
  for(const nd of r.listNodes()){const m=nd.getMesh();if(!m)continue;const w=nd.getWorldMatrix();
    for(const p of m.listPrimitives()){const base=P.length/3,i0=I.length,ps=p.getAttribute('POSITION'),nm=p.getAttribute('NORMAL'),uv=p.getAttribute('TEXCOORD_0'),ix=p.getIndices();
      for(let i=0;i<ps.getCount();i++){const a=ps.getElement(i,[]),b=nm.getElement(i,[]);
        P.push(w[0]*a[0]+w[4]*a[1]+w[8]*a[2]+w[12],w[1]*a[0]+w[5]*a[1]+w[9]*a[2]+w[13],w[2]*a[0]+w[6]*a[1]+w[10]*a[2]+w[14]);
        const q=[w[0]*b[0]+w[4]*b[1]+w[8]*b[2],w[1]*b[0]+w[5]*b[1]+w[9]*b[2],w[2]*b[0]+w[6]*b[1]+w[10]*b[2]],l=Math.hypot(...q)||1;N.push(...q.map(v=>Math.round(v/l*127)));
        U.push(...uv.getElement(i,[]))}
      for(let i=0;i<(ix?ix.getCount():ps.getCount());i++)I.push(base+(ix?ix.getScalar(i):i));
      parts.push([nd.getName(),i0,I.length-i0])}}
  const mn=[1e9,1e9,1e9],mx=[-1e9,-1e9,-1e9];P.forEach((v,i)=>{mn[i%3]=Math.min(mn[i%3],v);mx[i%3]=Math.max(mx[i%3],v)});
  const q=Uint16Array.from(P,(v,i)=>Math.round((v-mn[i%3])/((mx[i%3]-mn[i%3])||1)*65535));
  out.props[k.slice(2)]={a:atlas,mn,mx,p:b64(q),n:b64(Int8Array.from(N)),u:b64(Uint16Array.from(U,v=>Math.round(Math.min(1,Math.max(0,v))*65535))),i:b64(Uint16Array.from(I)),...(k==='d:chest_gold'&&{lid:parts.find(p=>/lid/.test(p[0]))[2],lidAt:parts.find(p=>/lid/.test(p[0]))[1]})};
  console.log(k,'v',P.length/3,mn.map(v=>v.toFixed(1)).join(),'→',mx.map(v=>v.toFixed(1)).join(),parts.length>1?parts.map(p=>p[0]).join():'');
}
fs.writeFileSync(OUT,'// KayKit models by Kay Lousberg (www.kaylousberg.com) and people and weapons by Quaternius (quaternius.com), all CC0. Built by tools/build-assets.mjs\nwindow.ASSETS='+JSON.stringify(out)+';\n');
console.log(Object.fromEntries(Object.entries(out.chars).map(([k,v])=>[k,v.length])),'anims',out.anims.length,'props',JSON.stringify(out.props).length,'tex',JSON.stringify(out.tex).length);
