"""Generate conforming FLAC3D native mesh and face tagging commands. Python 3, stdlib only."""
import math, pathlib, json
P=pathlib.Path(__file__).resolve().parent
# Geometry: X transverse, Y axial, Z vertical. Ground z=0.
H=110.; W=80.; B=80.; L=1.; ri=7.50; ds=.02; r0=8.; N=96; NC=4; NR=30; NY=2
assert N%8==0 and 0<ri+ds<r0<min(H,W,B)
# Include exact rectangle corner directions, with equal angular counts per side.
# Start from east mid-side, corners and cardinal axes.
anchors=[0,math.atan2(H,W),math.pi/2,math.pi-math.atan2(H,W),math.pi,math.pi+math.atan2(B,W),1.5*math.pi,2*math.pi-math.atan2(B,W),2*math.pi]
ang=[a+(b-a)*j/(N//8) for a,b in zip(anchors,anchors[1:]) for j in range(N//8)]
# Core: concentric rings ending at concrete inner face. Steel is mechanical shell, no steel zones.
rwall=ri+ds
rings=[rwall*i/8 for i in range(1,9)]+[rwall+(r0-rwall)*i/NC for i in range(1,NC+1)]
# Near-wall graded radial mesh, from r0 to rectangular far boundary.
fractions=[(1.18**i-1)/(1.18**NR-1) for i in range(1,NR+1)]
coords={}; zones=[]; groups={k:[] for k in ['Core','Concrete','Rock']}; inner=[]
def gid(j,k,i): return 1+j*(1+(len(rings)+NR)*N)+(0 if k<0 else 1+k*N+i%N)
for j in range(NY+1):
 y=L*j/NY; coords[gid(j,-1,0)]=(0,y,-H)
 for i,a in enumerate(ang):
  c,s=math.cos(a),math.sin(a)
  lim=min(W/abs(c) if abs(c)>1e-12 else math.inf,(H if s>0 else B)/abs(s) if abs(s)>1e-12 else math.inf)
  for k,r in enumerate(rings+[r0+(lim-r0)*f for f in fractions]):
   coords[gid(j,k,i)]=(r*c,y,-H+r*s)
def add(kind,ids,group):
 z=len(zones)+1; zones.append((kind,z,ids)); groups[group].append(z); return z
for j in range(NY):
 for i in range(N):
  # Native W6 order: 1,2,3,4,5,6; extrusion along local axis 2.
  add('W6',[gid(j,-1,0),gid(j,0,i),gid(j+1,-1,0),gid(j,0,i+1),gid(j+1,0,i),gid(j+1,0,i+1)],'Core')
  for k in range(len(rings)+NR-1):
   a=lambda jj,kk,ii:gid(jj,kk,ii)
   ids=[a(j,k,i),a(j,k+1,i),a(j+1,k,i),a(j,k,i+1),a(j+1,k+1,i),a(j+1,k,i+1),a(j,k+1,i+1),a(j+1,k+1,i+1)]
   group='Core' if k<7 else ('Concrete' if k<7+NC else 'Rock')
   z=add('B8',ids,group)
   if k==7: inner.append((z,i,j))
# Test local handedness and cross-section areas.
def det(a,b,c): return a[0]*(b[1]*c[2]-b[2]*c[1])-a[1]*(b[0]*c[2]-b[2]*c[0])+a[2]*(b[0]*c[1]-b[1]*c[0])
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
assert all(det(*(sub(coords[n],coords[ids[0]]) for n in ids[1:4]))>0 for _,_,ids in zones)
with (P/'cavern.f3grid').open('w') as f:
 f.write('* CAES conforming mesh\n')
 for n,p in coords.items():f.write('G %d %.12g %.12g %.12g\n'%(n,*p))
 for kind,z,ids in zones:f.write('Z %s %d %s\n'%(kind,z,' '.join(map(str,ids))))
 for name,ids in groups.items():
  f.write('ZGROUP '+name+'\n')
  for k in range(0,len(ids),24):f.write(' '.join(map(str,ids[k:k+24]))+'\n')
with (P/'mesh_tags.fis').open('w') as f:
 f.write('fish define tag_wall\n')
 for z,i,j in inner:
  f.write("    zone.face.group(zone.find(%d),3,'WallSlot') = 'InnerWall'\n"%z)
 f.write('end\n[tag_wall]\n')
# Standalone geometry constants for FLAC files.
(P/'geometry_parameters.fis').write_text('fish define geometry_parameters\n'+''.join('    global %s = %.12g\n'%x for x in [('depth',H),('half_width',W),('bottom_depth',-H-B),('slice_length',L),('inner_radius',ri),('wall_radius',rwall),('exc_radius',r0)])+'end\n[geometry_parameters]\n')
(P/'mesh_info.json').write_text(json.dumps({'nodes':len(coords),'zones':len(zones),'groups':{k:len(v) for k,v in groups.items()},'wall_faces':len(inner),'geometry':{'H':H,'W':W,'B':B,'L':L,'ri':ri,'r0':r0,'N':N,'NC':NC,'NR':NR,'NY':NY}},indent=2))
print((P/'mesh_info.json').read_text())
with (P/'liner_axes.dat').open('w') as f:
 for i,a in enumerate(ang):
  x,z=rwall*math.cos(a),-H+rwall*math.sin(a)
  # local y = global axial, local z points toward cavity; tangential x follows.
  rr='range position-x %.10g %.10g position-z %.10g %.10g'%(x-1e-5,x+1e-5,z-1e-5,z+1e-5)
  f.write('structure node system-local y (0,1,0) z (%.12g,0,%.12g) %s\n'%(-math.cos(a),-math.sin(a),rr))
 f.write('structure node fix system-local\nstructure node initialize velocity (0,0,0)\nstructure node initialize velocity-rotational (0,0,0)\nstructure node fix velocity-y rotation-x rotation-z\n')
with (P/'rock_wall_tags.fis').open('w') as f:
 f.write('fish define tag_rock_wall\n')
 for _,z,ids in zones:
  if z in groups['Rock'] and all(abs(math.hypot(coords[n][0],coords[n][2]+H)-r0)<1e-7 for n in [ids[j] for j in (0,2,3,5)]):
   f.write("    zone.face.group(zone.find(%d),3,'WallSlot') = 'RockWall'\n"%z)
 f.write('end\n[tag_rock_wall]\n')
