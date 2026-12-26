"""Generate original project VFX masks and non-musical sound effects and extract
generated icon sheet. Deterministic, no external content. Usage: Python 3,
Pillow, NumPy, SciPy. Icon sheet is original ImageGen output preserved in Source.
"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from scipy import signal,ndimage
import hashlib, json, wave, math
BASE=Path(__file__).resolve().parents[1]
OUT=BASE/'Export'; MAN=BASE/'Manifest'; PRE=BASE/'Preview'
for p in (OUT/'Icons',OUT/'VFX',OUT/'Audio',MAN,PRE): p.mkdir(parents=True,exist_ok=True)
rec={'schemaVersion':1,'kitVersion':'Stage23-v01','description':'Original game-ready presentation sprites, VFX alpha masks and short non-musical audio effects. Unity importer and gameplay validation pending.','icons':[],'vfx':[],'audio':[]}
def record(path,**extras):return {'path':str(path.relative_to(BASE)),'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),**extras}
ICONS=[
('Icon_IronSword','eq.weapon.iron_sword01','Iron Sword','equipment'),
('Icon_RustCleaver','eq.weapon.rust_cleaver01','Rust Cleaver','equipment'),
('Icon_LeatherArmor','eq.armor.leather01','Leather Armor','equipment'),
('Icon_BronzeArmor','eq.armor.bronze01','Bronze Armor','equipment'),
('Icon_CopperAmulet','eq.accessory.copper_amulet01','Copper Amulet','equipment'),
('Icon_JadeCharm','eq.accessory.jade_charm01','Jade Charm','equipment'),
('Icon_SkillStrike','skill.player.strike','Q Strike','skill'),
('Icon_SkillWhirl','skill.player.whirl','E Whirl','skill'),
('Icon_GoldPickup','pickup.gold','Gold','pickup'),
('Icon_Experience','pickup.experience','Experience','pickup'),
('Icon_HealthPotion','pickup.health_potion','Potion','pickup')]
def cut_icons():
 im=Image.open(BASE/'Source'/'IconAtlas_Original.png').convert('RGBA')
 a=np.array(im)
 assert a[...,3].min()<168 and a[...,3].max()>238,'source must have real transparency'
 w,h=im.size
 for i,(name,aid,label,cat) in enumerate(ICONS):
  col,row=i%4,i//4
  cell=im.crop((round(w*col/4),round(h*row/3),round(w*(col+1)/4),round(h*(row+1)/3)))
  raw=np.array(cell); alpha=raw[...,3].astype(float)
  # ImageGen supplies real translucency but added faint pale presentation haze/grid.
  # Remap the supplied alpha only, separating opaque object artwork from haze.
  # Keep all substantial disconnected components (ability fragments and star shards).
  alpha=np.clip((alpha-168)/(238-168),0,1)
  alpha=alpha*alpha*(3-2*alpha)
  mask=alpha>.015;labels,count=ndimage.label(mask)
  sizes=np.bincount(labels.ravel());keep=sizes>=32;keep[0]=False
  edge_labels=np.unique(np.concatenate([labels[0],labels[-1],labels[:,0],labels[:,-1]]));keep[edge_labels]=False
  alpha*=keep[labels]
  raw[...,3]=np.round(alpha*255).astype(np.uint8)
  raw[raw[...,3]==0,:3]=0
  cell=Image.fromarray(raw);alpha=raw[...,3]
  bbox=Image.fromarray(np.where(alpha>12,255,0).astype(np.uint8)).getbbox()
  if bbox is None: raise ValueError('empty icon '+name)
  cell=cell.crop(bbox)
  # Padding that keeps all visible soft edges and fine painterly silhouette. 
  # No stretching or distortion. Transparent RGB cleared for predictable import.
  cell.thumbnail((224,224),Image.Resampling.LANCZOS)
  o=Image.new('RGBA',(256,256));o.alpha_composite(cell,((256-cell.width)//2,(256-cell.height)//2))
  z=np.array(o);z[z[...,3]==0,:3]=0;o=Image.fromarray(z)
  path=OUT/'Icons'/(name+'.png');o.save(path,optimize=True)
  p=np.asarray(o);assert p.shape==(256,256,4) and p[...,3].min()==0 and p[...,3].max()==255
  assert np.all(p[[0,-1],:,3]==0) and np.all(p[:,[0,-1],3]==0)
  rec['icons'].append(record(path,assetId=aid,displayName=label,category=cat,width=256,height=256,rgba=True,spritePivot=[.5,.5],alphaCoverage=round(float((p[...,3]>12).mean()),5),sourceCell=[col,row],alphaProcessing='ImageGen true alpha remapped 168..238 to erase pale presentation haze/grid; retained substantial separated components',importHints={'textureType':'Sprite','spriteMode':'Single','alphaIsTransparency':True,'mipMap':False,'filterMode':'Bilinear','wrapMode':'Clamp','spritePixelsPerUnit':100}))
# VFX grayscale alpha masks: authored analytic shapes for smooth controllable 
# runtime tinting. Oversample 2x and preserve exact center/padding.
N=512
y,x=np.mgrid[:N,:N];X=(x-(N-1)/2)/(N/2);Y=((N-1)/2-y)/(N/2)
R=np.hypot(X,Y);A=np.arctan2(Y,X)
def smoothstep(lo,hi,v):
 t=np.clip((v-lo)/(hi-lo),0,1);return t*t*(3-2*t)
def gauss(v,s):return np.exp(-0.5*(v/s)**2)
def wrap(a):return (a+np.pi)%(2*np.pi)-np.pi
def save_mask(name,aid,alpha,label,tint,**meta):
 alpha=np.clip(alpha,0,1);alpha*=1-smoothstep(.91,.98,R)
 rgb=np.ones((N,N,4),dtype=np.uint8)*255;rgb[...,3]=np.round(alpha*255).astype(np.uint8)
 im=Image.fromarray(rgb).resize((256,256),Image.Resampling.LANCZOS)
 z=np.array(im); z[...,:3]=255 # even transparent pixels stay white; avoid dark halo
 im=Image.fromarray(z)
 path=OUT/'VFX'/(name+'.png');im.save(path,optimize=True)
 a=z[...,3];assert a.max()>210 and a.min()==0 and np.all(a[[0,-1],:]==0) and np.all(a[:,[0,-1]]==0)
 rec['vfx'].append(record(path,assetId=aid,displayName=label,width=256,height=256,rgba=True,mask='white RGB, soft alpha',suggestedTint=tint,alphaCoverage=round(float((a>12).mean()),5),spritePivot=[.5,.5],importHints={'textureType':'Sprite','alphaIsTransparency':True,'mipMap':False,'filterMode':'Bilinear','wrapMode':'Clamp'},**meta))
def build_vfx():
 # Crisp central burst and long asymmetric impact rays; not an image of blades.
 alpha=gauss(R,.09)*.98+gauss(R,.19)*.43
 for i,(ang,length,width) in enumerate([(.11,.67,.055),(1.1,.56,.044),(2.18,.80,.052),(3.28,.49,.038),(4.38,.63,.046),(5.45,.80,.044)]):
  aa=wrap(A-ang)
  alpha+=gauss(aa,width+(.018*R))*(1-smoothstep(length*.52,length,R))*smoothstep(.04,.14,R)*.87
 alpha+=gauss(R-.13,.024)*.24
 save_mask('VFX_ImpactFlash','vfx.impact.flash',alpha,'Impact Flash','#FFE0A2',durationSeconds=.16)
 # Tapered crescent arc, separate trailing hairline and painterly tapered endpoints.
 a=wrap(A-.26);win=1-smoothstep(1.22,1.64,np.abs(a));rad=.54+.092*np.sin(a*.85)
 width=.11*(1-smoothstep(.48,1.63,np.abs(a)))+.014
 v=gauss(R-rad,width*.45)*win
 v+=gauss(R-(rad-.12),.015)*win*.38*(.65+.35*np.cos(a))
 v+=gauss(R-(rad+.14),.013)*win*.24
 save_mask('VFX_SlashArc','vfx.skill.strike.arc',v,'Slash Arc','#FFC06A',durationSeconds=.24,orientation='crescent opens left, sweep tip +Y')
 # Two balanced spiral swaths and thin tapered trails for spin attack.
 a1=wrap(A-4.2*R);a2=wrap(A-4.2*R-np.pi)
 env=smoothstep(.07,.28,R)*(1-smoothstep(.72,.93,R))
 w=.27*(1-R)+.075
 v=(gauss(a1,w)+gauss(a2,w))*env
 v+=.30*(gauss(wrap(a1+.42),.087)+gauss(wrap(a2+.42),.087))*env
 v+=.20*gauss(R-.79,.016)
 save_mask('VFX_WhirlSwirl','vfx.skill.whirl.swirl',v,'Whirl Swirl','#70DCD6',durationSeconds=.56,rotationHint='clockwise or counterclockwise')
 # Warning circumference: analytically guaranteed circular, exact centered alpha.
 main=gauss(R-.78,.018)
 inner=gauss(R-.715,.009)*.58
 hatch=(.5+.5*np.cos(32*A))**8*gauss(R-.68,.024)*.48
 glow=gauss(R-.78,.052)*.24
 v=main+inner+hatch+glow
 save_mask('VFX_BossWarningRing','vfx.boss.warning.ring',v,'Boss Warning','#FF7043',diameterNormalized=.78,warningRadiusRule='Texture square world size = 2*gameplay radius / 0.78; ring centerline matches gameplay radius. Set ground decal/quad centered in XZ; warning mask does not drive damage.',durationSeconds=1.0)
# Original short non-musical sound effects, physically-inspired synthesis from 
# filtered noises, impulse-resonance, and time-domain envelopes; no samples,
# no music and no reference to existing performances or compositions.
SR=44100; rng=np.random.default_rng(41206)
def times(d): return np.arange(round(d*SR),dtype=float)/SR
def noise(t,lo=25,hi=18000,shape=None):
 n=rng.normal(0,1,len(t))
 filt=signal.butter(2,[lo,hi],btype='bandpass',fs=SR,output='sos')
 z=signal.sosfilt(filt,n)
 z=z/(np.std(z)+1e-12)
 return z if shape is None else z*shape
def expdec(t,tau):return np.exp(-t/tau)
def transient(t,attack=.004,decay=.1):return (1-np.exp(-t/max(attack,1e-5)))*np.exp(-t/max(decay,1e-5))
def strike_modes(t,fs,taus,amps=None):
 if amps is None:amps=1/np.sqrt(np.arange(1,len(fs)+1))
 return sum(a*np.sin(2*np.pi*f*t)*np.exp(-t/tau) for f,tau,a in zip(fs,taus,amps))
def thump(t,base=85):
 f=base+150*np.exp(-t/.023)
 ph=np.cumsum(f)*2*np.pi/SR
 return .7*np.sin(ph)*transient(t,.002,.043)+.36*noise(t,35,200,transient(t,.003,.065))
def put(dst,t0,src,g=1):
 i=int(t0*SR);n=min(len(dst)-i,len(src))
 if n>0:dst[i:i+n]+=g*src[:n]
def sweep(t,start,end):
 u=t/max(t[-1],1/SR)
 a=np.sin(np.pi*u)**1.5
 # broad-band filtered airflow layers crossing with a hollow low component.
 low=noise(t,180,850);mid=noise(t,850,3000);high=noise(t,2600,9000)
 return a*(.40*low*(1-u)+.44*mid+.25*high*u)+.16*start*noise(t,300,1700)*a*(1-u)+.10*end*noise(t,2200,6500)*a*u
def sfx_wave(kind):
 if kind=='Footstep':
  t=times(.17);w=thump(t,95)*.7+noise(t,250,1600,transient(t,.001,.018))*.45+noise(t,2300,6800,transient(t,.006,.043))*.20
 elif kind=='SwordSwing':
  t=times(.27);w=sweep(t,1,1)*.84
 elif kind=='Hit':
  t=times(.22);w=.53*thump(t,112)+.38*noise(t,900,5700,transient(t,.001,.026))+.19*strike_modes(t,[1170,2177,3329,5203],[.09,.065,.039,.025])
 elif kind=='Death':
  t=times(.52);w=np.zeros_like(t)
  t1=times(.23);put(w,.035,noise(t1,100,900,transient(t1,.011,.072))*.42+noise(t1,1400,4400,transient(t1,.005,.046))*.21)
  t2=times(.31);put(w,.165,thump(t2,69)*.8+noise(t2,100,700,transient(t2,.002,.12))*.38)
  t3=times(.12);put(w,.30,noise(t3,650,3200,transient(t3,.005,.04))*.24)
 elif kind=='SkillStrike':
  t=times(.36);w=np.zeros_like(t);put(w,0,sweep(times(.25),1.2,.7)*.67)
  q=times(.17);put(w,.16,.8*thump(q,100)+.46*noise(q,800,4800,transient(q,.001,.035))+.25*strike_modes(q,[1517,2711,4159,5761],[.09,.05,.035,.022]))
 elif kind=='SkillWhirl':
  t=times(.69);w=np.zeros_like(t)
  for i in range(3):put(w,.15*i,sweep(times(.35),1.1,.9)*(1-.16*i))
  w+=.21*noise(t,250,700,np.sin(np.pi*t/.69)**1.2)
 elif kind=='LootPickup':
  t=times(.22);w=.17*noise(t,3500,9400,transient(t,.001,.028))+.36*strike_modes(t,[2139,3361,4713,7799],[.07,.059,.043,.033])
  # Two small loose coin taps, an irregular mechanical clatter not a melody.
  q=times(.10);put(w,.045,.22*strike_modes(q,[2670,4241,6283],[.037,.029,.016])+.1*noise(q,2200,9800,transient(q,.002,.022)))
 elif kind=='BossTelegraph':
  t=times(.88);u=t/.88
  w=(noise(t,80,285)*.59+noise(t,420,1200)*.22+noise(t,1500,3500)*.12)*(np.sin(np.pi*u)**.85)*(.55+.45*u)
  w*=.76+.24*np.sin(2*np.pi*(6*t+3*t*t))
 elif kind=='BossImpact':
  t=times(.58);w=np.zeros_like(t)
  q=times(.40);put(w,0,1.08*thump(q,48)+.59*noise(q,40,320,transient(q,.001,.145))+.3*noise(q,220,1350,transient(q,.002,.073)))
  for delay,g in [(.11,.28),(.16,.23),(.23,.16),(.31,.095)]:
   q=times(.14);put(w,delay,noise(q,950,4100,transient(q,.001,.044)),g)
 else:raise ValueError(kind)
 return w
def audio_output(name,aid,purpose,peakdb):
 w=sfx_wave(name);w=np.nan_to_num(w)
 # short universal safety fades and remove DC. No clipping; final normalized 
 # amplitude conservative so simultaneous game sounds can be mixed.
 w=w-np.mean(w);n=len(w)
 attack=min(128,n//6);release=min(int(SR*.016),n//5)
 w[:attack]*=np.linspace(0,1,attack);w[-release:]*=np.linspace(1,0,release)
 w*=10**(peakdb/20)/(np.max(np.abs(w))+1e-12)
 pcm=np.round(w*32767).astype('<i2')
 p=OUT/'Audio'/('SFX_'+name+'.wav')
 with wave.open(str(p),'wb') as f:f.setnchannels(1);f.setsampwidth(2);f.setframerate(SR);f.writeframes(pcm.tobytes())
 with wave.open(str(p),'rb') as f:
  assert (f.getnchannels(),f.getsampwidth(),f.getframerate(),f.getnframes())==(1,2,SR,n)
  z=np.frombuffer(f.readframes(n),'<i2').astype(float)/32768
 peak=float(np.max(np.abs(z)));rms=float(np.sqrt(np.mean(z*z)));dc=float(z.mean())
 assert 0.05<peak<.95 and rms>.009 and abs(dc)<.007 and abs(z[0])<.0001 and abs(z[-1])<.0001 and np.count_nonzero(np.abs(z)>=.999)==0
 rec['audio'].append(record(p,assetId=aid,displayName=name,purpose=purpose,sampleRate=SR,channels=1,format='PCM16 WAV',durationSeconds=round(n/SR,5),peakDbFS=round(20*np.log10(peak),2),rmsDbFS=round(20*np.log10(rms),2),dc=round(dc,7),clippedSamples=0,originalSynthesized=True,loop=False,importHints={'loadType':'DecompressOnLoad','compressionFormat':'PCM','forceToMono':True,'normalize':False,'preloadAudioData':True}))
def build_audio():
 for args in [
 ('Footstep','sfx.character.footstep','short dirt/stone-ground step',-9),
 ('SwordSwing','sfx.weapon.swing','air-cut swing, no hit if missed',-7),
 ('Hit','sfx.combat.hit','brief metal/impact contact',-6),
 ('Death','sfx.character.death','body slump and debris',-8),
 ('SkillStrike','sfx.skill.strike','heavy single strike',-5),
 ('SkillWhirl','sfx.skill.whirl','three rapid overlapping air swishes',-7),
 ('LootPickup','sfx.loot.pickup','coin clink feedback',-8),
 ('BossTelegraph','sfx.boss.telegraph','looming non-tonal rising warning',-10),
 ('BossImpact','sfx.boss.impact','low heavy impact and gravel',-4)]:
  audio_output(*args)
def build_preview():
 font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
 def F(n):return ImageFont.truetype(font,n,index=2)
 box=260; margin=22; W=4*(box+margin)+margin; H=4*(box+margin)+105
 p=Image.new('RGB',(W,H),'#1F2529');d=ImageDraw.Draw(p)
 d.text((25,15),'SmallARPG · STAGE 2/3  |  图标 / 技能表现',font=F(30),fill='#E1CCAB')
 d.text((25,57),'原创透明图标 · 精确 Alpha 特效 · 所有图像 256×256 RGBA',font=F(20),fill='#A2B6B5')
 all_=rec['icons']+rec['vfx']; start=91
 for i,q in enumerate(all_):
  c,r=i%4,i//4;x=margin+c*(box+margin);y=start+r*(box+margin)
  d.rounded_rectangle((x,y,x+box,y+box),radius=12,fill='#343B40',outline='#8E7252',width=2)
  s=Image.open(BASE/q['path']).convert('RGBA')
  if 'suggestedTint' in q:
   tint=tuple(bytes.fromhex(q['suggestedTint'][1:]));s=Image.new('RGBA',s.size,tint+(255,));s.putalpha(Image.open(BASE/q['path']).getchannel('A'))
  s.thumbnail((226,226),Image.Resampling.LANCZOS);p.paste(s,(x+(box-s.width)//2,y+4),s)
  d.text((x+10,y+228),q['displayName'],font=F(20),fill='#E1CCAB')
 p.save(PRE/'Presentation_Review.png',optimize=True)
def finalize():
 # Every named output must be real PNG/WAV with the recorded SHA256.
 for cat,n in [('icons',11),('vfx',4),('audio',9)]:
  assert len(rec[cat])==n
  for row in rec[cat]:assert hashlib.sha256((BASE/row['path']).read_bytes()).hexdigest()==row['sha256']
 (MAN/'presentation.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2),encoding='utf8')
 report={'iconCount':11,'vfxCount':4,'audioCount':9,'totalRenderableAndAudioAssets':24,'checks':['All 15 PNG real RGBA, 256×256, nonempty alpha and transparent outside border','All 9 WAV PCM16 mono 44100Hz, short effects, no clipping, fades and DC verified','Exact SHA256 for 24 exports','Original ImageGen source and deterministic VFX/SFX script retained','No external material or music'],'unityImport':'Pending actual Unity importer verification and gameplay test.'}
 (MAN/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':
 import sys
 if '--effects-only' in sys.argv:
  build_vfx();build_audio();print('Prepared 4 VFX and 9 SFX.')
 else:
  cut_icons();build_vfx();build_audio();build_preview();finalize()
