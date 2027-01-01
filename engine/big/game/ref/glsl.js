// Шейдеры: небо и море облаков, материалы со светом и тенями, затенение углов, частицы, свечение, вывод.
const H = `#version 300 es
precision highp float;precision highp int;precision highp sampler2DShadow;
`;
const NO = `
float h1(vec2 p){p=fract(p*vec2(123.34,345.45));p+=dot(p,p+34.345);return fract(p.x*p.y);}
vec2 h2(vec2 p){float n=h1(p);return vec2(n,h1(p+n*17.3+3.1));}
float ns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y);}
float fb(vec2 p){float v=0.,a=.5;for(int i=0;i<5;i++){v+=a*ns(p);p=mat2(1.6,1.2,-1.2,1.6)*p+9.1;a*=.5;}return v;}
float ign(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
`;
export const quadV = H + `out vec2 uv;void main(){vec2 p=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.);uv=p*.5+.5;gl_Position=vec4(p,1.,1.);}`;
// небо: цвета главы, луна, звёзды, облака, море облаков или расплав внизу, башня с часами вдали
const SKY = `
uniform vec3 uTop,uHor,uSeaC,uSunD,uSunC,uEye;uniform float uT,uSea,uDawn,uCh,uClock;
vec3 heavens(vec3 d){float y=max(d.y,0.);vec3 c=mix(uHor,uTop,pow(smoothstep(0.,.75,y),.6));float m=dot(d,uSunD);
 if(uCh<1.5||uCh>4.5){vec2 g=d.xz/(d.y+.35)*9.;vec2 i=floor(g*6.),r=h2(i);float s=step(.93,r.x)*smoothstep(.35,.0,length(fract(g*6.)-.5-(r-.5)*.5));c+=s*(.4+.6*sin(uT*2.+r.y*40.)*.5+.3)*(1.-uDawn)*smoothstep(0.03,.3,d.y)*vec3(.8,.9,1.2);
  float disc=smoothstep(.9975,.9982,m);vec2 q=vec2(dot(d,normalize(cross(uSunD,vec3(0,1,0)))),d.y-uSunD.y)*26.;float cr=fb(q*1.3+4.);c+=uSunC*(disc*(1.5+2.*uDawn)*(.55+.6*cr)+pow(max(m,0.),220.)*.5+pow(max(m,0.),14.)*.13);}
 else c+=uSunC*pow(max(m,0.),10.)*.25;
 if(uCh>1.5&&uCh<2.5){float az=atan(d.x,d.z)*14./6.28318,el=asin(clamp(d.y,0.,1.))*7.;vec2 g=abs(fract(vec2(az,el))-.5);float rib=smoothstep(.47,.49,g.x)+smoothstep(.475,.49,g.y)*.8+smoothstep(.035,.02,abs(fract(az*2.)-.5))*.35;c*=.75+.5*h1(floor(vec2(az,el))+.5);c+=vec3(.05,.13,.12)*smoothstep(.42,.5,g.x);c=mix(c,vec3(.006,.03,.028),clamp(rib,0.,1.)*.85*smoothstep(1.5,1.1,d.y+.1));}
 if(uCh>3.5&&uCh<4.5){for(int i=0;i<4;i++){float fi=float(i);vec3 k=normalize(vec3(cos(fi*1.57+.5),.34+.12*sin(fi*2.),sin(fi*1.57+.5)));vec3 rx=normalize(cross(k,vec3(0,1,0))),ry=cross(rx,k);vec2 q=vec2(dot(d,rx),dot(d,ry));float r=length(q),an=atan(q.y,q.x)+uT*.05*(mod(fi,2.)*2.-1.),R=.42+.06*sin(fi*3.);float tooth=R+.022*smoothstep(-.3,.3,sin(an*36.));float gr=step(r,tooth)*step(R*.8,r)+step(r,R*.8)*step(abs(sin(an*3.)),.16+.03/r*.2)+step(r,R*.2);if(dot(d,k)>0.)c=mix(c,uHor*.28+vec3(.03,.018,.008)*smoothstep(R,R*.8,r),clamp(gr,0.,1.)*.85);}}
 vec2 p=d.xz/(d.y+.12);float n=fb(p*.7+uT*.004),n2=fb(p*1.9-uT*.006+n*2.);float k=smoothstep(.45,.95,n*.6+n2*.55)*smoothstep(.0,.25,d.y);vec3 cl=mix(uHor*1.5,uSunC*.32+uTop,.4+.4*n2)+uSunC*pow(max(m,0.),6.)*.3;c=mix(c,cl,k*.75);return c;}
vec3 below(vec3 d){float t=(uEye.y-uSea)/max(-d.y,.004);vec2 p=uEye.xz+d.xz*t;float f=exp(-t*.0045);vec3 c;
 if(uCh>2.5&&uCh<3.5){vec2 q=p*.07;float a=fb(q+uT*.02),b=fb(q*2.4-uT*.03+a*2.);float v=smoothstep(.1,.5,abs(b-.5)*2.+a*.2);float g=1.-v;c=mix(vec3(.055,.016,.012)*(.6+a),vec3(.62,.1,.01),g*g);c+=vec3(1.7,.62,.1)*pow(g,9.);}
 else{vec2 q=p*.03+uT*.006;float a=fb(q),b=fb(q*2.6+a*2.5-uT*.008);float h=a*.6+b*.5;vec2 e=uSunD.xz*.5;float s=fb((p+e*6.)*.03+uT*.006)*.6;c=mix(uSeaC*.35,uSeaC*1.25,smoothstep(.3,.8,h))+uSunC*.22*clamp((h-s-.15)*2.,0.,1.);}
 return mix(heavens(normalize(vec3(d.x,.01,d.z))),c,clamp(f*1.1,0.,1.));}
`;
export const skyF = H + `in vec2 uv;out vec4 o;uniform mat4 uIVP;` + NO + SKY + `void main(){vec4 w=uIVP*vec4(uv*2.-1.,1.,1.);vec3 d=normalize(w.xyz/w.w-uEye);o=vec4(d.y>0.?heavens(d):below(d),1.);}`;
export const sceneV = H + `layout(location=0)in vec3 p;layout(location=1)in vec3 n;layout(location=2)in vec3 c;layout(location=3)in float m;uniform mat4 uVP,uM;uniform float uT;out vec3 wp,wn,lp,ln,vc;flat out int mt;
void main(){vec4 w=uM*vec4(p,1.);mt=int(m+.5);if(mt==4){float s=sin(uT*1.3+w.x*.7+w.z*.5)*.05+sin(uT*2.9+w.x*2.1)*.02;w.xz+=s*clamp(length(p.xz)*.3,0.2,1.);}wp=w.xyz;wn=mat3(uM)*n;lp=p;ln=n;vc=c;gl_Position=uVP*w;}`;
export const depthV = H + `layout(location=0)in vec3 p;uniform mat4 uVP,uM;void main(){gl_Position=uVP*uM*vec4(p,1.);}`, depthF = H + `void main(){}`;
export const sceneF = H + `in vec3 wp,wn,lp,ln,vc;uniform float uLoc;flat in int mt;layout(location=0)out vec4 o;uniform sampler2DShadow uSh;uniform mat4 uL;uniform vec3 uAmb,uGnd,uUnder,uFogC,uTint;uniform float uFog,uRim,uGlow,uFlash,uHard;uniform vec4 uP[12];uniform vec3 uPC[12];uniform int uN;` + NO + SKY + `
float shade(vec3 p,vec3 n){vec4 q=uL*vec4(p+n*.05,1.);vec3 c=q.xyz*.5+.5;if(any(lessThan(c,vec3(.002)))||any(greaterThan(c,vec3(.998))))return 1.;float a=ign(gl_FragCoord.xy)*6.283,s=0.;for(int i=0;i<10;i++){float k=sqrt((float(i)+.5)/10.),t=float(i)*2.39996+a;s+=texture(uSh,vec3(c.xy+vec2(cos(t),sin(t))*k*.0016,c.z-.0009));}return s/10.;}
vec3 brdf(vec3 n,vec3 v,vec3 l,vec3 al,float ro,float me){vec3 h=normalize(v+l);float nl=max(dot(n,l),0.),nv=max(dot(n,v),.03),nh=max(dot(n,h),0.),vh=max(dot(v,h),0.),a=ro*ro,a2=a*a,d=nh*nh*(a2-1.)+1.,D=a2/(3.1416*d*d),k=(ro+1.)*(ro+1.)/8.,G=1./((nl*(1.-k)+k)*(nv*(1.-k)+k)*4.);vec3 F0=mix(vec3(.04),al,me),F=F0+(1.-F0)*pow(1.-vh,5.);return((1.-F)*(1.-me)*al/3.1416+min(D*G,12.)*F)*nl;}
void bump(inout vec3 n,vec3 g){n=normalize(n-g+n*dot(g,n));}
void main(){vec3 n=normalize(wn),v=normalize(uEye-wp),al=vc*uTint,em=vec3(0.),q=uLoc>.5?lp:wp,N=abs(uLoc>.5?normalize(ln):n);float ro=.65,me=0.,tr=0.,ao=1.;if(dot(n,v)<0.)n=-n;
 vec2 s=N.y>.6?q.xz:N.x>.6?q.zy:q.xy;bool top=N.y>.6;float w=fb(s*1.3),t=ns(s*23.);
 if(mt==0){al*=.85+.3*w;}
 else if(mt==1){vec2 b=s*(top?vec2(.9,.9):vec2(.85,1.7));b.x+=mod(floor(b.y),2.)*.5;vec2 i=floor(b),f=fract(b);float e=min(min(f.x,1.-f.x),min(f.y,1.-f.y)),r=h1(i);al*=(.72+.4*r)*(.8+.35*w);float g=smoothstep(.0,.06,e);al*=.45+.55*g;ao*=.6+.4*g;vec2 k=(f-.5)*(1.-g)*.9;bump(n,top?vec3(k.x,0.,k.y):N.x>.6?vec3(0.,k.y,k.x):vec3(k.x,k.y,0.));ro=.55+.3*t;}
 else if(mt==2){vec2 b=vec2(s.x,s.y)*vec2(3.1,.42);float i=floor(b.x),r=h1(vec2(i,floor(b.y+h1(vec2(i,3.))*5.)));float g=fb(vec2(s.x*17.+r*9.,s.y*1.6));al*=(.6+.55*g)*(.75+.45*r);float e=min(fract(b.x),1.-fract(b.x));al*=smoothstep(.0,.05,e)*.6+.4;ro=.5+.25*g;}
 else if(mt==3){me=1.;ro=.24+.3*w+.1*t;al*=.75+.45*w;al=mix(al,vec3(.16,.3,.26),smoothstep(.62,.8,fb(s*2.3+5.))*.35);}
 else if(mt==4){tr=.8;ro=.55;al*=.65+.7*w;}
 else if(mt==5){vec2 b=fract(lp.xy*vec2(1.,1.));float on=step(.42,h1(floor(q.xz*.31)+floor(q.y*.4)));em=vc*on*(1.6+.6*w)*(.8+.2*sin(uT*3.+q.x));al=vec3(.05,.07,.1);ro=.15;}
 else if(mt==6){em=vc*uGlow;al=vc*.3;}
 else if(mt==7){em=vec3(4.5,1.3,.2)*(.4+w);}
 else if(mt==8){tr=.5;ro=.92;al*=.93+.1*sin((lp.x+lp.z)*120.)*sin(lp.y*120.);}
 else if(mt==9){vec2 b=fract(s*.8)-.5;float rv=smoothstep(.07,.045,length(abs(b)-.38));me=.85;ro=.42+.3*w;al*=.55+.6*w+rv*.5;float e=min(.5-abs(b.x),.5-abs(b.y));al*=.5+.5*smoothstep(0.,.03,e);al=mix(al,vec3(.25,.09,.035),smoothstep(.55,.8,fb(s*1.7+2.))*.6);}
 else if(mt==10){float r=length(lp.xy),a=atan(lp.x,lp.y)/6.28318;al=vec3(.86,.78,.6)*(.8+.25*w);float th=abs(fract(a*12.+.5)-.5)/12.*6.283*r,tm=abs(fract(a*60.+.5)-.5)/60.*6.283*r;float R=vc.x*10.;float u=r/R;float ink=step(.78,u)*step(u,.93)*step(th,R*.018)+step(.88,u)*step(u,.93)*step(tm,R*.006)+step(abs(u-.965),.012);al=mix(al,vec3(.03,.03,.05),clamp(ink,0.,1.));em=al*vc.y*uGlow;ro=.35;}
 else if(mt==11){float k=dot(q.xz,vc.xy);float f=fract(k*1.3-uT*vc.z*1.3);al=mix(vec3(.05),vec3(.13,.12,.11),step(.12,f));float ch=abs(fract(k*.5-uT*vc.z*.5+abs(dot(q.xz,vec2(-vc.y,vc.x))-floor(dot(q.xz,vec2(-vc.y,vc.x))/3.4)*3.4-1.7)*.3)-.5);al=mix(al,vec3(.75,.42,.05),step(ch,.06)*.8);ro=.7;}
 else if(mt==12){vec2 b=s*vec2(2.1,top?2.1:3.2);b.x+=mod(floor(b.y),2.)*.5;vec2 f=fract(b);float r=h1(floor(b)),c=length((f-vec2(.5,.95))*vec2(1.,.95));float g=smoothstep(.62,.5,c);al*=(.62+.55*r)*(.7+.4*g)*(.8+.3*w);ao*=.65+.35*g;vec2 k=(f-vec2(.5,.4))*.45;bump(n,top?vec3(k.x,0.,k.y):vec3(k.x,0.,0.));ro=.42+.25*t;me=.25;}
 else if(mt==13){vec2 c=lp.xz-vec2(0.);float r=length(c),a=atan(c.x,c.y)/6.28318;float i=floor(r*.6),j=floor(a*(6.+i*6.));al=mix(vec3(.3,.31,.38),vec3(.52,.5,.52),h1(vec2(i,j)))*(.75+.4*w);float e=min(fract(r*.6),1.-fract(r*.6));float br=step(abs(r-12.6),.14)+step(abs(r-9.9),.07)+step(9.9,r)*step(r,12.6)*step(abs(fract(a*12.+.5)-.5)*.5236*r,.17)+step(abs(r-3.2),.1);if(br>.5){al=vec3(.9,.62,.25);me=1.;ro=.25;}else{al*=.6+.4*smoothstep(0.,.05,e);ro=.3+.3*w;}}
 else if(mt==14){vec2 b=s*.5;float ck=mod(floor(b.x)+floor(b.y),2.);float ve=smoothstep(.06,.0,abs(fb(s*.9+fb(s*.5)*2.)-.5));al*=mix(.62,1.,ck)*(1.-.25*ve);ro=.16+.25*t*w;}
 if(uFlash>0.)al=mix(al,vec3(1.),uFlash*.6);
 vec3 c=em;float sh=shade(wp,normalize(wn)*sign(dot(normalize(wn),v)+.0001));c+=brdf(n,v,uSunD,al,ro,me)*uSunC*3.1*sh;if(tr>0.)c+=al*uSunC*sh*tr*max(dot(-n,uSunD),0.)*.9;
 float up=n.y*.5+.5;vec3 am=mix(uGnd,uAmb,up);c+=al*am*ao*(1.-me*.55);c+=al*uUnder*max(0.,.4-n.y)*exp(-max(0.,wp.y-uSea)*.07);
 vec3 r=reflect(-v,n);vec3 env=mix(uGnd,r.y>0.?mix(uHor,uTop,smoothstep(0.,.5,r.y))*2.2+uAmb*.7:uSeaC*.6+uUnder*.5,smoothstep(-.25,.25,r.y));float fr=pow(1.-max(dot(n,v),0.),5.);c+=env*mix(vec3(.04)+fr*.3*(1.-ro),al,me)*(1.-ro*.6)*ao;
 for(int i=0;i<uN;i++){vec3 l=uP[i].xyz-wp;float d2=dot(l,l),R=uP[i].w;if(d2>R*R)continue;float k=1.-d2/(R*R);l/=sqrt(d2);vec3 I=uPC[i]*k*k/(d2+.6);c+=brdf(n,v,l,al,max(ro,.3),me)*I*3.1;c+=al*I*.13;if(tr>0.)c+=al*I*tr*max(dot(-n,l),0.);}
 c+=uRim*pow(1.-max(dot(n,v),0.),3.)*(uSunC*.5+uAmb*.8)*(.4+.6*up);
 float dist=length(uEye-wp),f=1.-exp(-dist*uFog),hf=smoothstep(uSea+(uCh>2.5&&uCh<3.5?6.:10.),uSea+.5,wp.y);vec3 d=-v;vec3 fc=mix(uFogC,uHor,.35)+uSunC*pow(max(dot(d,uSunD),0.),6.)*.16;if(uCh>2.5&&uCh<3.5)fc=mix(fc,vec3(.55,.13,.025),hf*.6);else fc=mix(fc,uSeaC*.8,hf);c=mix(c,fc,clamp(f+hf*.96*(1.-f),0.,1.)*(1.-uHard));
 o=vec4(c,1.);}`;
// стекло, потоки воздуха, кольца ударов: прозрачное с добавлением света
export const fxF = H + `in vec3 wp,wn,lp,vc;flat in int mt;out vec4 o;uniform vec3 uEye,uTint;uniform float uT,uGlow;` + NO + `void main(){vec3 v=normalize(uEye-wp),n=normalize(wn);float f=pow(1.-abs(dot(n,v)),2.5);
 if(mt==1){float a=atan(lp.x,lp.z),h=lp.y;float s=fb(vec2(a*2.2+h*.35,h*1.1-uT*5.));float e=smoothstep(.0,.15,vc.x)*smoothstep(1.,.6,vc.x);float k=smoothstep(.48,.8,s)*(1.-f*.7)*e;o=vec4(uTint*k*.4*uGlow,0.);return;}
 if(mt==2){float e=smoothstep(0.,.5,vc.x)*smoothstep(1.,.5,vc.x);o=vec4(uTint*e*uGlow,0.);return;}
 o=vec4(uTint*(f*.8+.06+.05*fb(wp.xy*3.))*uGlow,.0);}`;
export const partV = H + `layout(location=0)in vec4 a;layout(location=1)in vec4 c;uniform mat4 uVP;uniform vec3 uR,uU;out vec2 k;out vec4 vc;void main(){vec2 q=vec2(gl_VertexID==1||gl_VertexID==2||gl_VertexID==4?1.:-1.,gl_VertexID==2||gl_VertexID==4||gl_VertexID==5?1.:-1.);k=q;vc=c;gl_Position=uVP*vec4(a.xyz+(uR*q.x+uU*q.y)*a.w,1.);}`;
export const partF = H + `in vec2 k;in vec4 vc;out vec4 o;void main(){float r=dot(k,k);if(r>1.)discard;float a=pow(1.-r,2.);o=vec4(vc.rgb*a*vc.a,0.);}`;
export const blobF = H + `in vec3 wp,wn,lp,vc;flat in int mt;out vec4 o;uniform float uGlow;void main(){float r=length(lp.xz);o=vec4(vec3(1.,.8,.45)*smoothstep(.06,.0,abs(r-.9))*.5*uGlow,smoothstep(1.,.15,r)*.55*uGlow);}`;
export const aoF = H + `in vec2 uv;out vec4 o;uniform sampler2D uD;uniform mat4 uIP;uniform vec2 uRes;` + NO + `vec3 P(vec2 u){float z=textureLod(uD,u,0.).r;vec4 q=uIP*vec4(u*2.-1.,z*2.-1.,1.);return q.xyz/q.w;}
void main(){vec3 p=P(uv);if(-p.z>90.){o=vec4(1.);return;}vec3 n=normalize(cross(dFdx(p),dFdy(p)));float a=ign(gl_FragCoord.xy)*6.283,s=0.;float R=.75;for(int i=0;i<12;i++){float t=float(i)*2.39996+a,k=sqrt((float(i)+.5)/12.);vec2 u=uv+vec2(cos(t),sin(t)*uRes.x/uRes.y)*k*R/max(-p.z,1.)*.75;vec3 d=P(u)-p;float l=length(d);s+=max(0.,dot(n,d)/(l+.001)-.12)*smoothstep(R*1.6,.1,l);}o=vec4(1.-clamp(s/12.*2.1,0.,.8));}`;
export const downF = H + `in vec2 uv;out vec4 o;uniform sampler2D uI;uniform float uCut;void main(){vec2 t=1./vec2(textureSize(uI,0));vec3 c=vec3(0.);for(int i=-1;i<=1;i+=2)for(int j=-1;j<=1;j+=2)c+=min(textureLod(uI,uv+vec2(i,j)*t,0.).rgb,vec3(14.));c*=.25;if(uCut>0.){float l=max(c.r,max(c.g,c.b));c*=max(0.,l-uCut)/max(l,.001);}o=vec4(c,1.);}`;
export const upF = H + `in vec2 uv;out vec4 o;uniform sampler2D uI;uniform float uK;void main(){vec2 t=1./vec2(textureSize(uI,0));vec3 c=vec3(0.);for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)c+=textureLod(uI,uv+vec2(i,j)*t*1.2,0.).rgb*(i==0?2.:1.)*(j==0?2.:1.);o=vec4(c/16.*uK,1.);}`;
export const endF = H + `in vec2 uv;out vec4 o;uniform sampler2D uI,uB,uA;uniform vec3 uGrade;uniform vec2 uRes,uMe;uniform float uT,uFz,uFade,uHurt,uSat;` + NO + `
vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
void main(){vec2 c=uv-.5;float ab=uHurt*.006+uFz*.0015*dot(c,c)*6.;vec3 x=vec3(textureLod(uI,uv+c*ab,0.).r,textureLod(uI,uv,0.).g,textureLod(uI,uv-c*ab,0.).b);vec2 t=1./vec2(textureSize(uA,0));float a=0.;for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)a+=textureLod(uA,uv+vec2(i,j)*t*1.3,0.).r;x*=mix(1.,a/9.,smoothstep(3.5,.6,max(x.r,x.g)));x+=textureLod(uB,uv,0.).rgb*.85;x*=uGrade;
 float l=dot(x,vec3(.25,.6,.15));x=mix(vec3(l),x,uSat);if(uFz>0.){vec2 d=(uv-uMe)*vec2(uRes.x/uRes.y,1.);float r=length(d),m=smoothstep(.13,.34,r)*uFz;x=mix(x,vec3(l)*vec3(.62,.82,1.15),m*.85);x+=vec3(.35,.6,.9)*exp(-pow((r-(1.-uFz)*1.6)*9.,2.))*.5*step(.01,1.-uFz);}
 x=aces(x*1.05);x=pow(x,vec3(1./2.2));x*=1.-dot(c,c)*.75;x=mix(x,vec3(.55,.04,.03),uHurt*dot(c,c)*1.4);x+=(h1(gl_FragCoord.xy+fract(uT)*61.)-.5)*.014;o=vec4(mix(x,vec3(.012,.014,.03),uFade),1.);}`;
