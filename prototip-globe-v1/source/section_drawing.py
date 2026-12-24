"""Section through the middle of the assembled lamp, cable at the right (back). Writes ../pictures/section.png"""
import os
import numpy as np, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import globe_parts as P
HERE = os.path.dirname(os.path.abspath(__file__))
fig, ax = plt.subplots(figsize=(10, 8.6), dpi=130); ax.set_aspect('equal'); ax.axis('off'); fig.patch.set_facecolor('white')
def cut(m, colour, edge='#3a332c', z=3, lw=.6):
    # turn x = 0 into the drawing plane: across = y, up = z
    for poly in [m.rotate((0, 0, -90)).rotate((-90, 0, 0)).slice(0.0)]:
        path = []; codes = []
        for c in poly.to_polygons():
            c = np.asarray(c); path += [*c, c[0]]; codes += [1] + [2] * (len(c) - 1) + [79]
        from matplotlib.path import Path; from matplotlib.patches import PathPatch
        if path: ax.add_patch(PathPatch(Path(np.array(path), codes), fc=colour, ec=edge, lw=lw, zorder=z))
cut(P.PARTS['base'], '#B98A5A'); cut(P.PARTS['shade'], '#F1EADC'); cut(P.PARTS['bottom_plate'], '#8E6642'); cut(P.PARTS['bulb_holder'], '#9DB0B8')
cut(P.socket, '#555555', z=2); cut(P.bulb, '#FFE9A8', z=2)
neck = P.cyl(11, P.SHELF + P.SOCK_H, P.globe_z - 14); cut(neck, '#FFE9A8', z=1)
z0 = P.PLATE_Z + 3; r = P.SCREW_R
ax.add_patch(plt.Rectangle((-r - 1.5, z0), 3, 20, fc='#2b2b2b', zorder=6)); ax.add_patch(plt.Rectangle((-r - 2.75, z0 - 3), 5.5, 3, fc='#2b2b2b', zorder=6))
c = P.CABLE / 2; yc = P.top + c
ax.plot([0, 0, 6, 100, 140], [P.SHELF, 16, yc, yc, 3.3], color='#1d1d1d', lw=6.5, solid_capstyle='round', solid_joinstyle='round', zorder=2.5)
ax.plot([-135, 150], [0, 0], color='#999', lw=1)
def say(t, xy, at, ha='left'): ax.annotate(t, xy, at, ha=ha, va='center', fontsize=11, color='#222', arrowprops=dict(arrowstyle='-', color='#777', lw=.9), zorder=9)
say('Abajur, PLA alb', (92, 150), (118, 178)); say('Bec LED E14, glob 45 mm,\ncel mult 4 W', (16, 132), (118, 142))
say('Suport de bec,\nPETG', (-15.5, 52), (-78, 78)); say('Soclu', (101, 44), (126, 62)); say('Cablul iese prin spate', (122, 6), (118, 26))
say('Placa de jos, scoasă\ncu 3 șuruburi M3 x 20', (-48, 8), (-140, -14), 'left')
ax.annotate('', (-122, 0), (-122, 214), arrowprops=dict(arrowstyle='<->', color='#777')); ax.text(-126, 120, '214 mm', rotation=90, va='center', ha='right', fontsize=11, color='#444')
ax.annotate('', (-109, 226), (109, 226), arrowprops=dict(arrowstyle='<->', color='#777')); ax.text(0, 231, 'cel mult 219 mm', ha='center', fontsize=11, color='#444')
ax.set_xlim(-148, 190); ax.set_ylim(-26, 242)
fig.savefig(HERE + '/../pictures/section.png', bbox_inches='tight', pad_inches=.15)
