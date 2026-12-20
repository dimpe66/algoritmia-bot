// Three.js r160, vendorizado: la experiencia no depende de un CDN.
const THREE = await import('__THREE_URL__').catch(error => {
  document.getElementById('loading').innerHTML = '<div class="error">No se pudo cargar la vista 3D. Podés seguir eligiendo tus componentes o cambiar al modo experto.</div>';
  throw error;
});
const $ = id => document.getElementById(id);
const host = $('studio');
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
const glow=new THREE.MeshStandardMaterial({color:0xc6ff73,emissive:0x98fa38,emissiveIntensity:.9,metalness:.3,roughness:.35});
const violet=new THREE.MeshStandardMaterial({color:0xa9b8ff,emissive:0x4e65ff,emissiveIntensity:.65});
function fan(parent,x,y,z,r=.4){const g=new THREE.Group();g.position.set(x,y,z);parent.add(g);ring(g,r,.028,glow,0,0,0);ring(g,r*.86,.012,mat(0x414b61),0,0,.008);mesh(new THREE.CylinderGeometry(.09,.09,.09,20).rotateX(Math.PI/2),mat(0x69758e),g);const rotor=new THREE.Group();g.add(rotor);for(let i=0;i<7;i++){const b=box(rotor,r*.27,r*.65,.025,0x323d50);b.position.set(Math.sin(i*Math.PI*2/7)*r*.45,Math.cos(i*Math.PI*2/7)*r*.45,0);b.rotation.z=-i*Math.PI*2/7+.4;}fans.push(rotor);return g;}
function part(category,position,explode){const g=new THREE.Group();assembly.add(g);g.position.fromArray(position);g.userData={category,base:new THREE.Vector3(...position),out:new THREE.Vector3(...explode),amount:0,target:0,selected:false,id:null};parts[category]=g;return g;}
// Gabinete abierto: el costado visible queda libre para inspeccionar el armado.
const chassis=part('case',[0,0,0],[0,0,0]);
box(chassis,2.65,.13,2.1,0x252d3e,0,-1.85,0);box(chassis,2.65,.1,2.1,0x30394b,0,1.85,0);
box(chassis,.11,3.7,2.1,0x20283a,-1.28,0,0);box(chassis,.12,3.7,.12,0x68748b,1.28,0,-.99);box(chassis,.12,3.7,.12,0x68748b,1.28,0,.99);
const backPanel=box(chassis,2.5,3.55,.06,new THREE.MeshStandardMaterial({color:0x1e2839,transparent:true,opacity:.3,metalness:.4,roughness:.5,depthWrite:false}),0,0,-1.02);backPanel.castShadow=false;
box(chassis,2.5,.7,1.95,0x222c3e,0,-1.43,0);
for(const x of [-.95,.95])for(const z of [-.7,.7])box(chassis,.32,.17,.4,0x131c2c,x,-2,z);
const front=new THREE.Group();front.position.set(-1.22,0,0);front.rotation.y=Math.PI/2;chassis.add(front);for(let y of [-.87,.15,1.17])fan(front,0,y,0,.4);
for(let i=0;i<12;i++)box(chassis,.032,.014,1.5,0x566078,-.9+i*.16,1.91,0);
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
const gpu=part('gpu',[.03,-.25,.12],[.2,-.2,1.9]);
const gpuBody=box(gpu,2.05,.42,.85,0x3d485c);box(gpu,2.1,.035,.9,0x778397,0,.23,0);box(gpu,1.65,.025,.035,glow,0,.08,.44);
for(let x of [-.65,0,.65]){const f=fan(gpu,x,-.23,0,.27);f.rotation.x=Math.PI/2;}
const storage=part('storage',[.32,-.52,-.64],[1.5,-.4,1]);box(storage,.8,.23,.08,0x1b3838);box(storage,.65,.2,.04,0x6e798b,0,0,.065);for(let x of [-.24,-.08,.08,.24])box(storage,.045,.14,.02,0x263044,x,0,.095);
const psu=part('psu',[.46,-1.42,.02],[.2,-1.1,1.3]);box(psu,1.18,.64,1.48,0x2a3448);fan(psu,0,0,.76,.23);for(let i=0;i<6;i++)box(psu,.035,.42,.02,0x151f31,-.48+i*.09,0,.76);
const cooler=part('cooler',[-.13,1.01,-.15],[-.3,1.5,1.7]);
for(let i=0;i<13;i++)box(cooler,.62,.045,.64,0x8b99a8,0,-.3+i*.048,0);for(let x of [-.18,.18])box(cooler,.045,.85,.045,0xc3a78a,x,-.12,0);fan(cooler,0,0,.37,.3);
// Base y grilla para dar profundidad a los componentes.
const floor=mesh(new THREE.CylinderGeometry(2.65,2.75,.12,80),mat(0x172136,.3,.75),scene,0,-2.14,0);floor.receiveShadow=true;
const ground=mesh(new THREE.PlaneGeometry(200,200),new THREE.ShadowMaterial({opacity:.2}),scene,0,-2.22,0);ground.rotation.x=-Math.PI/2;
const grid=new THREE.GridHelper(32,40,0x31425b,0x1c2b42);grid.position.y=-2.23;grid.material.transparent=true;grid.material.opacity=.22;scene.add(grid);
ring(scene,2.42,.008,mat(0x53684f),0,-2.07,0).rotation.x=Math.PI/2;
let reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
matchMedia('(prefers-reduced-motion: reduce)').addEventListener('change',e=>{reduced=e.matches;auto=!reduced;pressed('rotate',auto);});
let auto=!reduced,exploded=false,powered=false,yaw=.7,baseYaw=.7,orbitTime=0,pitch=1.28,distance=10.6,targetDistance=10.6,drag=false,lastX=0,lastY=0,moved=0,current='cpu',selected={},lastPayload='',lastTime=0,toastUntil=0,labels={};
const outlineMaterial=new THREE.LineBasicMaterial({color:0xc6ff73,transparent:true,opacity:.35});
const focusOutline=new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(.6,.6,.25)),outlineMaterial);assembly.add(focusOutline);
const outlines={cpu:[.6,.6,.25],motherboard:[2.1,2.7,.2],ram:[.5,1.3,.4],gpu:[2.1,.55,1],storage:[.9,.35,.2],psu:[1.3,.7,1.55],case:[2.75,3.8,2.2],cooler:[.8,.85,.85]};
const raycaster=new THREE.Raycaster(),mouse=new THREE.Vector2(),projected=new THREE.Vector3();
function pressed(id,v){$(id).setAttribute('aria-pressed',String(v));}
pressed('rotate',auto);
$('rotate').onclick=()=>{auto=!auto;baseYaw=yaw;orbitTime=0;pressed('rotate',auto);};
$('explode').onclick=()=>{exploded=!exploded;pressed('explode',exploded);$('explode').textContent=exploded?'◇ Ensamblar':'◇ Desarmar';};
$('home').onclick=()=>{yaw=baseYaw=.7;orbitTime=0;pitch=1.28;targetDistance=10.6;lookTarget.set(0,.15,0);};
$('power').onclick=()=>{powered=!powered;pressed('power',powered);$('power').textContent=powered?'⏻ Apagar':'⏻ Encender';toast(powered?'Tu PC está lista para empezar.':'Iluminación apagada');};
$('zoom-in').onclick=()=>targetDistance=Math.max(6,targetDistance-.9);
$('zoom-out').onclick=()=>targetDistance=Math.min(16,targetDistance+.9);
const canvas=renderer.domElement,pointers=new Map();let pinchDistance=0;
canvas.addEventListener('pointerdown',e=>{auto=false;pressed('rotate',false);pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});canvas.setPointerCapture(e.pointerId);drag=true;moved=0;lastX=e.clientX;lastY=e.clientY;if(pointers.size===2){const p=[...pointers.values()];pinchDistance=Math.hypot(p[0].x-p[1].x,p[0].y-p[1].y);}});
canvas.addEventListener('pointermove',e=>{if(!pointers.has(e.pointerId))return;pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});if(pointers.size===2){const p=[...pointers.values()];const d=Math.hypot(p[0].x-p[1].x,p[0].y-p[1].y);targetDistance=THREE.MathUtils.clamp(targetDistance+(pinchDistance-d)*.025,6,16);pinchDistance=d;moved=20;return;}const dx=e.clientX-lastX,dy=e.clientY-lastY;moved+=Math.abs(dx)+Math.abs(dy);yaw-=dx*.006;pitch=THREE.MathUtils.clamp(pitch-dy*.005,.35,2.55);lastX=e.clientX;lastY=e.clientY;});
canvas.addEventListener('pointerup',e=>{pointers.delete(e.pointerId);drag=pointers.size>0;if(moved>5)return;const r=canvas.getBoundingClientRect();mouse.set((e.clientX-r.left)/r.width*2-1,-(e.clientY-r.top)/r.height*2+1);raycaster.setFromCamera(mouse,camera);for(const hit of raycaster.intersectObjects(assembly.children,true)){let o=hit.object;while(o&&!o.userData.category)o=o.parent;if(o?.userData.selected){current=o.userData.category;return;}}});
canvas.addEventListener('pointercancel',e=>{pointers.delete(e.pointerId);drag=pointers.size>0;});
canvas.addEventListener('wheel',e=>{e.preventDefault();targetDistance=THREE.MathUtils.clamp(targetDistance+e.deltaY*.008,6,16);},{passive:false});
function toast(text){$('toast').textContent=text;$('toast').style.opacity='1';toastUntil=performance.now()+2300;}
function sync(){
  // La escena persiste: Gradio solo actualiza el estado serializado.
  const data=parent.document.querySelector('#scene_state [data-build]')?.getAttribute('data-build');
  if(!data||data===lastPayload)return;lastPayload=data;
  let payload;try{payload=JSON.parse(data);}catch{return;}
  current=payload.category;selected=payload.components||{};labels=payload.labels||{};
  for(const [cat,g] of Object.entries(parts)){
    const item=selected[cat];const ud=g.userData;
    if(item&&ud.id!==item.id){ud.amount=0;toast(`${payload.labels[cat]} incorporado`);}
    ud.id=item?.id;ud.selected=!!item;ud.target=item?1:0;
  }
  // Variaciones derivadas de atributos reales, sin afirmar precisión CAD.
  const form=selected.motherboard?.form_factor;
  mb.scale.set(form==='ITX'?.72:form==='mATX'?.88:1,form==='ITX'?.70:form==='mATX'?.84:1,1);
  gpu.scale.x=selected.gpu?.length_mm?Math.max(.55,Math.min(1.16,selected.gpu.length_mm/300)):1;
  ram.children.forEach((m,i)=>{m.visible=(selected.ram?.modules??2)>1||i<8;});
  storage.scale.set(selected.storage?.interface==='SATA'?1.25:1,selected.storage?.interface==='SATA'?2:1,selected.storage?.interface==='SATA'?2:1);
  psu.scale.x=selected.psu?.form_factor==='SFX'?.8:1;
  cooler.scale.y=selected.cooler?.height_mm?THREE.MathUtils.clamp(selected.cooler.height_mm/155,.55,1.2):1;
  $('installed').textContent=`${Object.keys(selected).length} de 8 componentes`;
  host.dataset.selectedCount=String(Object.keys(selected).length);
  host.dataset.category=current;
  const dims=outlines[current];focusOutline.geometry.dispose();focusOutline.geometry=new THREE.EdgesGeometry(new THREE.BoxGeometry(...dims));
  $('power').hidden=Object.keys(selected).length!==8;
  if(Object.keys(selected).length!==8){powered=false;pressed('power',false);$('power').textContent='⏻ Encender';}
}
const resize=()=>{const w=host.clientWidth,h=host.clientHeight;if(!w||!h)return;renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();};new ResizeObserver(resize).observe(host);resize();
const observer=new IntersectionObserver(entries=>{host.dataset.inView=String(entries[0].isIntersecting);});observer.observe(host);
$('loading').remove();window.__sceneReady=true;window.__sceneInstance=crypto.randomUUID();
let tick=0,lastRender=0;
function animate(time){requestAnimationFrame(animate);if(time-lastRender<32)return;lastRender=time;const dt=Math.min((time-lastTime)/1000,.05)||.016;lastTime=time;if(++tick%5===0)sync();if(host.dataset.inView==='false'||document.hidden)return;
  if(auto&&!drag&&!reduced){orbitTime+=dt;yaw=baseYaw+Math.sin(orbitTime*.22)*.28;}
  distance=THREE.MathUtils.damp(distance,targetDistance,5,dt);look.lerp(lookTarget,1-Math.exp(-dt*5));
  camera.position.set(Math.sin(yaw)*Math.sin(pitch)*distance,Math.cos(pitch)*distance+.2,Math.cos(yaw)*Math.sin(pitch)*distance);camera.lookAt(look);
  for(const [cat,g] of Object.entries(parts)){
    const u=g.userData;u.amount=reduced?u.target:THREE.MathUtils.damp(u.amount,u.target,5,dt);g.visible=u.amount>.01;
    const enter=(1-u.amount);const spread=exploded?1:0;
    const destination=u.base.clone().addScaledVector(u.out,spread+enter*1.8);g.position.lerp(destination,reduced?1:1-Math.exp(-dt*6));
    g.rotation.y=enter*.35;const scale=Math.max(.001,u.amount);g.scale.z=cat==='storage'&&selected.storage?.interface==='SATA'?2*scale:scale;
  }
  ghost.material.opacity=selected.case ? .001 : .2;
  glow.emissiveIntensity=THREE.MathUtils.damp(glow.emissiveIntensity,powered?2:.35,4,dt);
  if(!reduced)fans.forEach(f=>f.rotation.z-=dt*(powered?9:.7));
  focusOutline.visible=!selected[current];
  if(parts[current])focusOutline.position.copy(parts[current].userData.base);
  outlineMaterial.opacity=reduced ? .3 : .25+Math.sin(time*.002)*.1;
  const p=parts[current], item=selected[current];
  if(p&&item&&p.visible){p.getWorldPosition(projected);projected.project(camera);const x=(projected.x*.5+.5)*host.clientWidth,y=(-projected.y*.5+.5)*host.clientHeight;$('part-label').style.left=`${Math.max(10,Math.min(host.clientWidth-185,x))}px`;$('part-label').style.top=`${Math.max(125,Math.min(host.clientHeight-155,y))}px`;$('part-label').style.opacity='1';$('part-category').textContent=(labels[current]||current).toUpperCase();$('part-model').textContent=item.model;}else $('part-label').style.opacity='0';
  if(time>toastUntil)$('toast').style.opacity='0';
  renderer.render(scene,camera);
}
requestAnimationFrame(animate);
canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();toast('La vista 3D se pausó. Recargá para recuperarla.');});
