"""Canvas animations for the UV-Vis module (embedded in Streamlit via components.html)."""

# ---------------------------------------------------------------------------
# 1) PRINCIPLE: a photon wave meets a molecule - absorbed only if energy matches the gap
# ---------------------------------------------------------------------------
PRINCIPLE_HTML = r"""
<style>
 .w{background:#0f1724;border-radius:12px;padding:10px;color:#e6edf7;font-family:Helvetica,Arial,sans-serif;font-size:14px}
 .ctl{display:flex;flex-wrap:wrap;gap:16px;align-items:center;margin-top:10px}
 .ctl label{display:flex;align-items:center;gap:6px}
 button{background:#1d2b44;color:#e6edf7;border:1px solid #3a4e73;border-radius:6px;padding:5px 10px;cursor:pointer}
 input[type=range]{width:170px}
 canvas{width:100%;height:auto;border-radius:8px;background:#0b1220;display:block}
</style>
<div class="w">
 <canvas id="c"></canvas>
 <div class="ctl">
  <label>Photon wavelength <b id="lv">280</b> nm <input id="lam" type="range" min="150" max="800" value="280"></label>
  <label>Molecule gap (&lambda;<sub>gap</sub>) <b id="gv">280</b> nm <input id="gap" type="range" min="200" max="700" value="280"></label>
  <button id="match">Match photon to gap</button>
 </div>
 <div style="margin-top:8px;opacity:.8;font-size:13px">
  Move the photon wavelength away from the molecule's gap and watch the photon pass straight through.
  Shorter wavelength = higher energy = tighter wave. Real absorption bands are ~40 nm wide, so photons within about &plusmn;20 nm are absorbed.
 </div>
</div>
<script>
(function(){
var W=900,H=440,MX=470,T=7.0,TOL=20,homoY=265;
var cv=document.getElementById('c');
var dpr=Math.min(window.devicePixelRatio||1,2);
cv.width=W*dpr; cv.height=H*dpr;
var ctx=cv.getContext('2d'); ctx.scale(dpr,dpr);
var lamEl=document.getElementById('lam'), gapEl=document.getElementById('gap');
document.getElementById('match').onclick=function(){
  var v=+lamEl.value; v=Math.max(200,Math.min(700,v)); gapEl.value=v; lamEl.value=v;
};
function wl2rgb(w){
  var r=0,g=0,b=0,f=1;
  if(w<380) return 'rgb(150,100,255)';
  if(w>780) return 'rgb(150,40,40)';
  if(w<440){r=-(w-440)/60;b=1;}
  else if(w<490){g=(w-440)/50;b=1;}
  else if(w<510){g=1;b=-(w-510)/20;}
  else if(w<580){r=(w-510)/70;g=1;}
  else if(w<645){r=1;g=-(w-645)/65;}
  else{r=1;}
  if(w<420) f=0.3+0.7*(w-380)/40;
  else if(w>700) f=0.3+0.7*(780-w)/80;
  return 'rgb('+Math.round(255*r*f)+','+Math.round(255*g*f)+','+Math.round(255*b*f)+')';
}
function smooth(t){t=Math.max(0,Math.min(1,t));return t*t*(3-2*t);}
function txt(s,x,y,col,size,al){ctx.fillStyle=col||'#cfd8e6';ctx.font=(size||13)+'px Helvetica,Arial,sans-serif';ctx.textAlign=al||'left';ctx.fillText(s,x,y);}
function frame(ts){
  var t=((ts||0)/1000)%T;
  var lam=+lamEl.value, gap=+gapEl.value;
  document.getElementById('lv').textContent=lam;
  document.getElementById('gv').textContent=gap;
  var dE=1239.84/gap, eP=1239.84/lam;
  var lumoY=homoY-dE*26, midY=(homoY+lumoY)/2;
  var absorbed=Math.abs(lam-gap)<=TOL;
  ctx.clearRect(0,0,W,H);
  ctx.fillStyle='#0b1220'; ctx.fillRect(0,0,W,H);

  // banner
  txt('Photon:  \u03BB = '+lam+' nm   \u2192   E = '+eP.toFixed(2)+' eV',18,24,wl2rgb(lam),14);
  txt('Molecule gap:  \u03BB = '+gap+' nm   \u2192   \u0394E = '+dE.toFixed(2)+' eV',18,46,'#9ec1ff',14);
  if(absorbed) txt('Energies match \u2192 ABSORBED (electron promoted)',18,68,'#6bdc8b',14);
  else txt('Energies differ \u2192 photon passes through',18,68,'#ff9b6b',14);
  if(lam<380) txt('(UV light is invisible - drawn violet)',480,24,'#8a97ad',12);

  // molecule panel
  ctx.strokeStyle='#2c3e5c'; ctx.lineWidth=2;
  ctx.strokeRect(MX-115,78,230,212);
  txt('Molecule (orbital energy levels)',MX,306,'#8a97ad',12,'center');

  // orbitals
  ctx.lineWidth=5; ctx.strokeStyle='#6ea8fe';
  ctx.beginPath(); ctx.moveTo(MX-70,homoY); ctx.lineTo(MX+70,homoY); ctx.stroke();
  ctx.strokeStyle='#f78fb3';
  ctx.beginPath(); ctx.moveTo(MX-70,lumoY); ctx.lineTo(MX+70,lumoY); ctx.stroke();
  txt('HOMO',MX-110,homoY+5,'#6ea8fe',12);
  txt('LUMO',MX-110,lumoY+5,'#f78fb3',12);
  // gap arrow
  ctx.strokeStyle='#cfd8e6'; ctx.lineWidth=2;
  ctx.beginPath(); ctx.moveTo(MX+95,homoY-3); ctx.lineTo(MX+95,lumoY+3); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(MX+95,lumoY+3); ctx.lineTo(MX+90,lumoY+11); ctx.lineTo(MX+100,lumoY+11); ctx.closePath(); ctx.fillStyle='#cfd8e6'; ctx.fill();
  txt('\u0394E',MX+78,midY+4,'#cfd8e6',12,'right');

  // electrons
  var ey=homoY-10;
  if(absorbed){
    if(t<2.19) ey=homoY-10;
    else if(t<2.8) ey=homoY-10+(lumoY-homoY)*smooth((t-2.19)/0.61);
    else if(t<4.6) ey=lumoY-10;
    else if(t<5.4) ey=lumoY-10+(homoY-lumoY)*smooth((t-4.6)/0.8);
  }
  function electron(x,y,glow){
    ctx.beginPath(); ctx.arc(x,y,7,0,6.2832);
    ctx.fillStyle='#ffd166'; if(glow){ctx.shadowColor='#ffd166';ctx.shadowBlur=14;}
    ctx.fill(); ctx.shadowBlur=0; ctx.strokeStyle='#7a5c00'; ctx.lineWidth=1; ctx.stroke();
  }
  electron(MX-25,homoY-10,false);
  electron(MX+25,ey,absorbed&&t>2.19&&t<4.6);

  // photon packet
  var cx=-100+t*260;
  if((!absorbed||cx<MX)&&cx<W+130){
    var len=220, period=lam/8;
    ctx.beginPath(); var first=true;
    for(var x=cx-len/2;x<=cx+len/2;x+=2){
      if(x<0||x>W) continue;
      var s=(x-(cx-len/2))/len, env=Math.sin(Math.PI*s);
      var y=midY+24*env*Math.sin(2*Math.PI*(x-cx)/period);
      if(first){ctx.moveTo(x,y);first=false;}else ctx.lineTo(x,y);
    }
    ctx.strokeStyle=wl2rgb(lam); ctx.lineWidth=3; ctx.shadowColor=wl2rgb(lam); ctx.shadowBlur=8;
    if(lam<380) ctx.setLineDash([6,4]);
    ctx.stroke(); ctx.setLineDash([]); ctx.shadowBlur=0;
  }
  // absorption flash
  if(absorbed&&t>=2.19&&t<2.6){
    var k=(t-2.19)/0.41, r=70*(1-k)+8;
    var g=ctx.createRadialGradient(MX,midY,0,MX,midY,r);
    g.addColorStop(0,'rgba(255,255,255,'+(0.9*(1-k))+')'); g.addColorStop(1,'rgba(255,255,255,0)');
    ctx.fillStyle=g; ctx.beginPath(); ctx.arc(MX,midY,r,0,6.2832); ctx.fill();
  }
  // relaxation -> heat
  if(absorbed&&t>=4.6&&t<6.4){
    var a0=1-(t-4.6)/1.8;
    ctx.setLineDash([6,5]); ctx.lineWidth=2;
    for(var j=0;j<3;j++){
      var rr=(t-4.6)*55-j*22;
      if(rr>0){ctx.strokeStyle='rgba(255,140,60,'+(a0*0.8)+')'; ctx.beginPath(); ctx.arc(MX,homoY,rr,0,6.2832); ctx.stroke();}
    }
    ctx.setLineDash([]);
    txt('Energy released as heat (molecular vibrations)',MX,H-150,'rgba(255,160,90,'+Math.max(0,a0)+')',12,'center');
  }
  if(absorbed&&t>=2.8&&t<4.6) txt('Excited state (very short-lived)',MX,H-150,'#ffd166',12,'center');

  // mini spectrum
  var X0=40,X1=860,PB=405,PH=58;
  function pX(l){return X0+(l-150)/650*(X1-X0);}
  txt("Molecule's absorption band",X0,338,'#8a97ad',12);
  ctx.strokeStyle='#33425e'; ctx.lineWidth=1;
  ctx.beginPath(); ctx.moveTo(X0,PB); ctx.lineTo(X1,PB); ctx.stroke();
  for(var l=200;l<=800;l+=100){txt(''+l,pX(l),PB+14,'#8a97ad',11,'center');}
  txt('wavelength (nm)',X1,PB+28,'#8a97ad',11,'right');
  var sig=40/2.3548;
  ctx.beginPath(); ctx.moveTo(pX(150),PB);
  for(var q=150;q<=800;q+=2){ctx.lineTo(pX(q),PB-PH*Math.exp(-Math.pow(q-gap,2)/(2*sig*sig)));}
  ctx.lineTo(pX(800),PB); ctx.closePath(); ctx.fillStyle='rgba(110,168,254,0.22)'; ctx.fill();
  ctx.strokeStyle='#6ea8fe'; ctx.lineWidth=2; ctx.stroke();
  ctx.strokeStyle=wl2rgb(lam); ctx.lineWidth=2; ctx.setLineDash([4,3]);
  ctx.beginPath(); ctx.moveTo(pX(lam),PB-PH-12); ctx.lineTo(pX(lam),PB); ctx.stroke(); ctx.setLineDash([]);
  txt('photon',pX(lam),PB-PH-16,wl2rgb(lam),11,'center');
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);
})();
</script>
"""

# ---------------------------------------------------------------------------
# 2) INSTRUMENT: lamp -> slit -> grating -> exit slit -> sample -> detector -> live spectrum
# ---------------------------------------------------------------------------
INSTRUMENT_HTML = r"""
<style>
 .w{background:#0f1724;border-radius:12px;padding:10px;color:#e6edf7;font-family:Helvetica,Arial,sans-serif;font-size:14px}
 .ctl{display:flex;flex-wrap:wrap;gap:14px;align-items:center;margin-top:10px}
 .ctl label{display:flex;align-items:center;gap:6px}
 select,button{background:#1d2b44;color:#e6edf7;border:1px solid #3a4e73;border-radius:6px;padding:5px 9px;cursor:pointer}
 input[type=range]{width:150px}
 canvas{width:100%;height:auto;border-radius:8px;background:#0b1220;display:block}
</style>
<div class="w">
 <canvas id="c"></canvas>
 <div class="ctl">
  <label>Compound
   <select id="comp">
    <option value="caffeine">Caffeine (273 nm)</option>
    <option value="paracetamol">Paracetamol (243 nm)</option>
    <option value="kmno4">KMnO&#8324; (525 nm, purple)</option>
    <option value="carotene">&beta;-Carotene (450 nm, orange)</option>
   </select></label>
  <label>Concentration <b id="cv">30</b> &micro;M <input id="conc" type="range" min="1" max="100" value="30"></label>
  <label><input id="scan" type="checkbox" checked> Auto-scan</label>
  <label>Wavelength <b id="lv">200</b> nm <input id="lam" type="range" min="200" max="800" value="200"></label>
  <button id="restart">&#10226; Restart scan</button>
 </div>
 <div style="margin-top:8px;opacity:.8;font-size:13px">
  Each dot is a photon. The grating rotates so only the chosen wavelength passes the exit slit.
  Inside the cuvette each photon has a chance of being absorbed (Beer&ndash;Lambert: A = &epsilon;&middot;b&middot;c); fewer photons reach the detector, and the absorbance is plotted live.
  Try &beta;-carotene at high concentration: above A &asymp; 2 the detector is starved of light and the reading is unreliable.
 </div>
</div>
<script>
(function(){
var W=900,H=560,cy=150;
var cv=document.getElementById('c');
var dpr=Math.min(window.devicePixelRatio||1,2);
cv.width=W*dpr; cv.height=H*dpr;
var ctx=cv.getContext('2d'); ctx.scale(dpr,dpr);
var COMP={
 caffeine:{lm:273,e:9700,fw:45,col:'210,225,255',base:0.10,add:0.05},
 paracetamol:{lm:243,e:15000,fw:45,col:'210,225,255',base:0.10,add:0.05},
 kmno4:{lm:525,e:2400,fw:60,col:'190,40,200',base:0.10,add:0.55},
 carotene:{lm:450,e:140000,fw:90,col:'255,140,20',base:0.10,add:0.60}
};
var S={lam:200,scan:true,c:30,comp:'caffeine'};
var compEl=document.getElementById('comp'), concEl=document.getElementById('conc'),
    scanEl=document.getElementById('scan'), lamEl=document.getElementById('lam');
compEl.onchange=function(){S.comp=compEl.value;};
concEl.oninput=function(){S.c=+concEl.value; document.getElementById('cv').textContent=S.c;};
scanEl.onchange=function(){S.scan=scanEl.checked; if(S.scan){S.lam=200;}};
lamEl.oninput=function(){S.lam=+lamEl.value; S.scan=false; scanEl.checked=false;};
document.getElementById('restart').onclick=function(){S.lam=200;S.scan=true;scanEl.checked=true;};
function absA(l){
  var p=COMP[S.comp], s=p.fw/2.3548;
  return p.e*Math.exp(-Math.pow(l-p.lm,2)/(2*s*s))*S.c*1e-6;   // b = 1 cm
}
function wl2rgb(w){
  var r=0,g=0,b=0,f=1;
  if(w<380) return 'rgb(160,110,255)';
  if(w>780) return 'rgb(150,40,40)';
  if(w<440){r=-(w-440)/60;b=1;}
  else if(w<490){g=(w-440)/50;b=1;}
  else if(w<510){g=1;b=-(w-510)/20;}
  else if(w<580){r=(w-510)/70;g=1;}
  else if(w<645){r=1;g=-(w-645)/65;}
  else{r=1;}
  if(w<420) f=0.3+0.7*(w-380)/40;
  else if(w>700) f=0.3+0.7*(780-w)/80;
  return 'rgb('+Math.round(255*r*f)+','+Math.round(255*g*f)+','+Math.round(255*b*f)+')';
}
function txt(s,x,y,col,size,al){ctx.fillStyle=col||'#cfd8e6';ctx.font=(size||12)+'px Helvetica,Arial,sans-serif';ctx.textAlign=al||'left';ctx.fillText(s,x,y);}
function pX(l){return 60+(l-200)/600*810;}
function pY(a){return 540-a/2*200;}
function curve(l0,l1,col,w,dash){
  ctx.beginPath(); var first=true;
  for(var l=l0;l<=l1;l+=2){
    var x=pX(l), y=pY(Math.min(absA(l),2.0));
    if(first){ctx.moveTo(x,y);first=false;}else ctx.lineTo(x,y);
  }
  ctx.strokeStyle=col; ctx.lineWidth=w; ctx.setLineDash(dash||[]); ctx.stroke(); ctx.setLineDash([]);
}
var last=0,accW=0,accM=0,wp=[],mp=[],heat=[],detBar=0,detFlash=0;

function frame(ts){
  var dt=Math.min(0.05,((ts-last)/1000)||0.016); last=ts;
  if(S.scan){S.lam+=60*dt; if(S.lam>800){S.lam=200;} lamEl.value=Math.round(S.lam);}
  document.getElementById('lv').textContent=Math.round(S.lam);
  var A=absA(S.lam), P=COMP[S.comp];

  // spawn photons
  accW+=dt; while(accW>0.07){accW-=0.07; wp.push({x:92});}
  accM+=dt;
  while(accM>0.06){
    accM-=0.06;
    var ab=1e9;
    if(A>1e-6){var d=-Math.log(Math.random())/Math.LN10/A; if(d<1) ab=500+d*80;}
    mp.push({x:420,ab:ab,col:wl2rgb(S.lam),uv:S.lam<380});
  }
  // update photons
  var i;
  for(i=wp.length-1;i>=0;i--){wp[i].x+=220*dt; if(wp[i].x>250) wp.splice(i,1);}
  for(i=mp.length-1;i>=0;i--){
    var p=mp[i]; p.x+=220*dt;
    if(p.x>=p.ab){heat.push({x:p.x,y:cy+(Math.random()-0.5)*8,vx:(Math.random()-0.5)*20,vy:-(10+Math.random()*30),life:1}); mp.splice(i,1);}
    else if(p.x>=700){detFlash=1; mp.splice(i,1);}
  }
  for(i=heat.length-1;i>=0;i--){var h=heat[i]; h.x+=h.vx*dt; h.y+=h.vy*dt; h.life-=dt*1.2; if(h.life<=0) heat.splice(i,1);}
  detFlash=Math.max(0,detFlash-dt*5);
  detBar+=(100*Math.pow(10,-A)-detBar)*Math.min(1,dt*6);

  // ---- draw ----
  ctx.fillStyle='#0b1220'; ctx.fillRect(0,0,W,H);

  // grating fan rays (from grating to exit-slit plate)
  var w, y;
  for(w=200;w<=800;w+=20){
    y=cy+(w-S.lam)*0.35;
    if(y<22||y>278) continue;
    ctx.strokeStyle=wl2rgb(w); ctx.globalAlpha=0.35; ctx.lineWidth=1.5;
    if(w<380) ctx.setLineDash([4,3]);
    ctx.beginPath(); ctx.moveTo(252,cy); ctx.lineTo(416,y); ctx.stroke(); ctx.setLineDash([]);
  }
  ctx.globalAlpha=1;
  ctx.strokeStyle=wl2rgb(S.lam); ctx.lineWidth=3; ctx.shadowColor=wl2rgb(S.lam); ctx.shadowBlur=10;
  ctx.beginPath(); ctx.moveTo(252,cy); ctx.lineTo(500,cy); ctx.stroke(); ctx.shadowBlur=0;
  // white beam lamp -> grating
  ctx.strokeStyle='rgba(255,255,255,0.18)'; ctx.lineWidth=3;
  ctx.beginPath(); ctx.moveTo(74,cy); ctx.lineTo(250,cy); ctx.stroke();

  // lamp
  var g=ctx.createRadialGradient(60,cy,0,60,cy,42);
  g.addColorStop(0,'rgba(255,233,168,0.9)'); g.addColorStop(1,'rgba(255,233,168,0)');
  ctx.fillStyle=g; ctx.beginPath(); ctx.arc(60,cy,42,0,6.2832); ctx.fill();
  ctx.fillStyle='#ffe9a8'; ctx.beginPath(); ctx.arc(60,cy,13,0,6.2832); ctx.fill();

  // slit plates
  ctx.fillStyle='#46546b';
  ctx.fillRect(146,20,8,cy-4-20); ctx.fillRect(146,cy+4,8,276-cy-4);
  ctx.fillRect(416,20,8,cy-4-20); ctx.fillRect(416,cy+4,8,276-cy-4);

  // grating (rotates with wavelength)
  ctx.save(); ctx.translate(250,cy); ctx.rotate(0.6+(S.lam-500)/300*0.3);
  ctx.fillStyle='#9aa7b8'; ctx.fillRect(-5,-45,10,90);
  ctx.strokeStyle='#5d6b80'; ctx.lineWidth=1;
  for(var k=-40;k<=40;k+=6){ctx.beginPath(); ctx.moveTo(-5,k); ctx.lineTo(5,k); ctx.stroke();}
  ctx.restore();

  // cuvette + liquid
  var alpha=Math.min(0.85,P.base+P.add*Math.min(1,S.c/100));
  ctx.fillStyle='rgba('+P.col+','+alpha+')'; ctx.fillRect(502,cy-56,76,112);
  ctx.strokeStyle='#9fb4d6'; ctx.lineWidth=2; ctx.strokeRect(500,cy-60,80,120);

  // photons
  for(i=0;i<wp.length;i++){ctx.fillStyle='#ffffff'; ctx.beginPath(); ctx.arc(wp[i].x,cy,3,0,6.2832); ctx.fill();}
  for(i=0;i<mp.length;i++){
    ctx.fillStyle=mp[i].col; ctx.beginPath(); ctx.arc(mp[i].x,cy,3.4,0,6.2832); ctx.fill();
    if(mp[i].uv){ctx.strokeStyle='rgba(255,255,255,0.7)'; ctx.lineWidth=1; ctx.stroke();}
  }
  for(i=0;i<heat.length;i++){ctx.fillStyle='rgba(255,140,60,'+Math.max(0,heat[i].life)+')'; ctx.beginPath(); ctx.arc(heat[i].x,heat[i].y,2.2,0,6.2832); ctx.fill();}

  // detector
  ctx.fillStyle='#1b2740'; ctx.fillRect(700,cy-48,60,96);
  ctx.strokeStyle=detFlash>0?'#ffffff':'#4a6fa5'; ctx.lineWidth=2; ctx.strokeRect(700,cy-48,60,96);
  ctx.fillStyle='#6bdc8b'; var bh=detBar/100*76; ctx.fillRect(722,cy+42-bh,16,bh);

  // readout panel
  ctx.fillStyle='#111c30'; ctx.fillRect(775,62,120,150);
  ctx.strokeStyle='#33425e'; ctx.lineWidth=1; ctx.strokeRect(775,62,120,150);
  txt('Readout',782,80,'#8a97ad',11);
  txt('\u03BB = '+Math.round(S.lam)+' nm',782,100,wl2rgb(S.lam),13);
  txt('I\u2080 = 100',782,120,'#cfd8e6',13);
  txt('I = '+(100*Math.pow(10,-A)).toFixed(1),782,140,'#cfd8e6',13);
  txt('T = '+(100*Math.pow(10,-A)).toFixed(1)+' %',782,160,'#cfd8e6',13);
  txt('A = '+A.toFixed(3),782,182,'#ffd166',14);
  if(A>2) txt('A > 2: unreliable!',782,202,'#ff7b7b',11);
  else if(A>0.05&&A<1.5) txt('good range',782,202,'#6bdc8b',11);

  // labels
  txt('Lamp',60,cy+58,'#8a97ad',12,'center');
  txt('Entrance slit',150,298,'#8a97ad',12,'center');
  txt('Grating',250,298,'#8a97ad',12,'center');
  txt('Exit slit',420,298,'#8a97ad',12,'center');
  txt('Sample (b = 1 cm)',540,cy+80,'#8a97ad',12,'center');
  txt('Detector',730,cy+66,'#8a97ad',12,'center');
  txt('(rotates to pick \u03BB)',250,312,'#6b7a93',11,'center');

  // ---- live spectrum ----
  txt('Computer screen: spectrum being recorded',60,334,'#cfd8e6',13);
  ctx.strokeStyle='#33425e'; ctx.lineWidth=1;
  ctx.strokeRect(60,340,810,200);
  for(var a=0.5;a<2;a+=0.5){ctx.beginPath(); ctx.moveTo(60,pY(a)); ctx.lineTo(870,pY(a)); ctx.stroke();}
  for(var l=300;l<800;l+=100){ctx.beginPath(); ctx.moveTo(pX(l),340); ctx.lineTo(pX(l),540); ctx.stroke();}
  for(var l2=200;l2<=800;l2+=100) txt(''+l2,pX(l2),562-8,'#8a97ad',11,'center');
  for(var a2=0;a2<=2;a2+=0.5) txt(a2.toFixed(1),54,pY(a2)+4,'#8a97ad',11,'right');
  txt('Absorbance',20,330,'#8a97ad',11);
  txt('UV',pX(300),356,'#9a7bff',12,'center'); txt('Visible',pX(550),356,'#9bd3a0',12,'center');
  ctx.setLineDash([3,4]); ctx.strokeStyle='#4a5a78';
  ctx.beginPath(); ctx.moveTo(pX(400),340); ctx.lineTo(pX(400),540); ctx.moveTo(pX(700),340); ctx.lineTo(pX(700),540); ctx.stroke(); ctx.setLineDash([]);
  for(var rl=400;rl<700;rl+=3){ctx.fillStyle=wl2rgb(rl); ctx.fillRect(pX(rl),541,3*810/600+1,4);}

  if(S.scan){ curve(200,800,'rgba(110,168,254,0.25)',2,[4,4]); curve(200,Math.max(200,S.lam),'#6ea8fe',3); }
  else { curve(200,800,'#6ea8fe',3); }
  var mx=pX(S.lam), my=pY(Math.min(A,2));
  ctx.fillStyle=wl2rgb(S.lam); ctx.beginPath(); ctx.arc(mx,my,5,0,6.2832); ctx.fill();
  ctx.strokeStyle='#ffffff'; ctx.lineWidth=1; ctx.stroke();
  var pk=P.lm, pa=absA(pk);
  if(pa>0.02&&(!S.scan||S.lam>=pk)){
    var py=pY(Math.min(pa,2));
    txt('\u03BBmax = '+pk+' nm'+(pa>2?' (off scale)':''),pX(pk),Math.max(372,py-10),'#ffd166',12,'center');
  }
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);
})();
</script>
"""
