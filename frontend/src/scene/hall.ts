// The place behind every page: a long hall of dark metal. Light runs through its frames, dust hangs in the air, the floor is wet.
// The camera follows the pointer a little and walks on when the page is scrolled. One flat drawing in WebGL without a library:
// every ray is solved by hand (it always meets one of four walls), so it costs little. It is drawn small and enlarged.
const VERTEX = "attribute vec2 a;void main(){gl_Position=vec4(a,0.,1.);}";
const FRAGMENT = `precision highp float;
uniform vec2 size,look;uniform float time,walk,dim,side;
const vec2 ROOM=vec2(2.7,1.45);
const vec3 HOT=vec3(1.,.36,.12),ICE=vec3(.36,.76,1.);
float hash(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
// where the ray meets the wall: x,y,z of the place and how far it is; flat=1 on floor and ceiling
vec4 meet(vec3 o,vec3 d,out float flat_){
  vec2 t=(sign(d.xy)*ROOM-o.xy)/d.xy;flat_=step(t.y,t.x);float k=min(t.x,t.y);return vec4(o+d*k,k);}
// the light that a place on the wall gives or gets
vec3 glow(vec3 p,float flat_,float far){
  const float GAP=3.2;
  float z=p.z+walk,cell=floor(z/GAP),near=abs(fract(z/GAP)-.5)*GAP;             // to the nearest frame
  float kind=hash(vec2(cell,7.)),wave=exp(-9.*pow(fract(cell*.071-time*.11)-.5,2.)*4.);
  vec3 tint=kind>.68?HOT:ICE;
  float power=(.16+1.5*wave)*(.75+.25*sin(time*1.3+cell*2.1));
  float soft=.0016*far*far;
  vec3 c=tint*power*(smoothstep(.05+soft+.02*far,.0,near)*1.5+.09/(.12+near*near*5.));
  // plates and their seams
  float across=flat_>.5?p.x:p.y;vec2 plate=vec2(z/.8,across/.72);vec2 e=abs(fract(plate)-.5);
  float seam=smoothstep(.47,.5,max(e.x,e.y)),tone=hash(floor(plate));
  c+=vec3(.030,.043,.054)*(.45+.8*tone)*(1.-.75*seam);
  c*=.55+.45*tone+seam*-.2;
  // two long lines of light in the upper corners
  float corner=length(vec2(abs(p.x)-ROOM.x,p.y-ROOM.y));
  c+=ICE*.028/(.03+corner*corner*9.)*(.5+.5*wave);
  return c;}
void main(){
  vec2 uv=(gl_FragCoord.xy-.5*size)/size.y;uv.x-=side*size.x/size.y;
  vec3 o=vec3(look.x*.55,look.y*.3-.1,0.),d=normalize(vec3(uv.x-look.x*.10,uv.y-look.y*.07,.78));
  float f;vec4 hit=meet(o,d,f);float fog=exp(-hit.w*.085);
  vec3 c=glow(hit.xyz,f,hit.w);
  if(f>.5&&hit.y<0.){                                                        // wet floor: the ray goes on, mirrored
    float g,rough=hash(floor(vec2(hit.x*3.,(hit.z+walk)*1.2)));vec3 r=vec3(d.x,-d.y,d.z);r.x+=(rough-.5)*.012;
    vec4 b=meet(hit.xyz+vec3(0.,.001,0.),r,g);
    c=c*.55+glow(b.xyz,g,hit.w+b.w)*(.25+.55*pow(1.-abs(d.y),3.))*exp(-b.w*.05);}
  c*=fog;
  c+=mix(ICE,HOT,.22+.2*sin(time*.21))*.17*exp(-dot(uv,uv)*7.);               // the far end glows
  for(int i=0;i<3;i++){                                                      // dust in three depths
    float n=float(i),s=7.+n*6.;vec2 q=uv*s+look*(2.6-n*.8)+vec2(n*3.1,-time*(.10+.05*n)+walk*.12*uv.y);vec2 id=floor(q);
    vec2 at=vec2(hash(id),hash(id+9.))*.7+.15;float m=length(fract(q)-at),lit=hash(id+31.);
    c+=(lit>.7?HOT:vec3(.7,.88,1.))*smoothstep(.055,.0,m)*step(.55,lit)*(.30+.30*sin(time*(.7+lit)+lit*40.));}
  c=c/(1.+c*.55);c*=dim;
  c+=vec3(.043,.059,.075);
  c+=(hash(gl_FragCoord.xy+fract(time)*61.)-.5)/160.;
  gl_FragColor=vec4(c,1.);}`;

export interface Hall { run(on: boolean): void; still(): void }

/** Null when the browser cannot draw it; the painted background stays then. */
export function createHall(canvas: HTMLCanvasElement, rtl: () => boolean): Hall | null {
  const gl = canvas.getContext("webgl", { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: "low-power", failIfMajorPerformanceCaveat: true });
  if (!gl) return null;
  const program = gl.createProgram();
  for (const [kind, code] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, FRAGMENT]] as const) {
    const shader = gl.createShader(kind)!;
    gl.shaderSource(shader, code);
    gl.compileShader(shader);
    gl.attachShader(program, shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return null;
  gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const corner = gl.getAttribLocation(program, "a");
  gl.enableVertexAttribArray(corner);
  gl.vertexAttribPointer(corner, 2, gl.FLOAT, false, 0, 0);
  const at = (name: string): WebGLUniformLocation | null => gl.getUniformLocation(program, name);
  const [size, look, time, walk, dim, side] = ["size", "look", "time", "walk", "dim", "side"].map(at) as [WebGLUniformLocation, WebGLUniformLocation, WebGLUniformLocation, WebGLUniformLocation, WebGLUniformLocation, WebGLUniformLocation];

  let detail = 0.6, on = false, id = 0, last = 0, clock = 20, slow = 0, x = 0, y = 0, toX = 0, toY = 0, step = scrollY, lean = rtl() ? -1 : 1, lost = false;
  function resize(): void {
    const scale = Math.min(detail, 1100 / innerWidth);
    canvas.width = Math.max(2, Math.round(innerWidth * scale));
    canvas.height = Math.max(2, Math.round(innerHeight * scale));
    gl!.viewport(0, 0, canvas.width, canvas.height);
  }
  function draw(): void {
    if (lost) return;
    gl!.uniform2f(size, canvas.width, canvas.height);
    gl!.uniform2f(look, x, y);
    gl!.uniform1f(time, clock);
    gl!.uniform1f(walk, clock * 0.32 + step * 0.006);
    gl!.uniform1f(dim, 1 - 0.5 * Math.min(1, step / innerHeight));          // calmer behind the lists further down
    gl!.uniform1f(side, innerWidth > 900 ? lean * 0.17 : 0);                 // away from the title
    gl!.drawArrays(gl!.TRIANGLES, 0, 3);
  }
  function loop(now: number): void {
    id = requestAnimationFrame(loop);
    const took = now - last;
    if (took < 30) return;                                                   // about 30 pictures a second are enough for a background
    last = now;
    if (took < 250) {
      clock += took / 1000;
      slow = took > 52 ? slow + 1 : Math.max(0, slow - 1);
      if (slow > 30) { slow = 0; if (detail > 0.35) { detail -= 0.2; resize(); } else { stop(); return; } }      // too heavy here: smaller, then a still picture
    }
    x += (toX - x) * 0.06; y += (toY - y) * 0.06; step += (scrollY - step) * 0.12; lean += ((rtl() ? -1 : 1) - lean) * 0.08;
    draw();
  }
  const stop = (): void => { on = false; cancelAnimationFrame(id); };
  addEventListener("resize", () => { resize(); if (!on) draw(); });
  addEventListener("pointermove", (event) => { if (event.pointerType === "mouse") { toX = event.clientX / innerWidth * 2 - 1; toY = 1 - event.clientY / innerHeight * 2; } }, { passive: true });
  canvas.addEventListener("webglcontextlost", () => { lost = true; stop(); canvas.classList.remove("is-on"); });
  resize();
  draw();
  return {
    run(go) { if (go === on || lost) return; if (go) { on = true; last = performance.now(); id = requestAnimationFrame(loop); } else stop(); },
    still() { stop(); lean = rtl() ? -1 : 1; draw(); },
  };
}
