// Three.js r160, vendorizado: la experiencia no depende de un CDN.
const THREE = await import('__THREE_URL__').catch(error => {
  document.getElementById('loading').innerHTML = '<div class="error">No se pudo cargar la vista 3D. Podés seguir eligiendo tus componentes o cambiar al modo experto.</div>';
  throw error;
});
const $ = id => document.getElementById(id);
const host = $('studio');
let sceneDirty=true;
host.addEventListener('click',()=>sceneDirty=true);
let renderer;
try {
  renderer = new THREE.WebGLRenderer({antialias:true, alpha:true, powerPreference:'low-power'});
} catch(error) {
  $('loading').innerHTML = '<div class="error">Tu navegador no tiene WebGL disponible. El configurador sigue funcionando. Probá activar la aceleración gráfica o usá el modo experto.</div>';
  throw error;
}
renderer.setPixelRatio(Math.min(devicePixelRatio, 1.75));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.45;
host.prepend(renderer.domElement);
renderer.domElement.setAttribute('aria-label', 'PC tridimensional. Arrastrá para girar y usá los botones para acercar o alejar.');
const scene = new THREE.Scene();
scene.fog = new THREE.FogExp2(0x0b1017, .035);
const camera = new THREE.PerspectiveCamera(34, 1, .1, 80);
const look = new THREE.Vector3(0, .15, 0), lookTarget = look.clone();
scene.add(new THREE.HemisphereLight(0xc9ddff, 0x303248, 2.6));
function light(color, power, x,y,z) {const l = new THREE.DirectionalLight(color,power);l.position.set(x,y,z);scene.add(l);return l;}
const key=light(0xe4efff,4,4,7,5);key.castShadow=true;key.shadow.mapSize.set(1024,1024);key.shadow.camera.left=-5;key.shadow.camera.right=5;key.shadow.camera.top=6;key.shadow.camera.bottom=-5;
light(0x89a8ff,3,-4,3,-3);light(0xd1ff73,1.8,3,1,-4);
const assembly=new THREE.Group();scene.add(assembly);
const parts={}, fans=[];
const materials={};
function mat(color,metalness=.45,roughness=.45){const k=`${color}/${metalness}/${roughness}`;return materials[k]??=new THREE.MeshStandardMaterial({color,metalness,roughness});}
function mesh(geo, material, parent,x=0,y=0,z=0){const m=new THREE.Mesh(geo,material);m.position.set(x,y,z);m.castShadow=true;m.receiveShadow=true;parent.add(m);return m;}
function box(p,w,h,d,c,x=0,y=0,z=0){return mesh(new THREE.BoxGeometry(w,h,d),typeof c==='number'?mat(c):c,p,x,y,z);}
function ring(p,r,t,c,x,y,z){return mesh(new THREE.TorusGeometry(r,t,10,48),c,p,x,y,z);}
// Una abertura real, con espesor y paredes interiores; no un disco negro sobre
// un panel cerrado. Se puede mirar a través desde ambos lados del gabinete.
function ventedPanel(parent,width,height,depth,holes,color,x=0,y=0,z=0){
  const outline=new THREE.Shape();
  outline.moveTo(-width/2,-height/2);outline.lineTo(width/2,-height/2);
  outline.lineTo(width/2,height/2);outline.lineTo(-width/2,height/2);outline.closePath();
  for(const [cx,cy,r] of holes){const hole=new THREE.Path();hole.absarc(cx,cy,r,0,Math.PI*2,true);outline.holes.push(hole);}
  const geo=new THREE.ExtrudeGeometry(outline,{depth,bevelEnabled:false,curveSegments:32,steps:1});geo.translate(0,0,-depth/2);
  return mesh(geo,typeof color==='number'?mat(color):color,parent,x,y,z);
}
function screw(parent,x,y,z,size=.023){
  const bolt=new THREE.Group();bolt.position.set(x,y,z);parent.add(bolt);
  mesh(new THREE.CylinderGeometry(size,size,.018,10).rotateX(Math.PI/2),mat(0x9ca8b5,.8,.35),bolt);
  mesh(new THREE.CylinderGeometry(size*.45,size*.45,.14,8).rotateX(Math.PI/2),mat(0x647284),bolt,0,0,-.075);
  box(bolt,size*1.05,.005,.003,0x28313d,0,0,.01);return bolt;
}
const ledOff=new THREE.Color(0x333e4c),ledOn=new THREE.Color(0xc6ff73);
const glow=new THREE.MeshStandardMaterial({color:ledOff,emissive:0x98fa38,emissiveIntensity:0,metalness:.3,roughness:.35});
const haloCanvas=document.createElement('canvas');haloCanvas.width=haloCanvas.height=64;
const haloContext=haloCanvas.getContext('2d'),haloGradient=haloContext.createRadialGradient(32,32,2,32,32,32);
haloGradient.addColorStop(0,'rgba(198,255,115,.38)');haloGradient.addColorStop(.5,'rgba(198,255,115,.18)');haloGradient.addColorStop(1,'rgba(198,255,115,0)');
haloContext.fillStyle=haloGradient;haloContext.fillRect(0,0,64,64);
const haloTexture=new THREE.CanvasTexture(haloCanvas);haloTexture.colorSpace=THREE.SRGBColorSpace;
const haloMaterial=new THREE.MeshBasicMaterial({map:haloTexture,transparent:true,opacity:0,depthWrite:false,blending:THREE.AdditiveBlending});
function fan(parent,x,y,z,r=.4){
  const g=new THREE.Group();g.position.set(x,y,z);parent.add(g);
  ventedPanel(g,r*2.4,r*2.4,.12,[[0,0,r*.91]],0x26313f);
  ring(g,r,.026,glow,0,0,.068);ring(g,r*.86,.012,mat(0x414b61),0,0,.045);
  const halo=new THREE.Mesh(new THREE.PlaneGeometry(r*3.1,r*3.1),haloMaterial);halo.position.z=.07;halo.raycast=()=>{};g.add(halo);
  for(const angle of [Math.PI/4,-Math.PI/4]){const brace=box(g,.022,r*1.88,.025,0x414d5c,0,0,-.065);brace.rotation.z=angle;}
  for(const sx of [-1,1])for(const sy of [-1,1])screw(g,sx*r*.98,sy*r*.98,.071,Math.max(.015,r*.055));
  mesh(new THREE.CylinderGeometry(r*.23,r*.23,.09,20).rotateX(Math.PI/2),mat(0x69758e),g,0,0,.025);
  const rotor=new THREE.Group();g.add(rotor);
  for(let i=0;i<7;i++){const b=box(rotor,r*.27,r*.65,.025,0x323d50);b.position.set(Math.sin(i*Math.PI*2/7)*r*.45,Math.cos(i*Math.PI*2/7)*r*.45,.018);b.rotation.z=-i*Math.PI*2/7+.4;}
  fans.push(rotor);return g;
}
function part(category,position,explode){const g=new THREE.Group();assembly.add(g);g.position.fromArray(position);g.userData={category,base:new THREE.Vector3(...position),out:new THREE.Vector3(...explode),amount:0,target:0,selected:false,id:null};parts[category]=g;return g;}
// Gabinete abierto: el costado visible queda libre para inspeccionar el armado.
const chassis=part('case',[0,0,0],[0,0,0]);
const powerGreen=new THREE.PointLight(0xb2ff7b,0,5,2),powerBlue=new THREE.PointLight(0x78aaff,0,5,2);
// Mantener estas luces en la escena evita recompilar todos los materiales
// cuando se agrega o retira el gabinete; apagadas tienen intensidad cero.
powerGreen.position.set(.65,.9,.45);powerBlue.position.set(-.45,-.3,.55);scene.add(powerGreen,powerBlue);
box(chassis,.025,3.18,.025,glow,1.17,.05,.94);
box(chassis,2.3,.025,.025,glow,0,-1.02,.94);
const FRONT_FANS=[-.87,.15,1.17];
const RAD_MOUNT=new THREE.Vector3(.08,1.69,-.4);
const frontPanel=ventedPanel(chassis,2.1,3.7,.11,FRONT_FANS.map(y=>[0,y,.415]),0x20283a,-1.28,0,0);frontPanel.rotation.y=Math.PI/2;
const roofPanel=ventedPanel(chassis,2.65,2.1,.1,[[-.32,-.4,.305],[.48,-.4,.305]],0x30394b,0,1.85,0);roofPanel.rotation.x=Math.PI/2;
box(chassis,2.65,.13,2.1,0x252d3e,0,-1.85,0);
box(chassis,.12,3.7,.12,0x68748b,1.28,0,-.99);box(chassis,.12,3.7,.12,0x68748b,1.28,0,.99);
const backPanel=box(chassis,2.5,3.55,.06,new THREE.MeshStandardMaterial({color:0x1e2839,transparent:true,opacity:.3,metalness:.4,roughness:.5,depthWrite:false}),0,0,-1.02);backPanel.castShadow=false;
box(chassis,2.5,.7,1.95,0x222c3e,0,-1.43,0);
for(const x of [-.95,.95])for(const z of [-.7,.7])box(chassis,.32,.17,.4,0x131c2c,x,-2,z);
const front=new THREE.Group();front.position.set(-1.165,0,0);front.rotation.y=Math.PI/2;chassis.add(front);
for(const y of FRONT_FANS)fan(front,0,y,0,.4);
// Aros y protección exterior coinciden con las aberturas y las fijaciones.
const frontGuards=new THREE.Group();frontGuards.position.set(-1.35,0,0);frontGuards.rotation.y=Math.PI/2;chassis.add(frontGuards);
for(const y of FRONT_FANS){
  for(const radius of [.18,.29,.397])ring(frontGuards,radius,.008,mat(0x667586),0,y,0);
  for(const angle of [0,Math.PI/2]){const brace=box(frontGuards,.014,.82,.014,0x667586,0,y,0);brace.rotation.z=angle;}
  for(const sx of [-1,1])for(const sy of [-1,1])screw(frontGuards,sx*.392,y+sy*.392,-.001).rotation.y=Math.PI;
}
// Rejillas superiores y dos rieles: el radiador se atornilla al techo.
for(const x of [-.32,.48]){
  for(const radius of [.13,.22,.29])ring(chassis,radius,.007,mat(0x657286),x,1.909,-.4).rotation.x=Math.PI/2;
  for(const dx of [-.265,.265])for(const dz of [-.265,.265]){
    const head=screw(chassis,x+dx,1.916,-.4+dz);head.rotation.x=-Math.PI/2;
  }
}
for(const z of [-.73,-.07])box(chassis,1.72,.045,.045,0x687588,.08,1.78,z);
// Estructura tenue visible antes de elegir el gabinete.
const ghost=new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(2.65,3.7,2.1)),new THREE.LineBasicMaterial({color:0x647891,transparent:true,opacity:.2}));assembly.add(ghost);
const mb=part('motherboard',[.12,.36,-.84],[0,0,-1.1]);
const board=box(mb,2.02,2.6,.08,0x243e3a);
for(let i=0;i<18;i++){box(mb,.018,.15+(i%5)*.15,.015,0x627357,-.87+i*.1,-.6,.055);}
box(mb,.58,.58,.08,0x9ea8ad,-.25,.65,.08);box(mb,.43,.43,.08,0x333b46,-.25,.65,.15);
box(mb,.28,1.15,.2,0x4a5868,-.79,.68,.12);box(mb,.88,.2,.2,0x4a5868,-.25,1.15,.12);
for(let i=0;i<3;i++)box(mb,1.35,.055,.08,0x788580,-.08,-.4-i*.26,.09);
for(let i=0;i<6;i++)box(mb,.12,.1,.13,0xa1aeba,-.75+i*.23,-1.13,.1);
for(let y of [-1.1,1.1])for(let x of [-.85,.85])mesh(new THREE.CylinderGeometry(.035,.035,.035,12).rotateX(Math.PI/2),mat(0xb5b9b2),mb,x,y,.09);
const cpu=part('cpu',[-.13,1.01,-.59],[0,1.5,1.3]);box(cpu,.46,.46,.11,0xa4b4bb);box(cpu,.32,.32,.012,0xd4dde0,0,0,.065);box(cpu,.19,.04,.014,0x6d838b,0,0,.076);
const ram=part('ram',[.83,.82,-.6],[1.5,.6,.4]);
for(let x of [-.12,.12]){box(ram,.10,1.25,.23,0x182c28,x,0,0);box(ram,.12,1.15,.25,0x5e6c7f,x,0,.02);box(ram,.125,1.15,.035,glow,x,0,.16);for(let y=-.45;y<.5;y+=.2)box(ram,.13,.025,.06,0x222c3d,x,y,.20);}
const gpu=part('gpu',[.03,-.25,.12],[.2,.2,1.9]);
// Montaje vertical ilustrativo: ventiladores visibles desde el costado abierto.
let gpuRotors=[];
function roundedBox(parent,w,h,d,color,r=.06,x=0,y=0,z=0){
  const shape=new THREE.Shape();const l=-w/2,b=-h/2;
  shape.moveTo(l+r,b);shape.lineTo(l+w-r,b);shape.quadraticCurveTo(l+w,b,l+w,b+r);
  shape.lineTo(l+w,b+h-r);shape.quadraticCurveTo(l+w,b+h,l+w-r,b+h);
  shape.lineTo(l+r,b+h);shape.quadraticCurveTo(l,b+h,l,b+h-r);shape.lineTo(l,b+r);shape.quadraticCurveTo(l,b,l+r,b);
  const geo=new THREE.ExtrudeGeometry(shape,{depth:d-.04,bevelEnabled:true,bevelSize:.02,bevelThickness:.02,bevelSegments:2,steps:1});geo.translate(0,0,-d/2);
  return mesh(geo,typeof color==='number'?mat(color):color,parent,x,y,z);
}
function decal(parent,text,width,x,y,z,color='#c8d2de'){
  const canvas=document.createElement('canvas');canvas.width=512;canvas.height=64;const ctx=canvas.getContext('2d');
  ctx.fillStyle=color;ctx.font='600 27px sans-serif';ctx.textAlign='center';ctx.fillText(text.slice(0,35),256,43);
  const texture=new THREE.CanvasTexture(canvas);texture.colorSpace=THREE.SRGBColorSpace;
  const material=new THREE.MeshBasicMaterial({map:texture,transparent:true,depthWrite:false});
  const label=mesh(new THREE.PlaneGeometry(width,width/8),material,parent,x,y,z);label.userData.disposableMaterial=true;label.castShadow=false;
  return label;
}
function clearGeometry(group){
  group.traverse(o=>{o.geometry?.dispose();if(o.userData.disposableMaterial){o.material.map?.dispose();o.material.dispose();}});group.clear();
}
function gpuFan(parent,x,z,r){
  const f=new THREE.Group();f.position.set(x,0,z);parent.add(f);
  ring(f,r,.018,mat(0x5c6879),0,0,0);ring(f,r*.93,.009,mat(0x111820),0,0,.01);
  const rotor=new THREE.Group();f.add(rotor);
  const blade=new THREE.Shape();blade.moveTo(.035,.01);blade.quadraticCurveTo(r*.75,-r*.2,r*.86,r*.18);blade.quadraticCurveTo(r*.78,r*.55,r*.38,r*.5);blade.quadraticCurveTo(r*.15,r*.3,.035,.01);
  const geo=new THREE.ExtrudeGeometry(blade,{depth:.012,bevelEnabled:false});
  for(let i=0;i<9;i++){const b=mesh(geo,mat(0x252e3a,.35,.6),rotor);b.rotation.z=i*Math.PI*2/9;}
  mesh(new THREE.CylinderGeometry(r*.24,r*.24,.055,24).rotateX(Math.PI/2),mat(0x596676),f,0,0,.035);
  gpuRotors.push(rotor);fans.push(rotor);
}
function rebuildGPU(item){
  for(const rotor of gpuRotors){const i=fans.indexOf(rotor);if(i>=0)fans.splice(i,1);}gpuRotors=[];clearGeometry(gpu);
  const length=item?.length_mm||260;
  const count=length>=290?3:length>=200?2:1;
  const width=THREE.MathUtils.clamp(length/145,1.05,2.48),height=.72;
  const amd=item?.brand?.toUpperCase().includes('AMD');const trim=amd?0xbb5864:0x7b9c54;
  roundedBox(gpu,width,height,.36,0x171f2a);
  // Aletas del disipador visibles por arriba y en ambos extremos.
  for(let i=0;i<Math.floor(width/.065);i++)box(gpu,.018,.58,.3,0x697480,-width/2+.045+i*.065,0,-.02);
  roundedBox(gpu,width+.045,height+.05,.07,0x303b49,.055,0,0,.2);
  box(gpu,width,.035,.055,trim,0,height/2+.012,.19);
  box(gpu,width*.8,.012,.022,glow,0,height/2+.035,.225);
  const radius=Math.min(.28,(width-.15)/count*.43);
  for(let i=0;i<count;i++)gpuFan(gpu,(i-(count-1)/2)*(width/count),.25,radius);
  box(gpu,width,.035,.42,0x586575,0,-height/2-.035,0);
  box(gpu,.06,height+.14,.46,0x8d98a4,-width/2-.05,-.02,0);
  for(let i=0;i<3;i++)box(gpu,.067,.075,.11,0x151c25,-width/2-.05,-.18+i*.13,.17);
  for(let i=0;i<18;i++)box(gpu,.022,.075,.035,0xb29b56,-.32+i*.035,-height/2-.09,-.1);
  decal(gpu,item?.model||'GRAPHICS CARD',Math.min(width-.15,1.5),0,height/2+.06,.23,amd?'#eea4af':'#c0d796');
  host.dataset.gpuFans=String(count);host.dataset.gpuModel=item?.id||'';
}
rebuildGPU(null);
const storage=part('storage',[.32,-.52,-.64],[1.5,.25,1]);
const nvmeDrive=new THREE.Group(),sataDrive=new THREE.Group(),hardDrive=new THREE.Group();storage.add(nvmeDrive,sataDrive,hardDrive);
box(nvmeDrive,.85,.23,.04,0x1b3838);for(let x of [-.24,-.04,.16])box(nvmeDrive,.14,.15,.035,0x263044,x,0,.045);for(let i=0;i<8;i++)box(nvmeDrive,.018,.18,.015,0xbba366,.36+i*.013,0,.03);ring(nvmeDrive,.024,.006,mat(0x909b9f),-.39,0,.035);
roundedBox(sataDrive,.82,.58,.09,0x292f3c,.03);box(sataDrive,.62,.25,.008,0x758195,0,0,.052);decal(sataDrive,'SATA SSD',.5,0,-.02,.059,'#18232c');box(sataDrive,.28,.07,.05,0xbda262,.1,-.3,0);
roundedBox(hardDrive,.8,.65,.16,0x77818d,.025);mesh(new THREE.CylinderGeometry(.23,.23,.018,48).rotateX(Math.PI/2),mat(0xced6df,.9,.2),hardDrive,-.08,.04,.095);ring(hardDrive,.2,.005,mat(0x8093a3),-.08,.04,.108);mesh(new THREE.CylinderGeometry(.045,.045,.025,16).rotateX(Math.PI/2),mat(0x5b6778),hardDrive,-.08,.04,.11);const arm=box(hardDrive,.06,.32,.025,0x303a49,.15,-.06,.13);arm.rotation.z=-.65;decal(hardDrive,'HDD',.3,.08,-.25,.11);
// La fuente sale hacia el lateral y el frente, sin atravesar el piso del gabinete.
// Estas direcciones se usan también al incorporar o retirar cada componente.
const psu=part('psu',[.46,-1.42,.02],[1.6,1.15,.7]);
for(const x of [-.575,.575])box(psu,.03,.64,1.48,0x2a3448,x,0,0);
for(const y of [-.305,.305])box(psu,1.18,.03,1.48,0x2a3448,0,y,0);
box(psu,1.18,.64,.03,0x2a3448,0,0,-.725);
ventedPanel(psu,1.18,.64,.03,[[0,0,.225]],0x2a3448,0,0,.725);
fan(psu,0,0,.80,.23);
const cooler=part('cooler',[-.13,1.01,-.15],[-.3,1.5,1.7]);
// Placa de contacto y cuatro separadores llegan hasta la motherboard.
box(cooler,.47,.47,.04,0xb49d7e,0,0,-.35);
for(const y of [-.34,.34])box(cooler,.8,.055,.08,0x707d8c,0,y,-.35);
for(const x of [-.34,.34])for(const y of [-.34,.34]){
  mesh(new THREE.CylinderGeometry(.022,.022,.28,10).rotateX(Math.PI/2),mat(0x8f9aa6),cooler,x,y,-.51);
  screw(cooler,x,y,-.295,.024);
}
const airTower=new THREE.Group(),stockCooler=new THREE.Group(),liquidCooler=new THREE.Group();cooler.add(airTower,stockCooler,liquidCooler);
box(airTower,.38,.38,.09,0xaf8c61,0,0,-.29);
for(let i=0;i<13;i++)box(airTower,.62,.045,.64,0x8b99a8,0,-.3+i*.048,0);
for(const x of [-.18,.18]){
  const pipe=new THREE.CatmullRomCurve3([new THREE.Vector3(x,0,-.30),new THREE.Vector3(x,-.29,-.25),new THREE.Vector3(x,-.38,0),new THREE.Vector3(x,-.28,.18),new THREE.Vector3(x,.29,.18)]);
  mesh(new THREE.TubeGeometry(pipe,24,.022,8,false),mat(0xc3a78a),airTower);
}
fan(airTower,0,0,.37,.3);
box(stockCooler,.62,.62,.025,0x3c4958,0,0,-.31);
for(const x of [-.255,.255])for(const y of [-.255,.255])mesh(new THREE.CylinderGeometry(.016,.016,.44,8).rotateX(Math.PI/2),mat(0x758291),stockCooler,x,y,-.08);
mesh(new THREE.CylinderGeometry(.20,.20,.36,32).rotateX(Math.PI/2),mat(0x7c8795),stockCooler,0,0,-.16);
for(let i=0;i<20;i++){const fin=box(stockCooler,.015,.47,.3,0x9aa6b1,0,0,-.12);fin.rotation.z=i*Math.PI/20;}
for(let i=0;i<9;i++)ring(stockCooler,.26-i*.008,.009,mat(0x7c8795),0,0,i*.016);fan(stockCooler,0,0,.18,.26);
mesh(new THREE.CylinderGeometry(.23,.23,.26,40).rotateX(Math.PI/2),mat(0x293644),liquidCooler,0,0,-.20);ring(liquidCooler,.21,.014,glow,0,0,-.06);
const radiatorAssembly=new THREE.Group(),coolantHoses=new THREE.Group();liquidCooler.add(radiatorAssembly,coolantHoses);
for(const x of [-.82,.82])box(radiatorAssembly,.06,.18,.68,0x27313f,x,0,0);
for(const z of [-.325,.325])box(radiatorAssembly,1.7,.18,.03,0x27313f,0,0,z);
for(const y of [-.075,.075]){
  const cover=ventedPanel(radiatorAssembly,1.7,.68,.03,[[-.4,0,.28],[.4,0,.28]],0x384353,0,y,0);cover.rotation.x=Math.PI/2;
}
for(let x=-.75;x<=.75;x+=.045)box(radiatorAssembly,.009,.115,.57,0x657180,x,0,0);
for(const x of [-.4,.4]){const f=fan(radiatorAssembly,x,-.15,0,.27);f.rotation.x=Math.PI/2;}
for(const z of [.09,.21])mesh(new THREE.CylinderGeometry(.044,.044,.09,16).rotateZ(Math.PI/2),mat(0x647384),radiatorAssembly,.875,0,z);
let hoseMount='';
function alignRadiator(){
  radiatorAssembly.position.copy(RAD_MOUNT).sub(cooler.userData.base);
  const mount=radiatorAssembly.position;
  const key=mount.toArray().join(',');if(hoseMount===key)return;hoseMount=key;
  clearGeometry(coolantHoses);
  for(const offset of [-.06,.06]){
    const curve=new THREE.CatmullRomCurve3([new THREE.Vector3(.16+offset,.06,-.08),new THREE.Vector3(.66+offset,.12,.21),new THREE.Vector3(mount.x+1.08,mount.y-.20,mount.z+.35),new THREE.Vector3(mount.x+.92,mount.y,mount.z+.15+offset)]);
    mesh(new THREE.TubeGeometry(curve,32,.027,8,false),mat(0x202832,.05,.8),coolantHoses);
  }
}
alignRadiator();
// Base y grilla para dar profundidad a los componentes.
const floor=mesh(new THREE.CylinderGeometry(2.65,2.75,.12,80),mat(0x172136,.3,.75),scene,0,-2.14,0);floor.receiveShadow=true;
const ground=mesh(new THREE.PlaneGeometry(200,200),new THREE.ShadowMaterial({opacity:.2}),scene,0,-2.22,0);ground.rotation.x=-Math.PI/2;
const grid=new THREE.GridHelper(32,40,0x31425b,0x1c2b42);grid.position.y=-2.23;grid.material.transparent=true;grid.material.opacity=.22;scene.add(grid);
ring(scene,2.42,.008,mat(0x53684f),0,-2.07,0).rotation.x=Math.PI/2;
let reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
matchMedia('(prefers-reduced-motion: reduce)').addEventListener('change',e=>{reduced=e.matches;auto=!reduced;pressed('rotate',auto);});
let auto=!reduced,exploded=false,powered=false,powerAmount=0,fanSpeed=0,inspected=null,yaw=.7,baseYaw=.7,orbitTime=0,pitch=1.28,distance=10.6,targetDistance=10.6,assembledDistance=10.6,drag=false,lastX=0,lastY=0,moved=0,current='cpu',selected={},lastPayload='',lastTime=0,toastUntil=0,labels={};
const outlineMaterial=new THREE.LineBasicMaterial({color:0xc6ff73,transparent:true,opacity:.35});
const focusOutline=new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(.6,.6,.25)),outlineMaterial);assembly.add(focusOutline);
const outlines={cpu:[.6,.6,.25],motherboard:[2.1,2.7,.2],ram:[.5,1.3,.4],gpu:[2.1,.55,1],storage:[.9,.35,.2],psu:[1.3,.7,1.55],case:[2.75,3.8,2.2],cooler:[.8,.85,.85]};
const raycaster=new THREE.Raycaster(),mouse=new THREE.Vector2(),projected=new THREE.Vector3();
function pressed(id,v){$(id).setAttribute('aria-pressed',String(v));}
pressed('rotate',auto);
$('rotate').onclick=()=>{auto=!auto;baseYaw=yaw;orbitTime=0;pressed('rotate',auto);};
$('explode').onclick=()=>{
  exploded=!exploded;
  if(exploded){assembledDistance=targetDistance;targetDistance=Math.max(targetDistance,14);}
  else targetDistance=assembledDistance;
  lookTarget.set(0,exploded ? .65 : .15,0);
  pressed('explode',exploded);$('explode').querySelector('span').textContent=exploded?'Contraer':'Expandir';
  $('explode').title=exploded?'Volver a ensamblar los componentes':'Expandir los componentes para ver el interior';
};
$('home').onclick=()=>{yaw=baseYaw=.7;orbitTime=0;pitch=1.28;assembledDistance=10.6;targetDistance=exploded?14:10.6;lookTarget.set(0,exploded ? .65 : .15,0);};
function updatePowerControl(){
  pressed('power',powered);$('power').querySelector('span').textContent=powered?'Apagar':'Encender';
  $('power').title=powered?'Apagar el equipo':'Encender el equipo';host.dataset.powered=String(powered);
}
$('power').onclick=()=>{powered=!powered;updatePowerControl();toast(powered?'Equipo encendido.':'Equipo apagado.');};
$('zoom-in').onclick=()=>targetDistance=Math.max(6,targetDistance-.9);
$('zoom-out').onclick=()=>targetDistance=Math.min(16,targetDistance+.9);
const canvas=renderer.domElement,pointers=new Map();let pinchDistance=0;
canvas.addEventListener('pointerdown',e=>{auto=false;pressed('rotate',false);pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});canvas.setPointerCapture(e.pointerId);drag=true;moved=0;lastX=e.clientX;lastY=e.clientY;if(pointers.size===2){const p=[...pointers.values()];pinchDistance=Math.hypot(p[0].x-p[1].x,p[0].y-p[1].y);}});
canvas.addEventListener('pointermove',e=>{if(!pointers.has(e.pointerId))return;sceneDirty=true;pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});if(pointers.size===2){const p=[...pointers.values()];const d=Math.hypot(p[0].x-p[1].x,p[0].y-p[1].y);targetDistance=THREE.MathUtils.clamp(targetDistance+(pinchDistance-d)*.025,6,16);pinchDistance=d;moved=20;return;}const dx=e.clientX-lastX,dy=e.clientY-lastY;moved+=Math.abs(dx)+Math.abs(dy);yaw-=dx*.006;pitch=THREE.MathUtils.clamp(pitch-dy*.005,.35,2.55);lastX=e.clientX;lastY=e.clientY;});
function hidePartLabel(){inspected=null;$('part-label').hidden=true;host.dataset.inspected='';}
function visibleObject(object){for(let o=object;o;o=o.parent)if(!o.visible)return false;return true;}
canvas.addEventListener('pointerup',e=>{
  pointers.delete(e.pointerId);drag=pointers.size>0;if(moved>5)return;
  const r=canvas.getBoundingClientRect();mouse.set((e.clientX-r.left)/r.width*2-1,-(e.clientY-r.top)/r.height*2+1);raycaster.setFromCamera(mouse,camera);
  for(const hit of raycaster.intersectObjects(assembly.children,true)){
    if(!visibleObject(hit.object))continue;
    let o=hit.object;while(o&&!o.userData.category)o=o.parent;
    if(o?.userData.selected){inspected=o.userData.category;host.dataset.inspected=inspected;return;}
  }
  hidePartLabel();
});
document.addEventListener('pointerdown',event=>{if(!$('part-label').contains(event.target))hidePartLabel();},true);
const dismissFromParent=()=>hidePartLabel();
const dismissOnEscape=event=>{if(event.key==='Escape')hidePartLabel();};
parent.document.addEventListener('pointerdown',dismissFromParent,true);
parent.document.addEventListener('keydown',dismissOnEscape);
document.addEventListener('keydown',dismissOnEscape);
$('part-close').onclick=()=>hidePartLabel();
$('part-open').onclick=()=>{
  if(!inspected||!selected[inspected])return;
  parent.postMessage({type:'pc-builder:navigate',category:inspected},parent.location.origin);
  hidePartLabel();
};
window.addEventListener('pagehide',()=>{
  parent.document.removeEventListener('pointerdown',dismissFromParent,true);
  parent.document.removeEventListener('keydown',dismissOnEscape);
},{once:true});
canvas.addEventListener('pointercancel',e=>{pointers.delete(e.pointerId);drag=pointers.size>0;});
canvas.addEventListener('wheel',e=>{e.preventDefault();sceneDirty=true;targetDistance=THREE.MathUtils.clamp(targetDistance+e.deltaY*.008,6,16);},{passive:false});
function toast(text){$('toast').textContent=text;$('toast').style.opacity='1';toastUntil=performance.now()+2300;}
function sync(){
  // La escena persiste: Gradio solo actualiza el estado serializado.
  const data=parent.document.querySelector('#scene_state [data-build]')?.getAttribute('data-build');
  if(!data||data===lastPayload)return;lastPayload=data;sceneDirty=true;
  let payload;try{payload=JSON.parse(data);}catch{return;}
  const previousCategory=current,previousSelection=selected;
  current=payload.category;selected=payload.components||{};labels=payload.labels||{};
  if(inspected&&(current!==previousCategory||!selected[inspected]||selected[inspected].id!==previousSelection[inspected]?.id))hidePartLabel();
  if((selected.gpu?.id||'')!==host.dataset.gpuModel)rebuildGPU(selected.gpu);
  for(const [cat,g] of Object.entries(parts)){
    const item=selected[cat];const ud=g.userData;
    if(item&&ud.id!==item.id){ud.amount=0;toast(`${payload.labels[cat]} incorporado`);}
    ud.id=item?.id;ud.selected=!!item;ud.target=item?1:0;
  }
  // Variaciones derivadas de atributos reales, sin afirmar precisión CAD.
  const form=selected.motherboard?.form_factor;
  mb.scale.set(form==='ITX'?.72:form==='mATX'?.88:1,form==='ITX'?.70:form==='mATX'?.84:1,1);
  // Socket y disipador siguen al socket dibujado de cada formato de placa.
  cpu.userData.base.set(.12-.25*mb.scale.x,.36+.65*mb.scale.y,-.59);
  cooler.userData.base.set(cpu.userData.base.x,cpu.userData.base.y,-.15);
  ram.userData.base.set(.12+.71*mb.scale.x,.36+.46*mb.scale.y,-.6);
  alignRadiator();
  gpu.scale.x=1;
  ram.children.forEach((m,i)=>{m.visible=(selected.ram?.modules??2)>1||i<8;});
  const storageType=selected.storage?.storage_type||'';
  nvmeDrive.visible=selected.storage?.interface!=='SATA';sataDrive.visible=selected.storage?.interface==='SATA'&&storageType!=='HDD';hardDrive.visible=storageType==='HDD';
  host.dataset.storageType=storageType;
  psu.scale.x=selected.psu?.form_factor==='SFX'?.8:1;
  const coolingName=selected.cooler?.model?.toLowerCase()||'';
  const liquid=coolingName.includes('liquid');const stock=!liquid&&(selected.cooler?.height_mm||155)<85;
  airTower.visible=!liquid&&!stock;stockCooler.visible=stock;liquidCooler.visible=liquid;
  cooler.scale.y=1;
  airTower.scale.y=selected.cooler?.height_mm?THREE.MathUtils.clamp(selected.cooler.height_mm/155,.75,1.2):1;
  host.dataset.coolerType=liquid?'liquid':stock?'stock':'tower';
  $('installed').textContent=`${Object.keys(selected).length} de 8 componentes`;
  host.dataset.selectedCount=String(Object.keys(selected).length);
  host.dataset.category=current;
  const dims=outlines[current];focusOutline.geometry.dispose();focusOutline.geometry=new THREE.EdgesGeometry(new THREE.BoxGeometry(...dims));
  $('power').hidden=Object.keys(selected).length!==8;
  if(Object.keys(selected).length!==8)powered=false;
  updatePowerControl();
}
const resize=()=>{const w=host.clientWidth,h=host.clientHeight;if(!w||!h)return;sceneDirty=true;renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();};new ResizeObserver(resize).observe(host);resize();
const observer=new IntersectionObserver(entries=>{host.dataset.inView=String(entries[0].isIntersecting);});observer.observe(host);
new ResizeObserver(entries=>host.style.setProperty('--toolbar-height',`${entries[0].contentRect.height}px`)).observe($('scene-toolbar'));
$('loading').remove();window.__sceneReady=true;window.__sceneInstance=crypto.randomUUID();
let tick=0,lastRender=0;
function animate(time){requestAnimationFrame(animate);if(time-lastRender<32)return;lastRender=time;const dt=Math.min((time-lastTime)/1000,.05)||.016;lastTime=time;if(++tick%5===0)sync();if(host.dataset.inView==='false'||document.hidden)return;
  let moving=(!reduced&&(auto||powered||!selected[current]))||drag;
  moving||=Math.abs(distance-targetDistance)>.001||look.distanceToSquared(lookTarget)>.000001;
  if(auto&&!drag&&!reduced){orbitTime+=dt;yaw=baseYaw+Math.sin(orbitTime*.22)*.28;}
  if(reduced){distance=targetDistance;look.copy(lookTarget);}
  else{distance=THREE.MathUtils.damp(distance,targetDistance,5,dt);look.lerp(lookTarget,1-Math.exp(-dt*5));}
  camera.position.set(Math.sin(yaw)*Math.sin(pitch)*distance,Math.cos(pitch)*distance+.2,Math.cos(yaw)*Math.sin(pitch)*distance);camera.lookAt(look);
  for(const [cat,g] of Object.entries(parts)){
    const u=g.userData;moving||=Math.abs(u.amount-u.target)>.001;u.amount=reduced?u.target:THREE.MathUtils.damp(u.amount,u.target,5,dt);g.visible=u.amount>.01;
    const enter=(1-u.amount);const spread=exploded?1:0;
    const destination=u.base.clone().addScaledVector(u.out,spread+enter*1.8);moving||=g.position.distanceToSquared(destination)>.000001;g.position.lerp(destination,reduced?1:1-Math.exp(-dt*6));
    g.rotation.y=enter*.35;const scale=Math.max(.001,u.amount);g.scale.z=scale;
  }
  ghost.material.opacity=selected.case ? .001 : .2;
  moving||=Math.abs(powerAmount-Number(powered))>.001;
  powerAmount=reduced?Number(powered):THREE.MathUtils.damp(powerAmount,Number(powered),4,dt);
  glow.color.lerpColors(ledOff,ledOn,powerAmount);glow.emissiveIntensity=powerAmount*3.2;
  haloMaterial.visible=powerAmount>.01;haloMaterial.opacity=powerAmount*.8;powerGreen.intensity=powerAmount*11;powerBlue.intensity=powerAmount*7;
  fanSpeed=reduced?0:THREE.MathUtils.damp(fanSpeed,powered?9:0,4,dt);
  moving||=fanSpeed>.002;
  if(fanSpeed>.002)fans.forEach(f=>f.rotation.z-=dt*fanSpeed);
  focusOutline.visible=!selected[current];
  if(parts[current])focusOutline.position.copy(parts[current].userData.base);
  outlineMaterial.opacity=reduced ? .3 : .25+Math.sin(time*.002)*.1;
  const p=parts[inspected],item=selected[inspected],label=$('part-label');
  if(p&&item&&p.visible){
    label.hidden=false;$('part-category').textContent=(labels[inspected]||inspected).toUpperCase();$('part-model').textContent=item.model;
    $('part-open').setAttribute('aria-label',`Abrir selección de ${labels[inspected]||inspected}`);
    p.getWorldPosition(projected);projected.project(camera);
    const x=(projected.x*.5+.5)*host.clientWidth,y=(-projected.y*.5+.5)*host.clientHeight;
    label.style.left=`${Math.max(12,Math.min(host.clientWidth-label.offsetWidth-12,x+15))}px`;
    label.style.top=`${Math.max(95+label.offsetHeight/2,Math.min($('scene-toolbar').offsetTop-14-label.offsetHeight/2,y))}px`;
  }else label.hidden=true;
  if(time>toastUntil)$('toast').style.opacity='0';
  // Con la cámara y la PC estáticas alcanza con redibujar cuando cambia algo.
  if(sceneDirty||moving){renderer.render(scene,camera);sceneDirty=false;}
}
requestAnimationFrame(animate);
canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();toast('La vista 3D se pausó. Recargá para recuperarla.');});
