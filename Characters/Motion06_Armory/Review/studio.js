/* 角色本地试装。四骨蒙皮、三组身体遮挡、端点挂接、形态键与定向投影。 */
'use strict'
const VS = `#version 300 es
precision highp float;
layout(location=0)in vec3 rest;
layout(location=1)in vec3 normal;
layout(location=2)in vec2 uv;
layout(location=3)in vec4 tint;
layout(location=4)in vec4 bone;
layout(location=5)in vec4 weight;
layout(location=6)in vec4 param;
layout(location=7)in vec3 d0;
layout(location=8)in vec3 d1;
layout(location=9)in vec3 d2;
layout(location=10)in vec3 d3;
uniform vec4 joints[52];
uniform vec4 factors;
uniform mat4 proj;
out vec3 P;
out vec3 N;
out vec4 mat;
out vec2 mapUV;
out vec2 gloss;
vec3 qRotate(vec4 q,vec3 p){return p+2.*cross(q.xyz,cross(q.xyz,p)+p*q.w);}
vec3 translation(vec4 q,vec4 d){return 2.*(q.w*d.xyz-d.w*q.xyz+cross(q.xyz,d.xyz));}
void main(){
 vec3 p=rest+d0*factors.x+d1*factors.y+d2*factors.z+d3*factors.w;
 vec4 weights=weight/max(.00001,dot(weight,vec4(1.)));
 vec4 qr=vec4(0.),qd=vec4(0.),anchor=joints[2*int(bone.x)];
 P=vec3(0.);N=vec3(0.);
 for(int i=0;i<4;i++){
  if(weights[i]<=0.)continue;
  int j=2*int(bone[i]);
  vec4 r=joints[j],d=joints[j+1];
  if(param.y>.5){
   float s=(dot(anchor,r)<0.?-1.:1.)*weights[i];
   qr+=s*r;qd+=s*d;
  }else{
   P+=weights[i]*(qRotate(r,p)+translation(r,d));
   N+=weights[i]*qRotate(r,normal);
  }
 }
 if(param.y>.5){
  float f=1./max(length(qr),.00001);
  qr*=f;qd*=f;
  P=qRotate(qr,p)+translation(qr,qd);
  N=qRotate(qr,normal);
 }
 if(param.z>.5){
   float g=max(0.,.025-P.z);
   P.y-=g*.58;P.z+=max(.003-P.z,.972*g);
 }
 gl_Position=proj*vec4(P,1.);
 mat=tint;gloss=param.xw;mapUV=vec2(uv.x,1.-uv.y);
}`
// 地面和人物使用同一深度贴图。
const LIGHT = `
uniform sampler2D shadow;
uniform mat4 sunlight;
uniform vec3 eye;
float visibility(vec3 p,float bias){
 vec3 tex=(sunlight*vec4(p,1.)).xyz*.5+.5;
 if(any(lessThan(tex,vec3(0.)))||any(greaterThan(tex,vec3(1.))))return 1.;
 float v=0.;
 for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){
  vec2 tap=tex.xy+vec2(float(x),float(y))*.00086;
  v+=smoothstep(tex.z-bias-.0009,tex.z-bias+.0009,texture(shadow,tap).r);
 }
 return v/9.;
}
`
const FS=`#version 300 es
precision highp float;
in vec3 N;
in vec3 P;
in vec4 mat;
in vec2 gloss;
in vec2 mapUV;
out vec4 pixel;
uniform sampler2D albedo;
uniform int mapped;
`+LIGHT+`
vec3 fresnel(vec3 f,float v){return f+(1.-f)*pow(1.-clamp(v,0.,1.),5.);}
vec3 illuminate(vec3 p,vec3 n,vec3 v,vec3 l,vec3 light,vec3 col,float m,float r){
 vec3 h=normalize(l+v);
 float nv=max(.05,dot(n,v)),nl=max(0.,dot(n,l)),nh=max(0.,dot(n,h));
 float a=max(.002,r*r*r*r),s=1.+nh*nh*(a-1.);
 float D=a/(3.14159*s*s);
 float k=(r+1.)*(r+1.)/8.;
 float G=nl*nv/((nl*(1.-k)+k)*(nv*(1.-k)+k));
 vec3 f=fresnel(mix(vec3(.041),col,m),dot(h,v));
 return light*(col*(1.-m)*nl+min(vec3(1.4),D*G*f/(4.*nv)));
}
void main(){
 vec3 v=normalize(eye),n=normalize(N);if(dot(n,v)<0.)n=-n;
 vec3 col=pow(mapped==1?texture(albedo,mapUV).rgb:mat.rgb,vec3(2.2));
 float m=mat.a,r=clamp(gloss.x,.2,.91);
 vec3 L=normalize(vec3(2.7,3.7,5.5));
 float sh=visibility(P+n*.004,.0008);
 vec3 env=mix(vec3(.12,.118,.136),vec3(.49,.58,.77),.5+.5*n.z);
 vec3 color=col*env*(1.-m*.44);
 color+=illuminate(P,n,v,L,vec3(1.33,1.14,.94)*(.16+.84*sh),col,m,r);
 color+=illuminate(P,n,v,normalize(vec3(-4.,-3.,5.)),vec3(.62,.87,1.33),col,m,r);
 color+=illuminate(P,n,v,normalize(vec3(-1.,4.,1.6)),vec3(.21,.26,.39),col,m,r);
 vec3 R=reflect(-v,n);
 float sky=.08+.86*smoothstep(.0,.92,R.z);
 float strip=pow(max(0.,dot(R,normalize(vec3(-.44,.85,.63)))),8.);
 color+=mix(vec3(.022),col,m)*((sky+strip*.88)*vec3(.87,.93,1.05));
 color+=vec3(.36,.48,.62)*pow(1.-max(0.,dot(n,v)),3.)*(.18+.82*m);
 color+=gloss.y*col*2.;
 color*=.82+.18*smoothstep(0.,.12,P.z);
 color=color*(1.+color*.105)/(1.+color*.74);
 pixel=vec4(pow(max(vec3(0.),color),vec3(.454545)),1.);
}`
const GROUND=`#version 300 es
precision highp float;
out vec2 xy;
void main(){
 xy=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.);
 gl_Position=vec4(xy,0.,1.);
}`
const FLOOR=`#version 300 es
precision highp float;
out vec4 pixel;
in vec2 xy;
uniform vec3 focus;
uniform vec3 across;
uniform vec3 vertical;
`+LIGHT+`
float ring(float r,float w){
 return 1.-smoothstep(w,w+max(.001,fwidth(r)),abs(r));
}
void main(){
 vec3 p=focus+across*xy.x+vertical*xy.y;
 p-=eye*(p.z/eye.z);
 float radius=length(p.xy);
 float rad=length(p.xy-vec2(0.,.14));
 float sh=visibility(p,.0009);
 float pool=exp(-.138*rad*rad);
 vec3 col=mix(vec3(.055,.092,.137),vec3(.252,.332,.399),pool);
 col+=vec3(.013,.02,.031)*smoothstep(-.6,.8,xy.y);
 float fog=1.-exp(-.024*rad*rad);
 float rim=ring(radius-.963,.0018)*.49+ring(radius-.994,.0012)*.31+ring(radius-2.15,.001)*.41;
 float a=atan(p.y,p.x);
 rim+=smoothstep(.956,.997,cos(48.*a))*.55*smoothstep(.91,.925,radius)*(1.-smoothstep(.958,.966,radius));
 col=mix(col,vec3(.83,.67,.42),min(.86,rim)*(1.-fog));
 col*=.71+.29*sh;
 col*=1.-.33*exp(-dot(p.xy,p.xy)*9.);
 col*=1.-.137*dot(xy,xy);
 pixel=vec4(col,1.);
}`

class Studio {
 constructor(canvas){
  this.canvas=canvas
  const gl=this.gl=canvas.getContext('webgl2',{alpha:false,antialias:true,preserveDrawingBuffer:true})
  if(!gl)throw Error('需要开启浏览器的 WebGL 2 支持')
  this.body=this.program(VS,FS)
  this.depth=this.program(VS,'#version 300 es\nprecision highp float; void main(){}')
  this.floor=this.program(GROUND,FLOOR)
  this.shadow=gl.createTexture()
  gl.bindTexture(gl.TEXTURE_2D,this.shadow)
  gl.texImage2D(gl.TEXTURE_2D,0,gl.DEPTH_COMPONENT24,1536,1536,0,gl.DEPTH_COMPONENT,gl.UNSIGNED_INT,null)
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST)
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST)
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE)
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE)
  this.fb=gl.createFramebuffer()
  gl.bindFramebuffer(gl.FRAMEBUFFER,this.fb)
  gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.TEXTURE_2D,this.shadow,0)
  gl.drawBuffers([gl.NONE]);gl.readBuffer(gl.NONE)
  if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('阴影缓冲未就绪')
  gl.bindFramebuffer(gl.FRAMEBUFFER,null)
  this.key=this.camera(36,50,[0,.25,1],5.7,1).proj
  this.cache=new Map()
 }
 // 分别编译和检查离线着色器。
 program(vs,fs){
  const gl=this.gl,p=gl.createProgram()
  for(const [src,type] of [[vs,gl.VERTEX_SHADER],[fs,gl.FRAGMENT_SHADER]]){
   const sh=gl.createShader(type)
   gl.shaderSource(sh,src);gl.compileShader(sh)
   if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(sh))
   gl.attachShader(p,sh)
  }
  gl.linkProgram(p)
  if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p))
  const uniform={}
  for(const n of ['proj','joints','factors','sunlight','shadow','eye','across','vertical','focus','mapped','albedo'])uniform[n]=gl.getUniformLocation(p,n)
  return {p,...uniform}
 }
 // 压缩的网格按当前装束逐件解码。
 static async unpack(base){
  const blob=new Blob([Uint8Array.from(atob(base),c=>c.charCodeAt(0))])
  return new Response(blob.stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
 }
 async load(item){
  if(!this.cache.has(item))this.cache.set(item,this.prepare(item))
  return this.cache.get(item)
 }
 // 上传合批网格、四骨权重、本色贴图和四通道局部修形。
 async prepare(item){
  const gl=this.gl
  let tex=null
  if(item.tex){
   const img=new Image()
   img.src=item.tex
   await img.decode()
   tex=gl.createTexture()
   gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,tex)
   gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,img)
   gl.generateMipmap(gl.TEXTURE_2D)
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR)
  }
  const batches=[]
  for(const part of item.parts){
   const data=await Studio.unpack(part.data)
   const vbo=gl.createBuffer(),ibo=gl.createBuffer(),vao=gl.createVertexArray()
   gl.bindVertexArray(vao)
   gl.bindBuffer(gl.ARRAY_BUFFER,vbo)
   gl.bufferData(gl.ARRAY_BUFFER,new Uint8Array(data,0,part.n*72),gl.STATIC_DRAW)
   gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,ibo)
   const indices=new Uint32Array(data,part.n*72)
   gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,indices,gl.STATIC_DRAW)
   const F=gl.FLOAT,U=gl.UNSIGNED_BYTE,S=gl.SHORT
   const attrs=[[3,F,false,0],[3,F,false,12],[2,F,false,24],[4,U,true,32],[4,U,false,36],[4,U,true,40],[4,U,true,44],[3,S,true,48],[3,S,true,54],[3,S,true,60],[3,S,true,66]]
   attrs.forEach(([size,type,norm,offset],i)=>{
    gl.enableVertexAttribArray(i)
    gl.vertexAttribPointer(i,size,type,norm,72,offset)
   })
   gl.bindVertexArray(null)
   batches.push({vao,len:indices.length,ch:['skin','right','left','cape','sway'].indexOf(part.channel)})
  }
  return {tex,batches}
 }
 // 建立任意绕人物旋转的正交镜头，保留世界向上。
 camera(a,e,f,h,ratio){
  const x=a*Math.PI/180,z=e*Math.PI/180
  const r=[-Math.cos(x),Math.sin(x),0],v=[-Math.sin(x)*Math.sin(z),-Math.cos(x)*Math.sin(z),Math.cos(z)]
  const d=[Math.sin(x)*Math.cos(z),Math.cos(x)*Math.cos(z),Math.sin(z)]
  const rows=[r.map(k=>k*2/(h*ratio)),v.map(k=>k*2/h),d.map(k=>-k/5)]
  const proj=new Float32Array(16)
  rows.forEach((vec,j)=>vec.forEach((p,i)=>{proj[i*4+j]=p;proj[12+j]-=p*f[i]}))
  proj[15]=1
  return {proj,d,r:r.map(k=>k*h*ratio/2),v:v.map(k=>k*h/2),f}
 }
 // 每帧更新同一个骨架缓冲。更换网格保留帧号和持握变换。
 draw(f,models,view){
  const gl=this.gl,c=this.canvas
  const dpr=Math.min(devicePixelRatio||1,1.55)
  const w=Math.max(1,Math.round(c.clientWidth*dpr)),h=Math.max(1,Math.round(c.clientHeight*dpr))
  if(c.width!==w||c.height!==h){c.width=w;c.height=h}
  const cam=this.camera(view.az,view.el,view.focus,view.height/Math.min(w/h,1),w/h)
  const start=(f-1)*224
  const render=(s,pass)=>{
   gl.useProgram(s.p)
   gl.uniformMatrix4fv(s.proj,false,pass?this.key:cam.proj)
   gl.uniform4fv(s.joints,this.poses.subarray(start,start+208))
   if(!pass)this.light(s,cam)
   for(const model of models){
    if(!pass){
     gl.activeTexture(gl.TEXTURE0)
     gl.bindTexture(gl.TEXTURE_2D,model.tex)
     gl.uniform1i(s.mapped,model.tex?1:0)
     gl.uniform1i(s.albedo,0)
    }
    for(const part of model.batches){
     const a=start+208+part.ch*4
     if(part.ch<0)gl.uniform4f(s.factors,0,0,0,0)
     else if(part.ch===4)gl.uniform4fv(s.factors,this.sway.subarray((f-1)*4,f*4))
     else gl.uniform4fv(s.factors,this.poses.subarray(a,a+4))
     gl.bindVertexArray(part.vao)
     gl.drawElements(gl.TRIANGLES,part.len,gl.UNSIGNED_INT,0)
    }
   }
   gl.bindVertexArray(null)
  }
  gl.enable(gl.DEPTH_TEST)
  gl.bindFramebuffer(gl.FRAMEBUFFER,this.fb)
  gl.viewport(0,0,1536,1536);gl.clear(gl.DEPTH_BUFFER_BIT)
  render(this.depth,true)
  gl.bindFramebuffer(gl.FRAMEBUFFER,null)
  gl.viewport(0,0,w,h);gl.clear(gl.DEPTH_BUFFER_BIT)
  gl.disable(gl.DEPTH_TEST);gl.useProgram(this.floor.p)
  this.light(this.floor,cam)
  gl.uniform3fv(this.floor.focus,cam.f)
  gl.uniform3fv(this.floor.across,cam.r)
  gl.uniform3fv(this.floor.vertical,cam.v)
  gl.drawArrays(gl.TRIANGLES,0,3)
  gl.enable(gl.DEPTH_TEST)
  render(this.body,false)
 }
 // 主光、地面和阴影坐标保持一致。
 light(s,cam){
  const gl=this.gl
  gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,this.shadow)
  gl.uniform1i(s.shadow,1)
  gl.uniformMatrix4fv(s.sunlight,false,this.key)
  gl.uniform3fv(s.eye,cam.d)
 }
}
