// Everything 3D: the item that turns over, the rack of 10,144 recall tags, and the swing tag that carries the answer.
// One canvas is shared by the homepage and the app; mount() moves it between their stages.
import * as T from "./vendor/three.module.min.js";

const C = {ink:"#241038", violet:"#4b1fb8", lilac:"#c9b6f2", petrol:"#12595f", wood:"#d79b5e", woodDark:"#b87a40",
  stop:"#c8102e", check:"#ffb81c", none:"#ffffff", white:"#ffffff"};
const still = matchMedia("(prefers-reduced-motion:reduce)");
const damp = (a,b,k,dt) => still.matches ? b : a+(b-a)*(1-Math.exp(-k*dt));
const clamp = (x,a=0,b=1) => Math.min(b,Math.max(a,x));
const smooth = (x,a,b) => {x=clamp((x-a)/(b-a));return x*x*(3-2*x)};
const mat = (c,r=.62) => new T.MeshStandardMaterial({color:c,roughness:r});

/* ---------- shapes ---------- */
function rr(w,h,r){const s=new T.Shape(),x=-w/2,y=-h/2;r=Math.min(r,w/2,h/2);
  s.moveTo(x+r,y);s.lineTo(x+w-r,y);s.quadraticCurveTo(x+w,y,x+w,y+r);s.lineTo(x+w,y+h-r);s.quadraticCurveTo(x+w,y+h,x+w-r,y+h);
  s.lineTo(x+r,y+h);s.quadraticCurveTo(x,y+h,x,y+h-r);s.lineTo(x,y+r);s.quadraticCurveTo(x,y,x+r,y);return s}
// A soft-edged slab: w by h face, d thick, centred on the origin.
function slab(w,h,d,r,m,hole){const s=rr(w,h,r);if(hole)s.holes.push(hole);const b=Math.min(.03,d/3);
  const g=new T.ExtrudeGeometry(s,{depth:d-2*b,bevelThickness:b,bevelSize:b,bevelOffset:-b,bevelSegments:3,curveSegments:14});
  g.translate(0,0,-(d-2*b)/2);return shade(new T.Mesh(g,m))}
const shade=m=>{m.castShadow=m.receiveShadow=true;return m};
function rod(a,b,r,m,r2=r){const p=new T.Vector3(...a),q=new T.Vector3(...b),v=q.clone().sub(p);
  const o=shade(new T.Mesh(new T.CylinderGeometry(r2,r,v.length(),18),m));o.position.copy(p).addScaledVector(v,.5);
  o.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),v.normalize());return o}
const ball=(x,y,z,r,m,sx=1,sy=1,sz=1)=>{const o=shade(new T.Mesh(new T.SphereGeometry(r,36,26),m));o.position.set(x,y,z);o.scale.set(sx,sy,sz);return o};
const at=(o,x,y,z,rx=0,ry=0,rz=0)=>{o.position.set(x,y,z);o.rotation.set(rx,ry,rz);return o};

/* ---------- printed things ---------- */
function drawLabel(info){
  const c=document.createElement("canvas");c.width=1024;c.height=640;const g=c.getContext("2d");
  g.fillStyle="#fff";g.fillRect(0,0,1024,640);g.strokeStyle=C.ink;g.lineWidth=6;g.strokeRect(26,26,972,588);g.fillStyle=C.ink;
  g.font='700 92px "Barlow Semi Condensed",sans-serif';g.fillText(info.brand||"Brand",64,136,640);
  g.fillRect(64,170,896,5);
  (info.rows||[["Model"],["Serial"],["Made"]]).slice(0,4).forEach(([k,v],i)=>{const y=246+i*78;g.font='500 42px Barlow,sans-serif';g.fillText(k,64,y);
    if(v){g.font='600 52px Barlow,sans-serif';g.fillText(v,330,y,560)}else{g.fillRect(330,y+4,360,4)}});
  let x=64,n=7;while(x<610){n=(n*73+41)%101;const w=3+n%4*3;g.fillRect(x,540,w,48);x+=w+5+n%3*4}
  return c}
const tex=c=>{const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.anisotropy=8;return t};
function labelMesh(w){const g=new T.Group(),p=new T.Mesh(new T.PlaneGeometry(w,w*.625),new T.MeshStandardMaterial({roughness:.8}));
  g.add(p);
  const s=rr(w*1.12,w*.625+w*.12,w*.05);s.holes.push(rr(w*1.05,w*.625+w*.05,w*.03));
  const f=new T.Mesh(new T.ShapeGeometry(s),new T.MeshBasicMaterial({color:C.violet,transparent:true}));f.position.z=.004;g.add(f);
  const bar=c=>{const b=new T.Mesh(new T.PlaneGeometry(w*.02,w*.7),new T.MeshBasicMaterial({color:c,transparent:true}));b.position.z=.01;g.add(b);return b};
  g.userData={print:p,frame:f,bars:[bar(C.violet),bar("#d6336c")],w};return g}

/* ---------- the items ---------- */
const MAKE={
  chair(){const g=new T.Group(),w=mat(C.wood),white=mat("#fbfaff",.4),pad=mat(C.petrol,.85);
    const seat=at(slab(1.36,1.24,.16,.24,white),0,0,0,Math.PI/2);g.add(seat,at(slab(1.12,1,.1,.2,pad),0,.12,.02,Math.PI/2));
    g.add(at(slab(1.36,1.5,.14,.4,white),0,.78,-.62,-.14),at(slab(1.08,1.16,.1,.3,pad),0,.78,-.52,-.14));
    for(const s of[-1,1]){g.add(at(slab(1.05,.5,.1,.2,white),s*.68,.3,-.05,0,Math.PI/2));
      g.add(rod([s*.5,-.04,.48],[s*.86,-1.95,.88],.07,w,.085),rod([s*.5,-.04,-.48],[s*.86,-1.95,-.88],.07,w,.085));
      g.add(rod([s*.7,-1.1,.7],[s*.7,-1.1,-.7],.04,w))}
    g.add(at(slab(1.72,.92,.1,.3,white),0,.6,.66,Math.PI/2));
    const rim=rr(1.72,.92,.3);rim.holes.push(rr(1.54,.74,.22));const rg=new T.ExtrudeGeometry(rim,{depth:.09,bevelEnabled:false,curveSegments:14});
    g.add(at(shade(new T.Mesh(rg,white)),0,.72,.66,Math.PI/2));
    g.add(at(slab(1.3,.34,.09,.1,w),0,-.98,.74,Math.PI/2-.12));
    const l=at(labelMesh(.94),0,-.085,0,Math.PI/2);g.add(l);return{g,l,floor:-1.95,size:.92,turn:-.55,dy:.35}},
  crib(){const g=new T.Group(),w=mat(C.wood),white=mat("#fbfaff",.4),pad=mat("#e7dcff",.9);
    for(const x of[-1.15,1.15])for(const z of[-.62,.62])g.add(rod([x,-1.25,z],[x,1,z],.075,w),ball(x,1.03,z,.1,w));
    for(const z of[-.62,.62]){g.add(rod([-1.15,.86,z],[1.15,.86,z],.06,w),rod([-1.15,-.62,z],[1.15,-.62,z],.05,w));
      for(let i=1;i<10;i++){const x=-1.15+i*.23;g.add(rod([x,-.62,z],[x,.86,z],.027,white))}}
    for(const x of[-1.15,1.15]){g.add(at(slab(1.12,.5,.07,.08,w),x,.66,0,0,Math.PI/2),rod([x,-.62,-.62],[x,-.62,.62],.05,w));
      for(let i=1;i<5;i++)g.add(rod([x,-.62,-.62+i*.248],[x,.5,-.62+i*.248],.027,white))}
    g.add(at(slab(2.16,1.12,.07,.05,w),0,-.5,0,Math.PI/2),at(slab(2.14,1.1,.24,.12,pad),0,-.32,0,Math.PI/2));
    const l=at(labelMesh(.8),0,-.545,0,Math.PI/2);g.add(l);return{g,l,floor:-1.25,size:1.05,turn:-.5,dy:.1}},
  toy(){const g=new T.Group(),b=mat("#a9693f",.95),f=mat("#edc79a",.95),k=mat(C.ink,.35);
    g.add(ball(0,-.55,0,.78,b,1,1.08,.9),ball(0,-.55,.3,.56,f,1,1.08,.8),ball(0,.62,.04,.66,b,1.06,.96,.95));
    for(const s of[-1,1])g.add(ball(s*.7,.72,-.02,.27,b,.7,1,.6),ball(s*.72,.72,.08,.18,f,.7,1,.6),ball(s*.8,-.35,.2,.27,b,.8,1.55,.85),
      ball(s*.52,-1.22,.45,.34,b,.9,.85,1.45),ball(s*.52,-1.2,.9,.22,f,.95,.95,.35),ball(s*.22,.78,.6,.065,k));
    g.add(ball(0,.52,.42,.38,f,1.1,.75,.8),ball(0,.62,.72,.09,k,1.3,.8,.7));
    const l=at(labelMesh(.72),.84,-.82,-.42,0,2.1);
    const strip=at(slab(.8,.52,.02,.03,mat("#fff",.9)),0,0,-.014);l.add(strip);g.add(l);return{g,l,floor:-1.5,size:1.08,turn:-.35,dy:.05,near:.2}},
  clothes(){const g=new T.Group(),s=new T.Shape(),m=mat("#d2577d",.95),in_=mat("#b94468",.95);
    s.moveTo(-.38,1.2);s.bezierCurveTo(-.25,.86,.25,.86,.38,1.2);s.lineTo(.78,1.08);s.lineTo(1.55,.42);s.lineTo(1.16,-.02);s.lineTo(.82,.24);
    s.bezierCurveTo(.76,-.4,.8,-1,.88,-1.4);s.bezierCurveTo(.4,-1.52,-.4,-1.52,-.88,-1.4);s.bezierCurveTo(-.8,-1,-.76,-.4,-.82,.24);
    s.lineTo(-1.16,-.02);s.lineTo(-1.55,.42);s.lineTo(-.78,1.08);s.closePath();
    const ge=new T.ExtrudeGeometry(s,{depth:.12,bevelThickness:.1,bevelSize:.07,bevelSegments:5,curveSegments:16});ge.translate(0,0,-.06);
    g.add(shade(new T.Mesh(ge,m)));
    const n=new T.Shape();n.moveTo(-.4,1.2);n.bezierCurveTo(-.2,1.36,.2,1.36,.4,1.2);n.bezierCurveTo(.25,.84,-.25,.84,-.4,1.2);
    const ng=new T.ExtrudeGeometry(n,{depth:.04,bevelEnabled:false,curveSegments:16});g.add(at(shade(new T.Mesh(ng,in_)),0,0,-.13));
    const h=new T.Mesh(new T.TorusGeometry(.17,.026,10,28,Math.PI*1.35),mat("#8c8896",.3));h.material.metalness=.6;g.add(at(h,0,1.6,-.04,0,0,-Math.PI/2),rod([0,1.44,-.04],[0,1.28,-.04],.026,h.material));
    const l=at(labelMesh(.4),0,1.17,-.075);l.scale.setScalar(.8);g.add(l);return{g,l,floor:-1.62,size:1.08,turn:-.35,dy:-.05,near:1.3}},
  appliance(){const g=new T.Group(),b=mat("#fbfaff",.35),d=mat(C.ink,.5),a=mat(C.petrol,.5);
    g.add(slab(1.7,2.1,.95,.26,b),at(slab(1.36,1.28,.06,.12,d),0,-.24,.47));
    for(let i=0;i<8;i++)g.add(at(slab(1.24,.05,.07,.02,mat("#8b7ba8",.4)),0,.24-i*.137,.51));
    for(const s of[-1,1]){const k=rod([s*.36,.72,.46],[s*.36,.72,.62],.17,a);g.add(k,at(slab(.05,.2,.03,.01,b),s*.36,.76,.63));g.add(at(slab(.2,.7,.16,.05,d),s*.6,-1.12,0,0,Math.PI/2,Math.PI/2))}
    g.add(rod([-.4,1.05,0],[-.4,1.28,0],.05,d),rod([.4,1.05,0],[.4,1.28,0],.05,d),rod([-.45,1.28,0],[.45,1.28,0],.06,d));
    const l=at(labelMesh(.92),0,.1,-.482,0,Math.PI);g.add(l);return{g,l,floor:-1.2,size:1.12,turn:-.55,dy:.02}},
};

/* ---------- swing tag ---------- */
const TW=1.9,TH=2.7,TD=.05;
function tagShape(){const s=new T.Shape(),w=TW/2,k=.5;s.moveTo(-w,-TH);s.lineTo(w,-TH);s.lineTo(w,-k);s.lineTo(w-k,0);s.lineTo(-w+k,0);s.lineTo(-w,-k);s.closePath();
  const h=new T.Path();h.absarc(0,-.32,.13,0,Math.PI*2,true);s.holes.push(h);return s}
function drawTag(kind,front,t){const W=760,H=1080,c=document.createElement("canvas");c.width=W;c.height=H;const g=c.getContext("2d");
  const ink=kind==="stop"?"#fff":C.ink;g.fillStyle=C[kind];g.fillRect(0,0,W,H);g.fillStyle=g.strokeStyle=ink;
  g.lineWidth=5;g.beginPath();g.arc(W/2,128,74,0,7);g.stroke();g.textAlign="center";
  const wrap=(s,max)=>{const out=[];let l="";for(const w of String(s||"").split(" ")){if(l&&g.measureText(l+" "+w).width>max){out.push(l);l=w}else l=l?l+" "+w:w}if(l)out.push(l);return out};
  if(front){const words=t.words||[],px=Math.min(212,...words.map(w=>{g.font='700 212px "Barlow Semi Condensed",sans-serif';return 212*620/g.measureText(w).width}));
    g.font=`700 ${px}px "Barlow Semi Condensed",sans-serif`;words.forEach((w,i)=>g.fillText(w,W/2,330+px*.55+i*px*.92));
    g.fillRect(70,890,W-140,5);g.font='600 50px Barlow,sans-serif';wrap(t.item,620).slice(0,2).forEach((l,i)=>g.fillText(l,W/2,956+i*58))}
  else{g.font='600 58px Barlow,sans-serif';wrap(t.back||"",600).slice(0,9).forEach((l,i)=>g.fillText(l,W/2,360+i*74))}
  return c}

export function createScene(){
  const canvas=document.createElement("canvas");canvas.className="gl";canvas.setAttribute("aria-hidden","true");
  let R;try{R=new T.WebGLRenderer({canvas,antialias:true,alpha:true})}catch{return null}
  R.setPixelRatio(Math.min(devicePixelRatio||1,innerWidth<700?2:1.75));R.shadowMap.enabled=true;R.shadowMap.type=T.PCFSoftShadowMap;
  const S=new T.Scene(),cam=new T.PerspectiveCamera(30,1,.1,60);
  S.add(new T.HemisphereLight("#ffffff","#b9a2ee",1.75));
  const key=new T.DirectionalLight("#fff6ea",2.5);key.position.set(-3.5,6,6);key.castShadow=true;key.shadow.mapSize.set(1024,1024);
  Object.assign(key.shadow.camera,{left:-4,right:4,top:4,bottom:-4,near:1,far:18});key.shadow.bias=-.0006;key.shadow.normalBias=.03;S.add(key);
  const rim=new T.DirectionalLight("#cdb4ff",1.1);rim.position.set(5,2,-4);S.add(rim);

  // item
  const itemRoot=new T.Group();S.add(itemRoot);const cache={};let cur=null,curKey="",popped=1;
  const floor=new T.Mesh(new T.PlaneGeometry(30,30),new T.ShadowMaterial({color:C.ink,opacity:.24}));floor.rotation.x=-Math.PI/2;floor.receiveShadow=true;S.add(floor);
  function setItem(k,info){if(!MAKE[k])k="appliance";
    if(k!==curKey){if(cur)itemRoot.remove(cur.g);cur=cache[k]||=MAKE[k]();curKey=k;itemRoot.add(cur.g);popped=still.matches?1:.72}
    const m=cur.l.userData.print.material;m.map?.dispose();m.map=tex(drawLabel(info||{rows:[["Model"],["Serial"],["Made"]]}));m.needsUpdate=true}

  // rack: 16 rails of 634 tags = 10,144, one for every recall
  const base=new T.ShapeGeometry((()=>{const s=new T.Shape();s.moveTo(-.075,-.21);s.lineTo(.075,-.21);s.lineTo(.075,-.04);s.lineTo(.035,0);s.lineTo(-.035,0);s.lineTo(-.075,-.04);s.closePath();return s})());
  const ig=new T.InstancedBufferGeometry();ig.index=base.index;ig.attributes.position=base.attributes.position;
  // each rail carries four rings of 158 or 159 tags
  const N=16*634,a=new Float32Array(N*4);{let i=0;for(let row=0;row<16;row++)for(let ring=0;ring<4;ring++){const n=158+ring%2;for(let j=0;j<n;j++,i++)a.set([(j+Math.random()*.5+ring*.3)/n*Math.PI*2,row,Math.random(),ring],i*4)}}
  ig.setAttribute("a",new T.InstancedBufferAttribute(a,4));ig.instanceCount=N;
  const rackMat=new T.ShaderMaterial({side:T.DoubleSide,uniforms:{t:{value:0},drop:{value:0},vis:{value:0}},
    vertexShader:`attribute vec4 a;uniform float t,drop,vis;varying vec3 c;varying float l;
    void main(){float seed=a.z,row=a.y,dir=mod(row,2.)*2.-1.,ang=a.x+t*dir*.16;
      float R=2.45-a.w*.3;float yaw=1.5708-ang+.55+.3*sin(seed*40.+t*1.5);
      float d=clamp((drop*1.5-seed*.5),0.,1.);d=d*d;
      vec3 p=position*1.18;float sw=.12*sin(t*2.+seed*30.)+d*6.*(seed-.5);
      p=vec3(p.x,p.y*cos(sw),p.y*sin(sw));
      float cy=cos(yaw),sy=sin(yaw);vec3 q=vec3(p.x*cy+p.z*sy,p.y,-p.x*sy+p.z*cy);
      vec3 n=normalize(vec3(sy,0.15,cy));
      q+=vec3(cos(ang)*R,(row-7.5)*.285+.1,sin(ang)*R);q.xz*=1.+d*.7;q.y-=d*8.;q*=vis;
      float k=fract(seed*7.13);c=k<.42?vec3(1.):k<.68?vec3(.60,.46,.93):k<.84?vec3(.07,.35,.37):k<.95?vec3(.95,.55,.72):vec3(.14,.06,.22);
      vec4 w=modelViewMatrix*vec4(q,1.);l=.62+.38*abs(dot(normalize(normalMatrix*n),normalize(vec3(-.4,.4,.8))));l*=mix(.72,1.,smoothstep(-2.2,1.6,sin(ang)*R));
      gl_Position=projectionMatrix*w;}`,
    fragmentShader:`varying vec3 c;varying float l;void main(){gl_FragColor=vec4(c*l,1.);}`});
  const rack=new T.Mesh(ig,rackMat);rack.frustumCulled=false;rack.rotation.x=.2;S.add(rack);
  const rails=new T.Group();rails.rotation.x=.2;S.add(rails);for(let r=0;r<16;r++){const m=new T.Mesh(new T.TorusGeometry(2.45,.012,6,90),new T.MeshBasicMaterial({color:C.ink,transparent:true}));m.rotation.x=Math.PI/2;m.position.y=(r-7.5)*.285+.1;rails.add(m)}

  // tag
  const tagPivot=new T.Group(),tagBody=new T.Group();S.add(tagPivot);tagPivot.add(tagBody);
  const eg=new T.ExtrudeGeometry(tagShape(),{depth:TD,bevelEnabled:false,curveSegments:24});eg.translate(0,0,-TD/2);
  const edge=mat("#fff",.8);tagBody.add(shade(new T.Mesh(eg,edge)));
  const face=z=>{const g=new T.ShapeGeometry(tagShape(),24),p=g.attributes.position,u=g.attributes.uv;for(let i=0;i<p.count;i++)u.setXY(i,(p.getX(i)+TW/2)/TW,(p.getY(i)+TH)/TH);
    const m=new T.Mesh(g,new T.MeshStandardMaterial({roughness:.85}));m.position.z=z;if(z<0)m.rotation.y=Math.PI;m.receiveShadow=true;tagBody.add(m);return m};
  const front=face(TD/2+.002),back=face(-TD/2-.002);
  const string=new T.Mesh(new T.TubeGeometry(new T.CatmullRomCurve3([new T.Vector3(0,3.4,0),new T.Vector3(-.03,.5,0),new T.Vector3(-.09,-.2,.05),new T.Vector3(0,-.32,.0),new T.Vector3(.09,-.2,-.05),new T.Vector3(.04,.5,0),new T.Vector3(.02,3.4,0)]),60,.014,6),mat(C.ink));tagPivot.add(string);
  let tagKind="";
  function setTag(kind,info){tagKind=kind;for(const[m,f]of[[front,true],[back,false]]){m.material.map?.dispose();m.material.map=tex(drawTag(kind,f,info));m.material.needsUpdate=true}edge.color.set(C[kind]);edge.color.multiplyScalar(.85)}

  // state: targets the page sets, and the eased values that chase them
  const to={item:1,focus:0,rack:0,drop:0,tag:0,scan:0,zoom:0,speed:1},now={...to,item:0},swing={a:0,v:0};
  let yaw=0,yv=0,tagYaw=0,tyv=0,tagGoal=0,clock=0,el=null,W=1,H=1,seen=true,drag=null,mx=0,my=0;
  const q1=new T.Quaternion,q2=new T.Quaternion,qt=new T.Quaternion,e=new T.Euler,v=new T.Vector3,lp=new T.Vector3;

  const ro=new ResizeObserver(size);const io=new IntersectionObserver(x=>{seen=x.at(-1).isIntersecting});
  function size(){if(!el)return;W=el.clientWidth||1;H=el.clientHeight||1;R.setSize(W,H,false);const A=W/H;cam.aspect=A;
    cam.position.set(0,.0,A<.95?8.3/Math.max(A,.45)*.95:8.3);
    // On a wide homepage the canvas fills the band and the subject sits right of the text.
    const s=innerWidth>820?+el.dataset.shift||0:0;s?cam.setViewOffset(W,H,-W*s,0,W,H):cam.clearViewOffset();cam.updateProjectionMatrix();
    const ink=getComputedStyle(el).color;string.material.color.set(ink);rails.children.forEach(m=>m.material.color.set(ink))}
  function mount(x){if(el===x)return;if(el){ro.unobserve(el);io.unobserve(el)}el=x;x.prepend(canvas);ro.observe(x);io.observe(x);seen=true;size();draw(0)}

  canvas.addEventListener("pointerdown",ev=>{drag={x:ev.clientX,moved:0};canvas.setPointerCapture(ev.pointerId)});
  canvas.addEventListener("pointermove",ev=>{const b=canvas.getBoundingClientRect();if(ev.pointerType==="mouse"){mx=(ev.clientX-b.left)/b.width-.5;my=(ev.clientY-b.top)/b.height-.5}
    if(!drag)return;const d=ev.clientX-drag.x;drag.x=ev.clientX;drag.moved+=Math.abs(d);if(now.tag>.5){tagYaw+=d*.012;swing.v+=d*.004}else{yaw+=d*.01;yv=d*.5}});
  const up=()=>{if(!drag)return;if(now.tag>.5)tagGoal=drag.moved<6?tagGoal+Math.PI:Math.round(tagYaw/Math.PI)*Math.PI;drag=null};
  canvas.addEventListener("pointerup",up);canvas.addEventListener("pointercancel",()=>{drag=null});

  function draw(dt){
    clock+=still.matches?0:dt;
    now.item=damp(now.item,to.item,7,dt);now.focus=damp(now.focus,to.focus,4.2,dt);now.rack=damp(now.rack,to.rack,5,dt);now.drop=damp(now.drop,to.drop,3.2,dt);now.scan=damp(now.scan,to.scan,6,dt);now.zoom=damp(now.zoom,to.zoom,3.5,dt);
    const wasTag=now.tag;now.tag=damp(now.tag,to.tag,6,dt);if(wasTag<.04&&to.tag>.5&&now.tag>=.04&&!still.matches){swing.a=.62;swing.v=0;tagYaw=tagGoal-1.5;}
    popped=damp(popped,1,9,dt);

    if(cur){const f=smooth(now.focus,0,1),idle=.16*Math.sin(clock*.55);if(!drag){yaw+=yv*dt;yv*=Math.exp(-3*dt);yaw=damp(yaw,0,f>.3?5:.35,dt)}
      q1.setFromEuler(e.set(.2+my*.12,cur.turn+idle+yaw+mx*.5,0));
      qt.setFromEuler(e.set(-.13+my*.18+.03*Math.sin(clock*.9),yaw+mx*.3+.09*Math.sin(clock*.7),-.035));q2.copy(cur.l.quaternion).invert().premultiply(qt);
      itemRoot.quaternion.copy(q1).slerp(q2,f);
      const s=cur.size*popped*now.item*(1+f*(cur.near??.5)+f*now.zoom*.75);itemRoot.scale.setScalar(Math.max(s,.0001));
      lp.copy(cur.l.position).applyQuaternion(itemRoot.quaternion).multiplyScalar(s);
      v.set(0,cur.dy,0);v.lerp(lp.negate(),f);v.y+=Math.sin(f*Math.PI)*.25;itemRoot.position.copy(v);itemRoot.visible=now.item>.01;
      floor.position.y=cur.dy+cur.floor*cur.size*.99;floor.material.opacity=.24*(1-smooth(f,0,.35))*now.item;floor.visible=floor.material.opacity>.005;
      const u=cur.l.userData;u.frame.material.opacity=smooth(now.focus,.35,.9)*(.65+.35*Math.sin(clock*3));u.frame.visible=now.focus>.3;
      u.bars.forEach((b,i)=>{b.visible=now.scan>.05;b.material.opacity=now.scan*.8;b.position.x=Math.sin(clock*(1.9+i*.35)+i*2.2)*u.w*.48})}

    {const f=now.tag>.5?0:smooth(now.focus,0,1);key.position.set(-3.5+3*f,6-2*f,6+3*f);key.intensity=2.5-.8*f}
    rack.visible=now.rack>.01;rails.visible=rack.visible;rails.scale.setScalar(Math.max(.001,now.rack*.68));rails.children.forEach(m=>{m.material.opacity=1-smooth(now.drop,.05,.5)});rackMat.uniforms.t.value+=still.matches?0:dt*to.speed;rackMat.uniforms.drop.value=now.drop;rackMat.uniforms.vis.value=now.rack*.68;rack.rotation.z=rails.rotation.z=mx*.08;

    if(!still.matches){swing.v+=(-14*Math.sin(swing.a)-1.15*swing.v)*dt;swing.a+=swing.v*dt}else swing.a=0;
    if(!drag){tyv+=((tagGoal-tagYaw)*26-tyv*5.2)*dt;tagYaw=still.matches?tagGoal:tagYaw+tyv*dt}else tyv=0;
    tagPivot.visible=now.tag>.01;tagPivot.position.set(0,1.42+(1-now.tag)*3.2,.4);tagPivot.rotation.set(.05*Math.sin(clock*.8),0,swing.a+.018*Math.sin(clock*1.1));tagBody.rotation.y=tagYaw+mx*.4*Math.cos(tagGoal);
    R.render(S,cam)}
  let last=0;function loop(ms){requestAnimationFrame(loop);const dt=Math.min(.05,(ms-last)/1000);last=ms;if(el&&seen&&!document.hidden)draw(dt)}
  requestAnimationFrame(loop);
  // Tests step the clock themselves.
  return{mount,setItem,setTag,to,now,canvas,resetTag(){tagGoal=Math.round(tagYaw/Math.PI/2)*Math.PI*2},step(n=1,dt=.033){for(let i=0;i<n;i++)draw(dt)},smooth}
}
