// 公用：材质、外墙着色器、几何拼装。landmark 与街区都以「米」为单位
import * as T from 'three';
import {mergeGeometries} from './BufferGeometryUtils.js';
export const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), smooth = (a, b, v) => { v = clamp((v - a) / (b - a), 0, 1); return v * v * (3 - 2 * v); };
export const hash = (x, y) => { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s); };
export const noise = (x, y) => { const i = Math.floor(x), j = Math.floor(y), a = smooth(0, 1, x - i), b = smooth(0, 1, y - j); return (hash(i, j) * (1 - a) + hash(i + 1, j) * a) * (1 - b) + (hash(i, j + 1) * (1 - a) + hash(i + 1, j + 1) * a) * b; };
export const uN = { value: 0 }, uS = { value: 0 }, far = {}, small = Math.min(innerWidth, innerHeight) < 600;
// 外墙类型：0 板楼公寓 1 玻璃幕墙 2 沿街商业楼 3 低层住宅 4 大型商场 5 高层公寓 6 实墙 7 白色百叶(现代百货) 8 横向鳍片(乐天塔) 9 书墙 10 白色格构(Parc1)
export const bld = new T.MeshStandardMaterial({ vertexColors: true, roughness: .8, metalness: 0 });
bld.onBeforeCompile = s => { s.uniforms.uN = uN; s.uniforms.uS = uS;
  s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 aW;attribute vec2 aK;varying vec4 vW;varying vec2 vK;varying float vUp;varying vec2 vP;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvW=aW;vK=aK;vUp=normal.y;vP=aW.xy;');
  s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
  varying vec4 vW;varying vec2 vK;varying float vUp;varying vec2 vP;uniform float uN;uniform float uS;float gWin=0.;float gRough=.85;float gMet=0.;vec3 gEm=vec3(0.);
  float hh(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
  float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hh(i),hh(i+vec2(1,0)),f.x),mix(hh(i+vec2(0,1)),hh(i+vec2(1,1)),f.x),f.y);}
  float bx(float x,float a,float b,float w){return smoothstep(a-w,a+w,x)-smoothstep(b-w,b+w,x);}`)
  .replace('#include <color_fragment>', `#include <color_fragment>
  { int k=int(vK.x+.5);float sd=vK.y,u=vW.x,v=vW.y,L=vW.z,H=vW.w;vec3 c=diffuseColor.rgb;
  if(vUp>.5){ float n=vn(vP*.11+sd*40.)*.6+vn(vP*.45)*.4;vec3 rf=k==3?mix(vec3(.18,.27,.2),vec3(.33,.31,.29),step(.55,sd)):k==9?vec3(.3,.18,.1):mix(mix(vec3(.24,.25,.26),vec3(.4,.39,.37),sd),vec3(.17,.3,.23),step(.72,fract(sd*7.3))*step(float(k),2.5)*step(1.5,float(k)));if(k==6||k==8)rf=c;
    diffuseColor.rgb=mix(rf,vec3(.8,.84,.9),k==9?0.:smoothstep(.72-uS*.7,.98-uS*.6,n)*min(1.,uS*1.6+.0)*.92);if(k!=9)diffuseColor.rgb*=.82+.3*n; }
  else if(k!=6){ float bay=3.6,fl=3.,x0=.1,x1=.9,y0=.26,y1=.84;vec3 gl=vec3(.09,.13,.17);float lit=.4;vec3 lc=vec3(1.,.66,.32);bool blank=false;
    if(k==0){bay=4.2;fl=2.9;x0=.06;x1=.94;y0=.34;y1=.9;blank=L<15.5;lit=.5;}
    else if(k==5){bay=3.4;fl=3.;x0=.08;x1=.92;y0=.2;y1=.92;gl=vec3(.1,.16,.21);lit=.45;}
    else if(k==1){bay=1.6;fl=4.;x0=.05;x1=.95;y0=.22;y1=.97;gl=c*.55;lit=.5;lc=vec3(1.,.8,.55);}
    else if(k==2){bay=3.2;fl=3.7;x0=.14+.1*sd;x1=.86-.08*sd;y0=.3;y1=.8;lit=.5;lc=mix(vec3(1.,.72,.4),vec3(.85,.9,1.),step(.6,sd));}
    else if(k==3){bay=3.4;fl=3.;x0=.3;x1=.72;y0=.36;y1=.78;lit=.36;}
    else if(k==4){bay=9.;fl=7.;x0=.02;x1=.98;y0=.62;y1=.86;lit=.85;}
    else if(k==7){bay=6.;fl=1.5;x0=0.;x1=1.;y0=.0;y1=.42;gl=vec3(.36,.38,.4);lit=.25;lc=vec3(1.,.9,.75);}
    else if(k==8){bay=1.5;fl=4.4;x0=.04;x1=.96;y0=.2;y1=.95;gl=vec3(.2,.3,.38);lit=.55;lc=vec3(1.,.82,.58);}
    else if(k==9){bay=1.1;fl=2.4;x0=.03;x1=.97;y0=.1;y1=.86;lit=1.;}
    else if(k==10){bay=3.;fl=4.;x0=.24;x1=.8;y0=.24;y1=.88;gl=vec3(.12,.19,.26);lit=.5;lc=vec3(1.,.82,.58);}
    vec2 g=vec2(u/bay,v/fl),f=fract(g),id=floor(g),w=fwidth(g);float aa=1.-smoothstep(.35,.95,max(w.x,w.y));
    float cov=(x1-x0)*(y1-y0),win=blank?0.:mix(cov,bx(f.x,x0,x1,w.x*.7)*bx(f.y,y0,y1,w.y*.7),aa);
    if(k!=8&&k!=9&&k!=7)win*=step(v,H-1.2);
    if(blank){float s=bx(u/L,.42,.58,.01)*bx(f.y,.35,.8,w.y);win=mix(.05,s,aa)*.8;c*=mix(vec3(1.),mix(vec3(.72,.76,.8),vec3(.86,.72,.58),step(.5,sd)),bx(u/L,.06,.2,.01));}
    if(k==0||k==5){c*=1.-.2*aa*bx(f.y,0.,.07,w.y);if(sd>.45)c=mix(c,c*vec3(.75,.68,.62),step(H-9.,v));if(!blank)c*=1.-.16*aa*bx(f.x,-.04,.04,w.x);}
    if(k==2||k==3)c*=.93+.12*vn(vec2(u*.9,v*2.2));
    if(k==2&&v<4.2){gl=vec3(.12,.13,.14);win=bx(fract(u/6.),.06,.94,.02)*step(.4,v)*step(v,3.4);lit=.92;}
    if(k==4){float p=max(bx(f.x,-.012,.012,w.x),bx(fract(v/3.5),-.02,.02,w.y*2.));c*=1.-.22*p*aa;if(v<6.){win=.85;gl=vec3(.13,.16,.18);lit=.95;}}
    vec3 books=vec3(0.);if(k==9){float bk=hh(floor(vec2(u*7.,v/2.4*5.))+sd);books=mix(vec3(.55,.12,.08),mix(vec3(.75,.68,.55),vec3(.12,.25,.4),step(.7,bk)),step(.42,bk));books*=.6+.5*hh(floor(vec2(u*7.,v))+3.);gl=mix(vec3(.4,.27,.18),books,aa);}
    float r=hh(id*.137+sd*17.3),rf=hh(vec2(id.y*.71,sd*9.1)),on=k==1||k==8||k==10?step(1.-lit,r*.45+rf*.55):step(1.-lit,r);on=mix(lit*.42,on,aa);
    vec3 sky=mix(gl,gl*1.5+vec3(.02,.04,.06),hh(id+sd));diffuseColor.rgb=mix(c,k==9?gl:sky,win);
    gWin=win;gRough=mix(.85,k==9?.8:.12,win);gMet=(k==1||k==8||k==5||k==10)?win*.55:win*.25;
    gEm=mix(lc*vec3(1.,.82,.62),vec3(.7,.85,1.),step(.86,hh(id+sd*3.))*.7)*win*on*(.45+.75*hh(id*1.7+sd))*uN*(k==9?.0:.62);if(k==9)gEm=gl*win*(.12+uN*1.1);
    diffuseColor.rgb*=mix(.72,1.,smoothstep(0.,9.,v)); } }`)
  .replace('#include <roughnessmap_fragment>', 'float roughnessFactor=gRough;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor=gMet;').replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance+=gEm;'); };
const std = o => new T.MeshStandardMaterial({ vertexColors: true, ...o });
export const M = { solid: std({ roughness: .82 }), metal: std({ roughness: .32, metalness: .65 }), glass: std({ roughness: .06, metalness: .2, transparent: true, opacity: .3, side: T.DoubleSide, depthWrite: false }), glow: std({ roughness: .5 }) };
M.glow.onBeforeCompile = s => { s.uniforms.uN = uN; s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uN;').replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance+=vColor*(.05+uN*2.1);'); };
const C = new T.Color();
export class Kit {
  constructor() { this.b = { p: [], n: [], c: [], w: [], k: [] }; this.by = {}; this.live = []; }
  ext(poly, y0, y1, type, color, seed = .3, holes = [], roof = 1) { const o = this.b; C.set(color); const col = [C.r, C.g, C.b], H = y1 - y0;
    const wall = (r, inn) => { const n = r.length / 2; for (let i = 0; i < n; i++) { let j = (i + 1) % n; if (inn) j = (i + n - 1) % n; const ax = r[i * 2], az = r[i * 2 + 1], bx = r[j * 2], bz = r[j * 2 + 1], dx = bx - ax, dz = bz - az, L = Math.hypot(dx, dz); if (L < .05) continue; const nx = dz / L, nz = -dx / L;
      for (const [x, z, u, t] of [[ax, az, 0, 0], [bx, bz, L, 1], [bx, bz, L, 0], [ax, az, 0, 0], [ax, az, 0, 1], [bx, bz, L, 1]]) { o.p.push(x, t ? y1 : y0, z); o.n.push(nx, 0, nz); o.c.push(...col); o.w.push(u, t ? H : 0, L, H); o.k.push(type, seed); } } };
    wall(poly); holes.forEach(h => wall(h, 1));
    if (roof) { const V = r => Array.from({ length: r.length / 2 }, (_, i) => new T.Vector2(r[i * 2], r[i * 2 + 1])), P = V(poly), hs = holes.map(h => V(h).reverse()), all = [P, ...hs].flat(); for (const f of T.ShapeUtils.triangulateShape(P, hs)) { const [a, b, c] = f.map(i => all[i]), s = (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x); for (const q of s > 0 ? [a, c, b] : [a, b, c]) { o.p.push(q.x, y1, q.y); o.n.push(0, 1, 0); o.c.push(...col); o.w.push(q.x, q.y, 1, 1); o.k.push(type, seed); } } } return this; }
  bbox(w, d, y0, y1, type, color, x = 0, z = 0, ry = 0, seed = .3) { const c = Math.cos(ry), s = Math.sin(ry); return this.ext([[-w / 2, -d / 2], [w / 2, -d / 2], [w / 2, d / 2], [-w / 2, d / 2]].flatMap(([a, b]) => [x + a * c + b * s, z - a * s + b * c]), y0, y1, type, color, seed); }
  put(cat, color, g, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0, sc) { g = g.index ? g.toNonIndexed() : g; g.deleteAttribute('uv'); const m = new T.Matrix4().compose(new T.Vector3(x, y, z), new T.Quaternion().setFromEuler(new T.Euler(rx, ry, rz)), sc ? new T.Vector3(...sc) : new T.Vector3(1, 1, 1)); g.applyMatrix4(m); C.set(color); const n = g.attributes.position.count, a = new Float32Array(n * 3); for (let i = 0; i < n; i++) a.set([C.r, C.g, C.b], i * 3); g.setAttribute('color', new T.BufferAttribute(a, 3)); (this.by[cat] ||= []).push(g); return this; }
  box(cat, c, w, h, d, x = 0, y = 0, z = 0, ry = 0) { return this.put(cat, c, new T.BoxGeometry(w, h, d), x, y + h / 2, z, 0, ry); }
  cyl(cat, c, a, b, h, x = 0, y = 0, z = 0, n = 20) { return this.put(cat, c, new T.CylinderGeometry(a, b, h, n), x, y + h / 2, z); }
  ball(cat, c, r, x, y, z, sc) { return this.put(cat, c, new T.SphereGeometry(r, 22, 14), x, y, z, 0, 0, 0, sc); }
  bar(cat, c, a, b, r, n = 5, r2 = r) { const A = new T.Vector3(...a), B = new T.Vector3(...b), d = B.clone().sub(A), L = d.length(), g = new T.CylinderGeometry(r2, r, L, n); g.applyQuaternion(new T.Quaternion().setFromUnitVectors(new T.Vector3(0, 1, 0), d.normalize())); return this.put(cat, c, g, (A.x + B.x) / 2, (A.y + B.y) / 2, (A.z + B.z) / 2); }
  cap(cat, c, a, b, r) { const A = new T.Vector3(...a), B = new T.Vector3(...b), d = B.clone().sub(A), g = new T.CapsuleGeometry(r, d.length(), 5, 12); g.applyQuaternion(new T.Quaternion().setFromUnitVectors(new T.Vector3(0, 1, 0), d.normalize())); return this.put(cat, c, g, (A.x + B.x) / 2, (A.y + B.y) / 2, (A.z + B.z) / 2); }
  tube(cat, c, pts, r, closed, n = 120) { return this.put(cat, c, new T.TubeGeometry(new T.CatmullRomCurve3(pts.map(p => new T.Vector3(...p)), closed), n, r, 6, closed)); }
  add(o) { this.live.push(o); return o; }
  done() { const g = new T.Group(), b = this.b; if (b.p.length) { const q = new T.BufferGeometry(), A = (n, a, s) => q.setAttribute(n, new T.Float32BufferAttribute(a, s)); A('position', b.p, 3); A('normal', b.n, 3); A('color', b.c, 3); A('aW', b.w, 4); A('aK', b.k, 2); g.add(new T.Mesh(q, bld)); }
    for (const k in this.by) g.add(new T.Mesh(mergeGeometries(this.by[k]), M[k])); g.traverse(o => { if (o.isMesh) { o.castShadow = o.material !== M.glass; o.receiveShadow = true; } }); this.live.forEach(l => g.add(l)); return g; } }
export function sign(text, w, h, fg, bg, font = 700) { const c = document.createElement('canvas'), r = Math.min(8, 1024 / w); c.width = Math.round(w * r * 2); c.height = Math.round(h * r * 2); const x = c.getContext('2d'); x.fillStyle = bg; x.fillRect(0, 0, c.width, c.height); x.fillStyle = fg; const L = text.split('\n'); x.font = `${font} ${c.height / L.length * .7}px "Noto Sans KR","Noto Sans SC","Apple SD Gothic Neo",sans-serif`; x.textAlign = 'center'; x.textBaseline = 'middle'; L.forEach((l, i) => x.fillText(l, c.width / 2, c.height * (i + .5) / L.length, c.width * .94)); const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 4; const m = new T.MeshStandardMaterial({ map: t, emissive: '#fff', emissiveMap: t, emissiveIntensity: .2, roughness: .6 }); signs.push(m); return new T.Mesh(new T.PlaneGeometry(w, h), m); }
export const signs = [], anim = [];
