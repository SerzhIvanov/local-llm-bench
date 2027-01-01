// Шейдеры: небо с морем и маяком, материалы с тенями, стекло с каплями и инеем, объёмный свет, свечение, вывод на экран.
const H = `#version 300 es
precision highp float;precision highp int;precision highp sampler2DShadow;
`;
const NOISE = `
float h1(vec2 p){p=fract(p*vec2(123.34,345.45));p+=dot(p,p+34.345);return fract(p.x*p.y);}
vec2 h2(vec2 p){float n=h1(p);return vec2(n,h1(p+n*17.3+3.1));}
float ns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y);}
float fb(vec2 p){float v=0.,a=.5;for(int i=0;i<5;i++){v+=a*ns(p);p=mat2(1.6,1.2,-1.2,1.6)*p+9.1;a*=.5;}return v;}
float ign(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
`;
export const quadV = H + `out vec2 uv;void main(){vec2 p=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.);uv=p*.5+.5;gl_Position=vec4(p,0.,1.);}`;

// ---- небо
export const skyF = H + `in vec2 uv;out vec4 o;uniform mat4 uIVP;uniform vec3 uEye;uniform float uT,uFlash;uniform vec2 uBolt;` + NOISE + `
vec3 sky(vec3 d){float y=max(d.y,0.);vec2 p=d.xz/(y+.16);float c=fb(p*.9+vec2(uT*.03,uT*.012)),c2=fb(p*2.1-vec2(uT*.05,0.)+c*1.5);
 float k=smoothstep(.25,.85,c*.65+c2*.45);vec3 s=mix(vec3(.007,.013,.024),vec3(.034,.05,.072),k);s+=vec3(.03,.052,.064)*exp(-y*9.);
 vec2 b=vec2(d.x/-d.z,d.y/-d.z)-uBolt;float g=exp(-dot(b*vec2(1.,.8),b*vec2(1.,.8))*9.),w=exp(-dot(b,b)*1.1);
 return s+uFlash*vec3(.62,.74,1.)*(g*(.25+1.9*k*c2)+w*.38*(k*.8+.2));}
void main(){vec4 w=uIVP*vec4(uv*2.-1.,1.,1.);vec3 d=normalize(w.xyz/w.w-uEye);vec3 c;
 if(d.y>.0)c=sky(d);else{float t=(uEye.y+9.)/max(-d.y,.002);vec2 p=(uEye+d*t).xz;float f=exp(-t*.0022);
  vec2 e=vec2(.6,0.);float s=.045;vec2 q=p*vec2(s,s*1.9)+vec2(uT*.1,uT*.22);float a=fb(q),ax=fb(q+e*.1),az=fb(q+e.yx*.1);vec3 n=normalize(vec3((a-ax)*7.*f,1.,(a-az)*7.*f));
  vec3 r=reflect(d,n);r.y=abs(r.y);float fr=.04+.96*pow(1.-max(dot(-d,n),0.),5.);c=vec3(.006,.016,.022)+sky(r)*fr*.9;c+=smoothstep(.66,.8,a)*f*(.05+uFlash*.35);c=mix(sky(vec3(d.x,.0,d.z)),c,f*.75+.25);}
 // маяк на плоскости z=-90
 if(d.z<0.){float t=(-90.-uEye.z)/d.z;vec2 p=(uEye+d*t).xy-vec2(14.5,0.);
  float rock=p.y+6.3-2.6*exp(-p.x*p.x*.035)+fb(vec2(p.x*.5,3.))*2.2;if(rock<0.&&p.y>-10.)c=vec3(.006,.009,.012)+uFlash*vec3(.05,.06,.08)*fb(p*2.);
  float hw=mix(1.5,.95,clamp((p.y+5.)/11.,0.,1.));if(p.y>-5.2&&p.y<6.&&abs(p.x)<hw){float sh=.35+.65*sqrt(max(0.,1.-pow(p.x/hw,2.)));vec3 a=mod(floor((p.y+5.)/2.2),2.)<1.?vec3(.8):vec3(.55,.07,.05);c=a*(.02+uFlash*.55)*sh;}
  if(p.y>6.&&p.y<6.35&&abs(p.x)<1.5)c=vec3(.01)+uFlash*.1;if(p.y>6.35&&p.y<8.&&abs(p.x)<.75)c=vec3(5.,3.9,2.2)*(1.-.5*step(.6,abs(p.x)));float rf=p.y-8.;if(rf>0.&&rf<1.3&&abs(p.x)<1.*(1.-rf/1.3))c=vec3(.012)+uFlash*.1;
  float an=uT*.55,cs=cos(an),sn=max(0.,sin(an));vec2 l=p-vec2(0.,7.2);float side=step(0.,l.x*cs),x=abs(l.x);
  c+=vec3(1.,.82,.5)*side*abs(cs)*.34*exp(-x*.035/max(abs(cs),.15))*exp(-pow(l.y/(.35+x*.055),2.));
  c+=vec3(1.,.84,.55)*(pow(sn,26.)*1.6*exp(-length(l)*.28)+.28*exp(-length(l)*.55));}
 o=vec4(c,1.);}`;

// ---- материалы
export const sceneV = H + `layout(location=0)in vec3 p;layout(location=1)in vec3 n;layout(location=2)in vec3 c;layout(location=3)in float m;uniform mat4 uVP,uM;out vec3 wp,wn,lp,ln,vc;flat out int mt;
void main(){vec4 w=uM*vec4(p,1.);wp=w.xyz;wn=mat3(uM)*n;lp=p;ln=n;vc=c;mt=int(m+.5);gl_Position=uVP*w;}`;
export const depthV = H + `layout(location=0)in vec3 p;uniform mat4 uVP,uM;void main(){gl_Position=uVP*uM*vec4(p,1.);}`, depthF = H + `void main(){}`;
export const LIGHT = `
uniform sampler2DShadow uS0,uS1,uS2;uniform mat4 uL0,uL1,uL2;uniform vec3 uP0,uP1,uP2;uniform float uLamp,uFlash,uDoor,uT;
float cone(vec3 p){vec3 d=normalize(p-uP0);return smoothstep(.34,.8,dot(d,normalize(vec3(-.12,-1.,.05))));}
`;
export const sceneF = H + `in vec3 wp,wn,lp,ln,vc;flat in int mt;out vec4 o;uniform vec3 uEye;uniform vec2 uRes;uniform sampler2D uRefl;uniform int uMir;uniform float uWet;` + NOISE + LIGHT + `
float sh(sampler2DShadow m,mat4 M,vec3 p,float r){vec4 q=M*vec4(p,1.);if(q.w<=0.)return 0.;vec3 c=q.xyz/q.w*.5+.5;if(any(lessThan(c,vec3(0.)))||any(greaterThan(c,vec3(1.))))return 0.;
 int N=uMir==1?5:14;float a=ign(gl_FragCoord.xy)*6.283,s=0.;for(int i=0;i<N;i++){float k=sqrt((float(i)+.5)/float(N)),t=float(i)*2.39996+a;s+=texture(m,vec3(c.xy+vec2(cos(t),sin(t))*k*r,c.z));}return s/float(N);}
vec3 brdf(vec3 n,vec3 v,vec3 l,vec3 al,float ro,float me){vec3 h=normalize(v+l);float nl=max(dot(n,l),0.),nv=max(dot(n,v),.02),nh=max(dot(n,h),0.),vh=max(dot(v,h),0.),a=ro*ro,a2=a*a,d=nh*nh*(a2-1.)+1.,D=a2/(3.1416*d*d),k=(ro+1.)*(ro+1.)/8.,G=1./((nl*(1.-k)+k)*(nv*(1.-k)+k)*4.);
 vec3 F0=mix(vec3(.04),al,me),F=F0+(1.-F0)*pow(1.-vh,5.);return ((1.-F)*(1.-me)*al/3.1416+D*G*F)*nl;}
void bump(inout vec3 n,vec3 g){n=normalize(n-g+n*dot(g,n));}
float grain(vec2 p,float s){float w=fb(p*vec2(1.,.18)*s+fb(p*s*.12)*3.);return w+.35*ns(p*vec2(9.,.5)*s);}
void main(){vec3 n=normalize(wn),v=normalize(uEye-wp),al=vc,em=vec3(0.),q=wp;float ro=.6,me=0.,tr=0.;if(dot(n,v)<0.)n=-n;float rf=0.;
 if(mt==1){float w=.145,i=floor(q.x/w),f=fract(q.x/w),L=1.35,z=q.z+h1(vec2(i,1.))*L,j=floor(z/L),id=h1(vec2(i,j)),g=grain(vec2(q.x+id*7.,z),11.);float ed=min(min(f,1.-f)*w,min(fract(z/L),1.-fract(z/L))*L);
  al=mix(vec3(.19,.094,.042),vec3(.36,.2,.1),g*.75+id*.35)*(.75+.5*id);al*=smoothstep(.0,.004,ed)*.75+.25;ro=.3+.22*g;rf=1.;bump(n,vec3((f-.5)*.02,0.,(ns(q.xz*6.)-.5)*.025));
  float wet=uWet*smoothstep(1.6,.2,length((q.xz-vec2(-.3,-1.3))*vec2(.8,1.1)))*smoothstep(.35,.6,fb(q.xz*3.));al*=1.-.45*wet;ro=mix(ro,.06,wet);}
 else if(mt==2){vec3 a=abs(ln);vec2 s=a.y>.6?lp.zx:a.x>.6?vec2(lp.z,lp.y):lp.xy;float g=grain(s.yx*vec2(1.,1.),9.);al*=.62+.7*g;ro=.36+.2*g;}
 else if(mt==3){bool back=abs(n.z)>.5;float u=back?q.x:q.z;if(q.y<.94){al=vec3(.055,.105,.11);float f=fract(u/.12);al*=.5+.5*smoothstep(0.,.05,min(f,1.-f));bump(n,(back?vec3(1,0,0):vec3(0,0,1))*(smoothstep(.1,.0,f)-smoothstep(.9,1.,f))*.5);ro=.38;}
  else{float s=fb(vec2(u,q.y)*2.2),t=fb(vec2(u,q.y)*26.);al=vec3(.2,.29,.285)*(.82+.3*s+.1*t);vec2 m=vec2(u,q.y)*vec2(5.2,3.6);m.x+=mod(floor(m.y),2.)*.5;vec2 c=fract(m)-.5;float w=smoothstep(.035,.0,abs(length(c*vec2(1.,.8))-.2))*.6+smoothstep(.09,.05,length(c));al*=1.+.32*w;ro=.82;bump(n,vec3(t-.5)*.06);}}
 else if(mt==4){vec2 s=vec2(lp.x+lp.z,lp.y);float w=sin(s.x*900.)*sin(s.y*900.);al*=.9+.1*w;ro=.95;tr=.55;}
 else if(mt==5){me=1.;ro=.3+.15*ns(lp.xy*40.);}
 else if(mt==7){vec2 s=(q.xz-vec2(.35,.35))/vec2(1.25,.85),a=abs(s);float e=max(a.x,a.y),t=.7+.5*ns(q.xz*vec2(260.,90.));vec2 g=abs(fract(s*vec2(5.,3.5))-.5);float dm=step(g.x+g.y,.34)-step(g.x+g.y,.2);al=mix(vec3(.3,.055,.045),vec3(.62,.46,.28),dm);if(e>.8)al=mix(vec3(.05,.1,.13),vec3(.62,.46,.28),step(.5,fract(e*18.)));if(e>.95)al=vec3(.6,.5,.36);al*=t;ro=.97;}
 else if(mt==8){float l=step(.72,fract(lp.z*52.))*step(abs(lp.x),.078)*step(abs(lp.z),.115)*step(.25,h1(floor(vec2(lp.x*120.,lp.z*52.))));al=vec3(.83,.79,.7)*(1.-.6*l);ro=.9;tr=.3;}
 else if(mt==9){em=vc*(.02+uLamp*3.2);al=vec3(.3);}
 else if(mt==10){vec2 s=lp.xy*9.;float l=fb(s+3.);al=mix(vec3(.62,.55,.4),vec3(.3,.42,.42),smoothstep(.5,.52,l));al*=.75+.25*smoothstep(.0,.06,abs(fract(l*14.)-.5));ro=.5;}
 else if(mt==11){em=vc*5.*uDoor;}
 else if(mt==12){ro=.16;}
 else if(mt==13){ro=.85;al*=.8+.4*fb(lp.xy*vec2(60.,8.));}
 vec3 c=em;bool hall=q.x>2.52;
 // лампа
 if(uLamp>.001&&!hall){vec3 l=uP0-q;float d2=dot(l,l);l=normalize(l);float k=cone(q);vec3 I=vec3(1.,.63,.3)*uLamp;if(k>0.){float s=sh(uS0,uL0,q+n*.012,.011);c+=brdf(n,v,l,al,ro,me)*I*k*s*7./(d2+.1);if(tr>0.)c+=al*I*k*s*tr*max(dot(-n,l),0.)*1.2/(d2+.12);}
  vec3 b=vec3(.72,.78,-1.52)-q;float e2=dot(b,b);b/=sqrt(e2);c+=al*I*(max(dot(n,b),0.)*.5+.16)*(1.-me*.7)*.34/(e2+.25);vec3 w=vec3(.78,1.3,-1.5)-q;e2=dot(w,w);w/=sqrt(e2);c+=brdf(n,v,w,al,max(ro,.35),me)*I*.34/(e2+.12);c+=al*I*.0125;}
 // окно: ночное небо и молния
 if(!hall){vec3 sky=vec3(.16,.24,.36)*.85+uFlash*vec3(.7,.82,1.)*13.;vec3 l=uP1-q;l=normalize(l);float s=sh(uS1,uL1,q+n*.014,uFlash>.03?.0035:.02);c+=brdf(n,v,l,al,ro,me)*sky*s*1.6;if(tr>0.)c+=al*sky*s*tr*max(dot(-n,l),0.)*.5;
  vec3 w=vec3(-.35,1.6,-2.15)-q;float d2=dot(w,w);w/=sqrt(d2);float f=max(0.,-w.z*.85+.15);c+=al*(vec3(.16,.24,.36)*.9+uFlash*vec3(.7,.82,1.)*2.6)*(max(dot(n,w),0.)*.8+.2)*f*.42/(d2*.6+.5);c+=al*(vec3(.011,.016,.024)+uFlash*vec3(.05,.06,.08));}
 // коридор
 if(uDoor>.002||hall){vec3 l=uP2-q;float d2=dot(l,l);l=normalize(l);float s=hall?1.:sh(uS2,uL2,q+n*.014,.006);vec3 I=vec3(1.,.6,.26);c+=brdf(n,v,l,al,ro,me)*I*s*(hall?4.6:21.)/(d2+.4);if(tr>0.)c+=al*I*s*tr*max(dot(-n,l),0.)*3./(d2+.4);if(hall)c+=al*I*.1;else{vec3 w=vec3(1.7,.25,-.5)-q;float e2=dot(w,w);c+=al*I*uDoor*(.5+.5*dot(n,normalize(w)))*.16/(e2+.5);}}
 if(rf>0.&&uMir==0){vec2 s=gl_FragCoord.xy/uRes+n.xz*.18;float f=.045+.75*pow(1.-max(dot(n,v),0.),4.);c+=textureLod(uRefl,s,ro*7.5).rgb*f*(1.-ro*.6);}
 o=vec4(c,1.);}`;

// ---- стекло
export const glassV = H + `layout(location=0)in vec3 p;layout(location=1)in vec2 u;uniform mat4 uVP,uM;out vec3 wp,wn;out vec2 g;void main(){vec4 w=uM*vec4(p,1.);wp=w.xyz;wn=mat3(uM)*vec3(0,0,1);g=u;gl_Position=uVP*w;}`;
export const glassF = H + `in vec3 wp,wn;in vec2 g;out vec4 o;uniform sampler2D uBack;uniform vec2 uRes;uniform vec3 uEye;uniform float uFrost,uSeed;` + NOISE + LIGHT + `
vec3 drops(vec2 u,float t){vec2 n=vec2(0.);float tr=0.;
 for(int k=0;k<2;k++){float s=k==0?34.:58.;vec2 c=floor(u*s),f=fract(u*s)-.5,r=h2(c+float(k)*31.+uSeed);vec2 d=f-(r-.5)*.6;float life=fract(r.x*7.+t*.03*(.5+r.y)),R=(.08+.24*r.y*r.y)*smoothstep(1.,.75,life)*smoothstep(0.,.1,life)*step(.45,r.x),l=length(d);n+=d/max(R,.01)*smoothstep(R,R*.6,l)*step(.01,R);}
 for(int k=0;k<2;k++){vec2 z=vec2(.062,.42)*(k==0?1.:.7);float i=floor(u.x/z.x),r=h1(vec2(i,uSeed+float(k)*5.));if(r<.45)continue;float y=u.y/z.y+t*(.16+.5*r)+r*9.;float j=floor(y),q=h1(vec2(i,j+uSeed));float py=fract(y);vec2 f=vec2((fract(u.x/z.x)-.5)*z.x+sin(u.y*34.+r*20.)*.006+(q-.5)*.03,(py-.18-.25*fract(t*.3+q))*z.y);
  float R=.0085+.004*q,l=length(f*vec2(1.,.72));n+=f/R*smoothstep(R,R*.55,l);float up=f.y;float w=smoothstep(.0052,.001,abs(f.x))*smoothstep(0.,.02,up)*smoothstep(.24,.05,up);tr=max(tr,w);n+=vec2(f.x/.005,0.)*w*.35;}
 return vec3(n,tr);}
// иней: звёзды с боковыми веточками, растут от рамы внутрь
float fern(vec2 u,float s){vec2 g=u*s,c=floor(g);float m=0.;for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){vec2 k=c+vec2(i,j),r=h2(k+uSeed),d=g-k-.5-(r-.5)*.8;float R=length(d),a=mod(atan(d.y,d.x)+r.x*6.28,1.0472)-.5236;vec2 p=R*vec2(cos(a),abs(sin(a)));float w=fwidth(g.x)*.9;
  float sp=smoothstep(.035+w,0.,p.y),br=abs(fract((p.x-p.y*.62)*6.5)-.5)*2.;sp=max(sp,smoothstep(.62,1.,br)*step(p.y,.42*p.x+.03)*.8);m=max(m,sp*smoothstep(.95,.1,R));}return m;}
float frost(vec2 u,vec2 pane,out float cr){vec2 e=min(u,pane-u),z=e/(.5*min(pane.x,pane.y));float d=min(min(z.x,z.y),length(max(vec2(0.),z))*.62);vec2 w=u+.02*vec2(ns(u*9.),ns(u*9.+7.));float f1=fern(w,9.),f2=fern(w+3.7,19.),fe=fb(u*13.+uSeed);cr=clamp(f1*.75+f2*.4+fe*.3,0.,1.3);
 float gr=uFrost*1.62-.2;return smoothstep(0.,.3,gr-d-.55*(fe-.45)+.28*max(f1,f2*.7)*step(.02,uFrost))*step(.004,uFrost);}
void main(){vec2 s=gl_FragCoord.xy/uRes;vec3 v=normalize(uEye-wp),n=normalize(wn);if(dot(n,v)<0.)n=-n;vec2 pane=vec2(.79,.395);vec2 u=vec2(g.x,mod(g.y,.415));float cr;float f=uFrost>.004?frost(u,pane,cr):0.;
 vec3 d=drops(g,uT);d.xy*=1.-f;vec2 off=clamp(d.xy,-1.3,1.3)*vec2(.021,.026);vec3 b=textureLod(uBack,s-off,mix(.0,4.6,smoothstep(.0,.9,f))+.25).rgb;
 float fr=.03+.5*pow(1.-max(dot(n,v),0.),5.);vec3 c=b*(1.-fr)+d.z*.01;float hl=smoothstep(.55,1.25,length(d.xy))*max(0.,d.y+.2);c+=hl*(vec3(.05,.07,.09)+uFlash*vec3(.7,.8,1.)*.55+uLamp*vec3(.06,.035,.015));
 // лампа отражается в стекле
 vec3 r=reflect(-v,n);vec3 l=normalize(uP0-wp);c+=uLamp*vec3(1.,.6,.28)*pow(max(dot(r,l),0.),900.)*2.2;
 if(f>0.){vec3 w=uP0-wp;float k=uLamp*.75/(dot(w,w)+.5);vec3 ice=vec3(.5,.68,.88)*(.035+.15*cr*cr)+b*(.75-.3*cr)+vec3(1.,.7,.42)*k*(.05+.34*cr*cr)+uFlash*vec3(.7,.82,1.)*(.25+1.1*cr);c=mix(c,ice,f*(.72+.28*min(cr,1.)));}
 o=vec4(c,1.);}`;

// ---- капли в воздухе, молния, осколки
export const rainV = H + `uniform mat4 uVP;uniform float uT,uIn,uWind;uniform vec3 uEye;out float a;` + NOISE + `void main(){float id=float(gl_InstanceID);vec2 r=h2(vec2(id*.37,id*.11)),q=h2(vec2(id*.71,4.));float sp=9.+4.*q.x;vec3 B0,B1;
 if(uIn>.5){B0=vec3(-1.3,.7,-2.25);B1=vec3(1.9,1.7,2.3);}else{B0=vec3(-6.,-3.,-9.);B1=vec3(13.,8.5,6.4);}
 vec3 p=B0+vec3(r,q.y)*B1;if(uIn>.5){float s=fract(q.y+uT*1.5)*.62;p=vec3(-1.2+1.7*r.x,1.+1.25*r.y,-2.2)+vec3(.3*(q.x-.5),-.5,2.1+q.x)*s+vec3(0.,-3.2,0.)*s*s;}float y=fract(r.y-uT*sp/B1.y);if(uIn<.5)p.y=B0.y+y*B1.y;vec3 d=uIn>.5?normalize(vec3(.15,-.55,.9)):normalize(vec3(.22,-1.,.06));if(uIn<.5)p+=d*vec3(1.,0.,1.)*(1.-y)*B1.y*.3;
 float L=uIn>.5?.05:.34,W=uIn>.5?.0016:.0042;int k=gl_VertexID;vec3 s=normalize(cross(d,uEye-p));float t=(k==1||k==2||k==4)?1.:0.,u=(k==2||k==4||k==5)?1.:-1.;p+=d*L*t+s*W*u;a=(.35+.65*q.x)*(uIn>.5?uWind*.9:1.);gl_Position=uVP*vec4(p,1.);}`;
export const rainF = H + `in float a;out vec4 o;uniform float uFlash,uLamp,uIn;void main(){vec3 c=vec3(.1,.14,.18)+uFlash*vec3(.7,.8,1.)*1.1+uIn*uLamp*vec3(.5,.3,.14);o=vec4(c*a*.34,0.);}`;
export const boltV = H + `layout(location=0)in vec3 p;layout(location=1)in vec2 s;uniform mat4 uVP;out vec2 k;void main(){k=s;gl_Position=uVP*vec4(p,1.);}`;
export const boltF = H + `in vec2 k;out vec4 o;uniform float uFlash;void main(){float x=abs(k.x);o=vec4(vec3(.72,.8,1.)*uFlash*k.y*(pow(max(0.,1.-x),6.)*.5+smoothstep(.16,.05,x)*34.),0.);}`;
// ---- после съёмки
export const volF = H + `in vec2 uv;out vec4 o;uniform sampler2D uDepth;uniform mat4 uIVP;uniform vec3 uEye;` + NOISE + LIGHT + `
float one(sampler2DShadow m,mat4 M,vec3 p){vec4 q=M*vec4(p,1.);if(q.w<=0.)return 0.;vec3 c=q.xyz/q.w*.5+.5;return any(lessThan(c,vec3(0.)))||any(greaterThan(c,vec3(1.)))?0.:texture(m,c);}
void main(){vec4 w=uIVP*vec4(uv*2.-1.,texture(uDepth,uv).r*2.-1.,1.);vec3 e=w.xyz/w.w-uEye;float L=min(length(e),6.5);vec3 d=normalize(e),s=vec3(0.);const int N=18;ivec2 b=ivec2(gl_FragCoord.xy)&3;float j=(float(((b.x^b.y)&1)*8+(b.y&1)*4+(((b.x^b.y)>>1)&1)*2+((b.y>>1)&1))+.5)/16.;
 for(int i=0;i<N;i++){vec3 p=uEye+d*L*(float(i)+j)/float(N);if(p.z<-2.15||p.x>2.45)continue;float m=.7+.6*ns(p.xy*3.+vec2(uT*.05,p.z*2.));vec3 l=uP0-p;s+=vec3(1.,.63,.3)*uLamp*cone(p)*one(uS0,uL0,p)*m*.035/(dot(l,l)+.05);if(uFlash>.01)s+=vec3(.7,.82,1.)*uFlash*one(uS1,uL1,p)*m*.05;if(uDoor>.002){l=uP2-p;s+=vec3(1.,.6,.26)*one(uS2,uL2,p)*m*.22/(dot(l,l)+.4);}}
 o=vec4(s*L/float(N),1.);}`;
export const downF = H + `in vec2 uv;out vec4 o;uniform sampler2D uA;uniform vec2 uPx;uniform float uFirst;void main(){vec3 c=vec3(0.);float w=0.;for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){vec3 s=min(texture(uA,uv+vec2(i,j)*uPx*1.2).rgb,vec3(40.));float k=(i==0?2.:1.)*(j==0?2.:1.);if(uFirst>.5){float l=max(s.r,max(s.g,s.b));s*=max(0.,l-.75)/max(l,.001);k/=1.+l*.25;}c+=s*k;w+=k;}o=vec4(c/w,1.);}`;
export const upF = H + `in vec2 uv;out vec4 o;uniform sampler2D uA;uniform vec2 uPx;void main(){vec3 c=vec3(0.);for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)c+=texture(uA,uv+vec2(i,j)*uPx).rgb*(i==0?2.:1.)*(j==0?2.:1.);o=vec4(c/16.*.85,1.);}`;
export const outF = H + `in vec2 uv;out vec4 o;uniform sampler2D uA,uB,uV,uDepth;uniform mat4 uIVP,uVP;uniform vec2 uRes;uniform vec3 uEye;uniform float uT;` + NOISE + `
vec3 wpos(vec2 u){vec4 w=uIVP*vec4(u*2.-1.,texture(uDepth,u).r*2.-1.,1.);return w.xyz/w.w;}
float ao(){vec3 p=wpos(uv);float z=distance(p,uEye);if(z>12.)return 1.;vec3 n=normalize(cross(dFdx(p),dFdy(p)));if(dot(n,uEye-p)<0.)n=-n;float a=ign(gl_FragCoord.xy)*6.283,s=0.;for(int i=0;i<12;i++){float k=(float(i)+.5)/12.,t=float(i)*2.4+a;vec2 o2=vec2(cos(t),sin(t))*k*.24/z*vec2(uRes.y/uRes.x,1.);vec3 d=wpos(uv+o2)-p;float l=length(d);s+=max(0.,dot(n,d)/max(l,.001)-.12)*smoothstep(.55,.1,l);}return 1.-min(.8,s/12.*1.7);}
vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
void main(){vec3 c=texture(uA,uv).rgb*ao(),f=vec3(0.);vec2 px=2./uRes;for(int i=0;i<4;i++)for(int j=0;j<4;j++)f+=texture(uV,uv+(vec2(i,j)-1.5)*px).rgb;c+=f/16.;c+=texture(uB,uv).rgb*.16;
 vec2 q=uv-.5;c*=1.-dot(q,q)*.75;c=aces(c*1.5);c=pow(c,vec3(1./2.2));c+=(h1(gl_FragCoord.xy+fract(uT)*61.)-.5)*.018;o=vec4(c,1.);}`;
