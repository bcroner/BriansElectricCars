# SPDX-License-Identifier: AGPL-3.0-or-later
"""Draw out/test_engine.png, cut open at the cylinder's center plane (needs matplotlib and Pillow)."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
import cylinder as cy, cylinder_cad as cc, cadquery as cq, numpy as np, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from PIL import Image, ImageChops
c = cy.load()
R = cc.build(c, os.path.join(HERE, 'out'))
P=R['parts']; cut=cq.Workplane('XY').box(400,500,700,centered=(False,True,True)).translate((-400,0,100))
L=np.array([-.7,-.35,.6]); L/=np.linalg.norm(L); T=[];C=[]
for n,s in P.items():
    if n in('ports','head_water'): continue
    if n in('head','cylinder_block','crankcase','liner','piston'): s=s.cut(cut)
    for sol in s.vals():
        v,t=sol.tessellate(.6,.25); 
        if not t: continue
        V=np.array([(q.x,q.y,q.z) for q in v])[np.array(t)]
        nn=np.cross(V[:,1]-V[:,0],V[:,2]-V[:,0]); nn/=np.linalg.norm(nn,axis=1)[:,None]+1e-9
        sh=.45+.55*np.abs(nn@L); T.append(V); C.append(np.clip(np.array(to_rgb(R['colors'][n]))*sh[:,None],0,1))
fig=plt.figure(figsize=(9,11)); ax=fig.add_axes([0,0,1,1],projection='3d',proj_type='ortho')
T=np.concatenate(T); ax.add_collection3d(Poly3DCollection(T,facecolors=np.concatenate(C),edgecolors='none'))
p=T.reshape(-1,3); lo,hi=p.min(0),p.max(0); ax.set_xlim(lo[0],hi[0]);ax.set_ylim(lo[1],hi[1]);ax.set_zlim(lo[2],hi[2]);ax.set_box_aspect(hi-lo,zoom=1.0);ax.view_init(12,-158);ax.set_axis_off()
o=os.path.join(HERE, 'out', 'test_engine.png'); fig.savefig(o,dpi=110); im=Image.open(o).convert('RGB'); b=ImageChops.difference(im,Image.new('RGB',im.size,'white')).getbbox(); im.crop((b[0]-12,b[1]-12,b[2]+12,b[3]+12)).save(o)

# out/head_section.png: two flat cuts through the head and piston
fig, ax = plt.subplots(1, 2, figsize=(10, 5.2))
colors = dict(R['colors'], head='#c3ccd6', cylinder_block='#d3dae2', head_water='#3f8fc4', ports='#f0e3cf', pin='#8a8f99')
for a, x0, title in ((ax[0], 0.05, 'Between the valves'), (ax[1], 17.5, 'Through one intake and one exhaust valve')):
    plane = cq.Workplane('YZ').workplane(offset=x0).rect(400, 800).extrude(0.02)
    for n in ('cylinder_block', 'liner', 'head', 'ports', 'head_water', 'piston', 'spark_plug', 'valves', 'rod'):
        if n == 'rod' and x0 > 1:
            continue
        for sol in P[n].vals():
            cut = cq.Workplane(obj=sol).intersect(plane)
            for f in [f for s in cut.vals() for f in s.Faces() if abs(f.Center().x - x0) < 1e-4 and abs(f.normalAt().x) > 0.99]:
                v, t = f.tessellate(0.05, 0.1)
                xy = np.array([(q.y, q.z) for q in v])
                a.tripcolor(xy[:, 0], xy[:, 1], np.array(t), facecolors=np.zeros(len(t)), cmap=matplotlib.colors.ListedColormap([colors[n]]), edgecolors='face', linewidth=0.2)
    a.set(xlim=(-80, 80), ylim=(p0 := 185, p0 + 135), aspect='equal'); a.set_title(title, fontsize=11); a.set_axis_off()
for n, label in (('head', 'head'), ('head_water', 'coolant'), ('piston', 'piston'), ('ports', 'intake and exhaust ports')):
    ax[0].plot([], [], 's', color=colors[n], label=label)
fig.legend(*ax[0].get_legend_handles_labels(), loc='lower center', ncols=4, frameon=False, fontsize=10)
fig.savefig(os.path.join(HERE, 'out', 'head_section.png'), dpi=160, bbox_inches='tight')
