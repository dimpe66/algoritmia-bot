// Three.js local. La vista reproduce configuraciones recibidas de Python;
// no implementa una segunda función de transición de la máquina.
const $ = id => document.getElementById(id);
const lab = $('turing-lab');
const viewport = $('viewport');
const motionPreference = matchMedia('(prefers-reduced-motion: reduce)');
let reduced = motionPreference.matches;
let run = {outcome:'idle', input:'AM5#AM5', left:'AM5', right:'AM5', frames:[], initial_tape:['_','A','M','5','#','A','M','5','_']};
let tape = new Map(), index = 0, playing = false, motion = null, rest = 0;
let animatedHead = 1, center = 4, desiredCenter = 4, visibleCells = 13;
let lastPayload = '', inView = true, disposed = false;
let renderer = null, renderScene = () => {}, resetCamera = () => {}, resizeScene = () => {};
const frame = () => run.frames[index];
const symbolAt = position => tape.get(position) ?? '_';
const finalIndex = () => run.frames.length - 1;
const speed = () => Number($('speed').value);
const currentHead = () => frame()?.head ?? 1;

function chooseCenter(head, instant = false) {
  const half = Math.floor(visibleCells / 2) - 1;
  if (instant) desiredCenter = Math.floor((run.initial_tape.length - 1) / 2);
  if (head < desiredCenter - half) desiredCenter = head + half;
  if (head > desiredCenter + half) desiredCenter = head - half;
  if (instant || reduced) center = desiredCenter;
}

function rebuildTape(target) {
  tape = new Map(run.initial_tape.map((symbol, cell) => [cell, symbol]));
  for (let k = 1; k <= target; k++) {
    const event = run.frames[k];
    if (event.write_at !== null) tape.set(event.write_at, event.write);
  }
}

function explain(state) {
  if (state === 'q_lee') return 'Busca el próximo símbolo de la primera cadena.';
  if (state?.startsWith('q_busca_')) return 'Avanza hasta encontrar el separador #.';
  if (state?.startsWith('q_compara_')) return 'Compara el símbolo con su par de la derecha.';
  if (state === 'q_vuelve') return 'Vuelve al comienzo para seguir comparando.';
  if (state === 'q_verifica') return 'Comprueba que no queden símbolos sin marcar.';
  if (state === 'q_acepta') return 'Las dos cadenas coinciden.';
  if (state === 'q_rechaza') return 'Las cadenas tienen símbolos o longitudes distintos.';
  return 'Simulá con los sockets de arriba.';
}

function updateHud() {
  const active = frame();
  const applied = motion ? run.frames[motion.target] : active;
  $('state').textContent = active?.state ?? (run.outcome === 'invalid' ? 'Entrada inválida' : 'Sin ejecutar');
  $('state').title = active?.state ?? '';
  $('phase').textContent = run.outcome === 'invalid' ? run.message : explain(active?.state);
  $('read').textContent = symbolAt(currentHead());
  $('head-index').textContent = currentHead();
  $('step').textContent = active?.step ?? 0;
  $('total').textContent = run.frames.at(-1)?.step ?? '—';
  $('timeline').max = Math.max(0, finalIndex());
  $('timeline').value = index;
  if (applied?.previous_state && applied.write_at !== null) {
    const direction = applied.move > 0 ? 'R' : 'L';
    $('delta').textContent = `δ(${applied.previous_state}, ${applied.read}) → (${applied.state}, ${applied.write}, ${direction})`;
    $('action').textContent = `Escribe ${applied.write} y mueve el cabezal a la ${applied.move > 0 ? 'derecha' : 'izquierda'}.`;
  } else if (applied?.note) {
    $('delta').textContent = `δ(${applied.previous_state}, ${applied.read}) sin definir`;
    $('action').textContent = 'La máquina se detiene en rechazo, sin escribir ni mover el cabezal.';
  } else {
    $('delta').textContent = active ? 'Configuración inicial de la cinta' : 'δ(estado, símbolo) → (estado, escritura, dirección)';
    $('action').textContent = active ? 'El cabezal comienza sobre el primer símbolo de la entrada.' : 'Cada avance corresponde a una transición real del simulador.';
  }
  let tone = 'idle', status = 'Lista para simular';
  if (run.outcome === 'invalid') {tone = 'invalid';status = 'Entrada inválida';}
  else if (active) {
    if (index === finalIndex() && !motion) {
      tone = run.outcome;
      status = {accepted:'Acepta · cadenas iguales', rejected:'Rechaza · cadenas distintas', limit:'Límite alcanzado'}[tone];
    } else {tone = playing ? 'running' : 'paused';status = playing ? 'En reproducción' : 'Pausada';}
  }
  $('result').dataset.tone = tone;
  $('result').textContent = status;
  $('lab-note').textContent = run.outcome === 'limit' && index === finalIndex() ? run.message :
    reduced ? 'Movimiento reducido activo. Avanzá paso a paso o iniciá la reproducción sin desplazamientos animados.' :
    'Podés pausar, volver atrás o explorar cualquier paso de la ejecución.';
  const ready = run.frames.length > 1;
  $('prev').disabled = !ready || (index === 0 && !motion);
  $('rewind').disabled = !ready || (index === 0 && !motion);
  $('next').disabled = !ready || (index === finalIndex() && !motion);
  $('end').disabled = !ready || (index === finalIndex() && !motion);
  $('play').disabled = !ready;
  $('timeline').disabled = !ready;
  $('play').querySelector('span').textContent = playing ? 'Pausar' : 'Reproducir';
  $('play').querySelector('use').setAttribute('href', playing ? '#icon-pause' : '#icon-play');
  $('play').setAttribute('aria-pressed', String(playing));
  lab.dataset.frame = index;
  lab.dataset.frameCount = run.frames.length;
  lab.dataset.state = active?.state ?? '';
  lab.dataset.head = currentHead();
  lab.dataset.symbol = symbolAt(currentHead());
  lab.dataset.outcome = tone;
  lab.dataset.playing = String(playing);
}

function seek(target) {
  playing = false; motion = null; rest = 0;
  index = Math.max(0, Math.min(finalIndex(), target));
  rebuildTape(index);
  animatedHead = currentHead();
  chooseCenter(animatedHead, true);
  updateHud();
}

function finishTransition() {
  index = motion.target;
  motion = null;
  animatedHead = currentHead();
  if (index === finalIndex()) playing = false;
  rest = reduced ? 650 / speed() : 90 / speed();
  updateHud();
}

function startTransition() {
  if (index >= finalIndex()) return;
  const next = run.frames[index + 1];
  if (next.write_at !== null) tape.set(next.write_at, next.write);
  motion = {target:index + 1, from:currentHead(), to:next.head, elapsed:0, paused:false};
  chooseCenter(next.head);
  updateHud();
  if (reduced) {animatedHead = next.head;finishTransition();}
}

$('play').onclick = () => {
  if (playing) {playing = false;if (motion) motion.paused = true;}
  else {
    if (index === finalIndex()) seek(0);
    playing = true;
    if (motion) motion.paused = false;
    rest = 0;
  }
  updateHud();
};
$('prev').onclick = () => seek(Math.max(0, index - (motion ? 0 : 1)));
$('next').onclick = () => {
  playing = false;
  if (motion) seek(motion.target);
  else startTransition();
};
$('rewind').onclick = () => seek(0);
$('end').onclick = () => seek(finalIndex());
$('timeline').oninput = () => seek(Number($('timeline').value));
$('home').onclick = () => resetCamera();
motionPreference.addEventListener('change', event => {
  reduced = event.matches;
  playing = false;
  if (motion) seek(motion.target);
  updateHud();
});

function sync() {
  const encoded = parent.document.querySelector('#turing_scene_state [data-turing]')?.getAttribute('data-turing');
  if (!encoded || encoded === lastPayload) return;
  let incoming;
  try {incoming = JSON.parse(encoded);} catch {return;}
  lastPayload = encoded;
  run = incoming;
  if (!run.initial_tape?.length) run.initial_tape = run.outcome === 'idle' ? ['_', ...Array.from(run.input), '_'] : ['_'];
  $('left-word').textContent = run.left || 'ε';
  $('right-word').textContent = run.right || 'ε';
  $('left-word').title = run.left || 'Cadena vacía';
  $('right-word').title = run.right || 'Cadena vacía';
  seek(0);
  playing = !reduced && run.frames.length > 1;
  rest = 600;
  lab.dataset.run = run.run_id || crypto.randomUUID();
  updateHud();
}

let THREE;
try {THREE = await import('__THREE_URL__');} catch {THREE = null;}

if (THREE) {
  try {
    renderer = new THREE.WebGLRenderer({antialias:true, alpha:true, powerPreference:'low-power'});
    renderer.setPixelRatio(Math.min(devicePixelRatio, 1.6));
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.3;
    renderer.domElement.setAttribute('aria-label', 'Cinta tridimensional con celdas y cabezal de lectura y escritura.');
    viewport.prepend(renderer.domElement);
    const scene = new THREE.Scene();
    scene.fog = new THREE.FogExp2(0x0b1017, .032);
    const camera = new THREE.PerspectiveCamera(36, 1, .1, 120);
    scene.add(new THREE.HemisphereLight(0xdcecff, 0x172132, 2.5));
    for (const [color, power, x, y, z] of [[0xe7efff,3,0,7,6],[0x9cc7e7,2,-6,3,-4],[0xc6f580,1.2,6,2,-2]]) {
      const light = new THREE.DirectionalLight(color, power);light.position.set(x,y,z);scene.add(light);
    }
    const grid = new THREE.GridHelper(65, 65, 0x2b3b4f, 0x182330);
    grid.position.y = -.65;grid.material.transparent = true;grid.material.opacity = .3;scene.add(grid);
    const steel = new THREE.MeshStandardMaterial({color:0x26394a, metalness:.55, roughness:.45});
    const dark = new THREE.MeshStandardMaterial({color:0x111f2c, metalness:.5, roughness:.5});
    const glow = new THREE.MeshStandardMaterial({color:0xc6f580, emissive:0xa1dc5b, emissiveIntensity:.5, roughness:.4});
    const box = (parent, width, height, depth, material, x=0, y=0, z=0) => {
      const mesh = new THREE.Mesh(new THREE.BoxGeometry(width,height,depth), material);
      mesh.position.set(x,y,z);parent.add(mesh);return mesh;
    };
    function roundedSlab(width, depth, height, radius=.09) {
      const s = new THREE.Shape(), x = -width/2, z = -depth/2;
      s.moveTo(x+radius,z);s.lineTo(x+width-radius,z);s.quadraticCurveTo(x+width,z,x+width,z+radius);
      s.lineTo(x+width,z+depth-radius);s.quadraticCurveTo(x+width,z+depth,x+width-radius,z+depth);
      s.lineTo(x+radius,z+depth);s.quadraticCurveTo(x,z+depth,x,z+depth-radius);
      s.lineTo(x,z+radius);s.quadraticCurveTo(x,z,x+radius,z);
      return new THREE.ExtrudeGeometry(s,{depth:height,bevelEnabled:true,bevelSize:.014,bevelThickness:.014,bevelSegments:2,steps:1,curveSegments:5}).rotateX(-Math.PI/2);
    }
    const cellGeometry = roundedSlab(.92,1.02,.18);
    const glyphGeometry = new THREE.PlaneGeometry(.78,.78).rotateX(-Math.PI/2);
    const pitch = 1.06;
    const deck = new THREE.Group();scene.add(deck);
    const foundation = box(deck,1,.2,1.64,dark,0,-.28);
    const frontRail = box(deck,1,.06,.055,steel,0,-.1,.76);
    const backRail = box(deck,1,.06,.055,steel,0,-.1,-.76);
    const accentRail = box(deck,1,.015,.018,glow,0,-.17,.83);
    const head = new THREE.Group();scene.add(head);
    box(head,1.28,.16,.31,steel,0,.92,-.62);
    box(head,.82,.035,.018,glow,0,.94,-.45);
    for (const x of [-.58,.58]) box(head,.085,.67,.1,steel,x,.54,-.65);
    box(head,.19,.22,.18,dark,0,.72,-.45);
    const beamGeo = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(0,.66,-.4),new THREE.Vector3(0,.29,0)]);
    head.add(new THREE.Line(beamGeo,new THREE.LineBasicMaterial({color:0xc6f580,transparent:true,opacity:.7})));
    const bracket = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(1,.028,1.1)),new THREE.LineBasicMaterial({color:0xc6f580,transparent:true,opacity:.85}));
    bracket.position.y = .29;head.add(bracket);
    let cells = [], currentCount = 0;
    function createCell() {
      const group = new THREE.Group();scene.add(group);
      const material = new THREE.MeshStandardMaterial({color:0x1b2b3d,metalness:.45,roughness:.5,transparent:true});
      const tile = new THREE.Mesh(cellGeometry,material);tile.position.y = .04;group.add(tile);
      const canvas = document.createElement('canvas');canvas.width = canvas.height = 128;
      const ctx = canvas.getContext('2d');
      const texture = new THREE.CanvasTexture(canvas);texture.colorSpace = THREE.SRGBColorSpace;
      const ink = new THREE.MeshBasicMaterial({map:texture,transparent:true,depthWrite:false});
      const glyph = new THREE.Mesh(glyphGeometry,ink);glyph.position.y = .24;group.add(glyph);
      return {group,material,texture,ink,ctx,lastSymbol:null};
    }
    function redrawGlyph(cell, symbol) {
      cell.ctx.clearRect(0,0,128,128);
      cell.ctx.textAlign = 'center';cell.ctx.textBaseline = 'middle';
      cell.ctx.font = `${symbol === '·' ? 110 : 82}px Consolas, monospace`;
      cell.ctx.fillStyle = symbol === '·' ? '#c6f580' : symbol === '#' ? '#f3ce87' : symbol === '_' ? '#71869e' : '#edf2f7';
      cell.ctx.fillText(symbol,64,66);cell.texture.needsUpdate = true;cell.lastSymbol = symbol;
    }
    let yaw = .12, elevation = .69, zoom = 1, dragging = false, lastX = 0, lastY = 0;
    resetCamera = () => {yaw=.12;elevation=.69;zoom=1;};
    resizeScene = () => {
      const width = viewport.clientWidth, height = viewport.clientHeight;
      if (!width || !height) return;
      renderer.setSize(width,height,false);camera.aspect=width/height;camera.updateProjectionMatrix();
      visibleCells = width > 1000 ? 15 : width > 650 ? 11 : 7;
      if (currentCount !== visibleCells) {
        cells.forEach(cell=>{scene.remove(cell.group);cell.material.dispose();cell.texture.dispose();cell.ink.dispose();});
        cells=Array.from({length:visibleCells+4},createCell);currentCount=visibleCells;
        foundation.scale.x=frontRail.scale.x=backRail.scale.x=accentRail.scale.x=(visibleCells+1.5)*pitch;
        chooseCenter(currentHead(),true);
      }
    };
    const observer = new ResizeObserver(resizeScene);observer.observe(viewport);resizeScene();
    const canvas = renderer.domElement;
    canvas.addEventListener('pointerdown',event=>{dragging=true;lastX=event.clientX;lastY=event.clientY;canvas.setPointerCapture(event.pointerId);});
    canvas.addEventListener('pointermove',event=>{if(!dragging)return;yaw=Math.max(-.65,Math.min(.65,yaw+(event.clientX-lastX)*.003));elevation=Math.max(.45,Math.min(1.15,elevation+(event.clientY-lastY)*.004));lastX=event.clientX;lastY=event.clientY;});
    for(const eventName of ['pointerup','pointercancel'])canvas.addEventListener(eventName,()=>dragging=false);
    canvas.addEventListener('wheel',event=>{event.preventDefault();zoom=Math.max(.75,Math.min(1.5,zoom+event.deltaY*.001));},{passive:false});
    canvas.addEventListener('webglcontextlost',event=>{event.preventDefault();$('scene-message').hidden=false;$('scene-message').textContent='La vista 3D se pausó. Podés usar los controles y la traza textual, o recargar para recuperarla.';});
    renderScene = (dt,time) => {
      center = reduced ? desiredCenter : center+(desiredCenter-center)*(1-Math.exp(-dt*7));
      const half = (visibleCells-1)/2, start = Math.floor(center)-half-2;
      const separator = run.initial_tape.indexOf('#');
      const target = motion ? run.frames[motion.target] : null;
      const writing = motion && motion.elapsed < 230/speed() && !motion.paused;
      cells.forEach((cell,k)=>{
        const position=start+k, x=(position-center)*pitch, symbol=symbolAt(position);
        const fade=Math.max(0,Math.min(1,(visibleCells/2+1.4-Math.abs(position-center))/.9));
        cell.group.visible=fade>.01;cell.group.position.x=x;
        cell.material.opacity=cell.ink.opacity=fade;
        cell.material.color.setHex(symbol==='·'?0x2c4934:symbol==='#'?0x3a3327:symbol==='_'?0x121d29:position<separator?0x1b2b3d:0x1b3236);
        const pulsing=writing&&target.write_at===position;
        cell.material.emissive.setHex(pulsing?0xb9923b:0x000000);
        cell.material.emissiveIntensity=pulsing ? .22 : 0;
        cell.group.position.y=pulsing?Math.sin(Math.min(1,motion.elapsed/(230/speed()))*Math.PI)*.065:0;
        if (symbol!==cell.lastSymbol) redrawGlyph(cell,symbol);
      });
      head.position.x=(animatedHead-center)*pitch;
      const outcome=index===finalIndex()&&!motion?run.outcome:null;
      const headColor=outcome==='rejected'||outcome==='invalid'?0xffaaa1:outcome==='limit'?0xf3ce87:0xc6f580;
      glow.color.setHex(headColor);glow.emissive.setHex(headColor);bracket.material.color.setHex(headColor);
      const width=(visibleCells+2.3)*pitch;
      const distance=Math.max(8,width/(2*Math.tan(THREE.MathUtils.degToRad(camera.fov/2))*camera.aspect))*zoom;
      camera.position.set(Math.sin(yaw)*Math.cos(elevation)*distance,Math.sin(elevation)*distance,Math.cos(yaw)*Math.cos(elevation)*distance);
      camera.lookAt(0,.05,0);renderer.render(scene,camera);
    };
    $('scene-message').hidden=true;
    window.__turingSceneReady=true;
    window.addEventListener('pagehide',()=>{observer.disconnect();renderer.dispose();},{once:true});
  } catch {
    renderer=null;
  }
}
if (!renderer) {
  $('scene-message').hidden=false;
  $('scene-message').textContent='No se pudo iniciar WebGL. Podés recorrer los estados con los controles y consultar la traza textual.';
}

rebuildTape(0);
sync();
updateHud();
window.__turingSceneInstance=crypto.randomUUID();
const dataNode=parent.document.getElementById('turing_scene_state');
const dataObserver=new MutationObserver(sync);
if(dataNode)dataObserver.observe(dataNode,{childList:true,subtree:true,attributes:true});
const visibilityObserver=new IntersectionObserver(entries=>inView=entries[0].isIntersecting);
visibilityObserver.observe(lab);
let last=0,lastRender=0;
function animate(time) {
  if(disposed)return;
  requestAnimationFrame(animate);
  if(time-lastRender<32)return;
  lastRender=time;
  const dt=Math.min((time-last)/1000,.05)||.016;last=time;
  if(!inView||document.hidden)return;
  if(motion&&!motion.paused) {
    motion.elapsed+=dt*1000;
    const progress=Math.min(1,motion.elapsed/(650/speed()));
    const move=Math.max(0,(progress-.35)/.65), smooth=move*move*(3-2*move);
    animatedHead=motion.from+(motion.to-motion.from)*smooth;
    if(progress>=1)finishTransition();
  } else if(playing&&!motion) {
    rest-=dt*1000;
    if(rest<=0)startTransition();
  }
  renderScene(dt,time);
}
requestAnimationFrame(animate);
window.addEventListener('pagehide',()=>{disposed=true;dataObserver.disconnect();visibilityObserver.disconnect();},{once:true});
