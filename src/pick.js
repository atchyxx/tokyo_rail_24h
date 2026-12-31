// 地図の路線をクリック（タップ）すると、その路線を明るくして名前を出す
//   lines: [{name, color, path:Float32Array(x,y,z…), on:()=>表示中か, mat:線の材質（なくてもよい）}]
export function picker(cv,cam,lines){
 const tip=document.createElement('div');tip.id='tip';tip.setAttribute('role','status');tip.hidden=true;document.body.append(tip);
 const e=()=>cam.matrixWorldInverse.elements,m=new Float64Array(16);let sel=null,down=null,busy=0;
 const mat=()=>{const a=cam.projectionMatrix.elements,b=e();for(let c=0;c<4;c++)for(let r=0;r<4;r++)m[c*4+r]=a[r]*b[c*4]+a[4+r]*b[c*4+1]+a[8+r]*b[c*4+2]+a[12+r]*b[c*4+3]};
 const proj=(p,i,w,h)=>{const x=p[i],y=p[i+1],z=p[i+2],q=m[3]*x+m[7]*y+m[11]*z+m[15];return q>cam.near?[((m[0]*x+m[4]*y+m[8]*z+m[12])/q+1)/2*w,(1-(m[1]*x+m[5]*y+m[9]*z+m[13])/q)/2*h]:null};
 function find(x,y,R){mat();const w=cv.clientWidth,h=cv.clientHeight,hit=[];
  for(const l of lines){if(!l.on())continue;const p=l.path,n=p.length/3,st=n>400?3:1;let a=proj(p,0,w,h),b0=null;
   for(let i=0;i<n-1;){const j=Math.min(n-1,i+st),b=proj(p,j*3,w,h);if(a&&b&&Math.min(a[0],b[0])<x+R&&Math.max(a[0],b[0])>x-R&&Math.min(a[1],b[1])<y+R&&Math.max(a[1],b[1])>y-R){const dx=b[0]-a[0],dy=b[1]-a[1],t=Math.max(0,Math.min(1,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy||1))),d=Math.hypot(a[0]+dx*t-x,a[1]+dy*t-y);if(d<R&&(!b0||d<b0.d))b0={d,l,at:[0,1,2].map(k=>p[i*3+k]+(p[j*3+k]-p[i*3+k])*t)}}a=b;i=j}
   if(b0)hit.push(b0)}
  return hit.sort((a,b)=>a.d-b.d)}
 function clear(){if(sel?.l.mat)sel.l.mat.emissiveIntensity=sel.base;sel=null;tip.hidden=true}
 function pick(x,y,R=12){const H=find(x,y,R);clear();if(!H.length)return null;const l=H[0].l;sel={l,at:H[0].at,base:l.mat?.emissiveIntensity};if(l.mat)l.mat.emissiveIntensity=sel.base+.9;
  const s=document.createElement('i'),b=document.createElement('b');s.style.background=l.color;b.textContent=l.name;tip.replaceChildren(s,b);
  const o=[...new Set(H.slice(1).map(h=>h.l.name))].filter(n=>n!==l.name);if(o.length){const t=document.createElement('small');t.textContent='すぐ近く：'+o.slice(0,4).join('、')+(o.length>4?` ほか${o.length-4}路線`:'');tip.append(t)}
  tip.hidden=false;update();return l.name}
 function update(){if(!sel)return;if(!sel.l.on())return clear();mat();const q=proj(sel.at,0,cv.clientWidth,cv.clientHeight),w=tip.offsetWidth,h=tip.offsetHeight;tip.style.visibility=q&&q[0]>0&&q[0]<cv.clientWidth&&q[1]>0&&q[1]<cv.clientHeight?'visible':'hidden';if(q)tip.style.transform=`translate(${Math.round(Math.max(8,Math.min(cv.clientWidth-w-8,q[0]-w/2)))}px,${Math.round(q[1]-h-16<8?q[1]+18:q[1]-h-16)}px)`}
 cv.addEventListener('pointerdown',v=>{down=down||!v.isPrimary?{n:9}:{x:v.clientX,y:v.clientY,t:performance.now()}});
 cv.addEventListener('pointercancel',()=>down=null);
 cv.addEventListener('pointerup',v=>{const d=down;if(v.isPrimary)down=null;if(!d||d.n||v.button||Math.hypot(v.clientX-d.x,v.clientY-d.y)>7||performance.now()-d.t>700)return;pick(v.clientX,v.clientY,v.pointerType==='mouse'?12:24)});
 cv.addEventListener('pointermove',v=>{const t=performance.now();if(v.buttons||v.pointerType!=='mouse'||t-busy<90)return;busy=t;cv.style.cursor=find(v.clientX,v.clientY,8).length?'pointer':''});
 addEventListener('keydown',v=>{if(v.key==='Escape')clear()});
 return{pick,clear,update,screen:(k,f=.5)=>{mat();const p=lines[k].path;return proj(p,Math.floor((p.length/3-1)*f)*3,cv.clientWidth,cv.clientHeight)},names:lines.map(l=>l.name)}}
