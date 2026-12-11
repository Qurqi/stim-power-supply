#!/usr/bin/env python3
"""Simplified 3D models (VRML) for parts that have no usable model.

Each model is built from boxes and cylinders in the footprint's own frame (mm, origin = footprint
origin, z up from the board surface), so it is attached with offset 0, rotation 0, scale 1.
KiCad reads VRML in units of 0.1 inch, so coordinates are written in mm / 2.54, and footprint y
(down on screen) becomes model y (up), so y is negated.

Dimensions and where they came from:
  Coilcraft DA2034 (T1, T2)  Coilcraft doc 510-2: body 30.0 x 20.57 mm, 11.43 mm tall, 12 gull-wing
                             leads at 3.0 mm pitch, lead tips 24.6 mm apart.
  Littelfuse MINI FL1 holder Littelfuse datasheet rev 111616: body 14.2 x 6 mm, 20 mm tall.
  (F1, F2)                   Fuse not drawn.
  Legion RT-S02 rocker (SW1) DESIGN.md (manufacturer drawing): bezel 23 mm, 16.5 mm above the board;
                             LCSC: body 20.2 mm. Rocker colour assumed red.
  AMASS XT30PW-M (J1)        AMASS spec V1.2: housing 9.0 mm deep, 9.9 mm wide, 13.3 mm across the
                             ears, 13.95 mm including the rear legs. Height ~7 mm read off the drawing (approx).
  Molex 43650-0300 (J3)      Scaled from the vendor 43650-0203 model in this folder: width 3n + 3.66 mm,
                             depth 9.9 mm, 5.06 mm above the board.
  WSON-12 3x2 (U1)           Package outline: 3.0 x 2.0 x 0.75 mm.
  Keystone 5000 (TP1-TP10)   Loop shape from KiCad's Keystone 5005 model; height 5.0 mm is an ESTIMATE
                             (the 5000 drawing was not available).

Run: python3 make_simple_models.py   (writes the .wrl files next to this script)
"""
import math
import os

OUT = os.path.dirname(os.path.abspath(__file__))
K = 1 / 2.54  # mm -> VRML units (0.1 inch)

COL = {
    'black': (0.08, 0.08, 0.08), 'ferrite': (0.30, 0.30, 0.32), 'tin': (0.82, 0.82, 0.85),
    'gold': (0.85, 0.65, 0.20), 'yellow': (0.95, 0.75, 0.10), 'natural': (0.92, 0.91, 0.86),
    'red': (0.80, 0.08, 0.08), 'copper': (0.72, 0.45, 0.20), 'white': (0.95, 0.95, 0.95),
}


class Model:
    def __init__(self):
        self.shapes = []  # (colour, vertices, faces)

    def box(self, x0, x1, y0, y1, z0, z1, col):
        x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
        v = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
        f = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
        self.shapes.append((col, v, f))

    def cyl(self, cx, cy, r, z0, z1, col, n=40):
        v = []
        for z in (z0, z1):
            for i in range(n):
                a = 2 * math.pi * i / n
                v.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
        f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
        f += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        self.shapes.append((col, v, f))

    def write(self, name):
        out = ['#VRML V2.0 utf8', '# %s - simplified model, see make_simple_models.py' % name]
        for col, v, f in self.shapes:
            r, g, b = COL[col]
            pts = ', '.join('%.4f %.4f %.4f' % (x * K, -y * K, z * K) for x, y, z in v)
            # faces are wound outward in footprint coordinates; negating y mirrors them, so reverse the order
            idx = ', '.join(', '.join(str(i) for i in reversed(face)) + ', -1' for face in f)
            out.append('Shape { appearance Appearance { material Material { diffuseColor %.3f %.3f %.3f '
                       'specularColor 0.2 0.2 0.2 shininess 0.3 } }\n  geometry IndexedFaceSet { solid FALSE '
                       'coord Coordinate { point [ %s ] } coordIndex [ %s ] } }' % (r, g, b, pts, idx))
        path = os.path.join(OUT, name + '.wrl')
        open(path, 'w').write('\n'.join(out) + '\n')
        print('wrote', path)


def da2034():
    m = Model()
    m.box(-15.0, 15.0, -10.285, 10.285, 0.4, 3.4, 'black')        # bobbin base
    m.box(-10.5, 10.5, -8.5, 8.5, 3.4, 11.43, 'ferrite')          # core
    m.box(-12.0, 12.0, -7.0, 7.0, 3.4, 9.0, 'copper')             # winding showing past the core
    for side in (-1, 1):
        for i in range(6):
            y = -7.5 + 3.0 * i
            m.box(side * 11.0, side * 12.3, y - 0.635, y + 0.635, 0.0, 0.25, 'tin')   # foot on the pad
            m.box(side * 11.0, side * 11.3, y - 0.635, y + 0.635, 0.0, 2.03, 'tin')   # lead up into the body
    m.cyl(-13.5, -8.5, 0.6, 3.4, 3.45, 'white')                   # pin 1 dot
    m.write('Coilcraft_DA2034_simple')


def mini_fl1():
    m = Model()
    yc = 0.46                                                       # body centre in the footprint (F.Fab)
    m.box(-7.1, 7.1, yc - 3.0, yc + 3.0, 0.0, 15.6, 'black')
    m.box(-6.6, 6.6, yc - 2.6, yc + 2.6, 15.6, 20.0, 'black')      # upper section
    m.box(-2.0, 2.0, yc - 1.2, yc + 1.2, 19.9, 20.05, 'ferrite')   # fuse slot
    for x in (-3.905, 3.905):
        m.box(x - 0.8, x + 0.8, -0.3, 0.3, -1.1, 0.0, 'tin')        # terminals
    m.write('Fuseholder_Littelfuse_MINI_FL1_simple')


def rt_s02():
    m = Model()
    m.cyl(0, 0, 10.1, 0.5, 13.0, 'black')                          # body, 20.2 mm
    m.cyl(0, 0, 11.5, 13.0, 15.0, 'black')                         # bezel, 23 mm
    m.box(-7.0, 7.0, -8.0, 8.0, 15.0, 16.5, 'red')                 # rocker
    m.box(-7.0, 0.0, -8.0, 8.0, 16.2, 16.5, 'red')                 # raised half (ON side)
    for x in (-7.0, 0.0, 7.0):
        m.box(x - 0.4, x + 0.4, -2.4, 2.4, -3.5, 0.5, 'tin')        # 0.8 x 4.8 mm tabs
    m.write('SW_Rocker_Legion_RT-S02_simple')


def xt30pw():
    m = Model()
    xc = -2.5                                                       # midway between the two contacts
    m.box(xc - 4.95, xc + 4.95, -13.6, -4.6, 0.3, 7.0, 'yellow')    # housing, mating face at -y (board edge)
    m.box(xc - 6.65, xc + 6.65, -11.0, -9.0, 0.3, 1.5, 'yellow')    # ears with the pegs
    for x in (xc - 5.5, xc + 5.5):
        m.cyl(x, -10.0, 0.45, -1.5, 0.3, 'yellow')                   # pegs
    for x in (0.0, -5.0):
        m.cyl(x, -13.65, 1.2, 2.8, 4.6, 'gold')                      # contact ends in the mating face
        m.box(x - 0.9, x + 0.9, -4.6, 0.6, 3.0, 4.6, 'gold')         # rear legs
        m.box(x - 0.9, x + 0.9, -0.6, 0.6, -2.0, 4.6, 'gold')        # bent down into the board
    m.write('AMASS_XT30PW-M_simple')


def microfit_43650(n):
    m = Model()
    w = 3.0 * n + 3.66
    xc = 3.0 * (n - 1) / 2
    m.box(xc - w / 2, xc + w / 2, -9.4, 0.5, 0.0, 5.06, 'natural')
    for i in range(n):
        x = 3.0 * i
        m.box(x - 1.2, x + 1.2, -9.5, -9.3, 1.0, 4.2, 'black')       # contact cavities
        m.box(x - 0.32, x + 0.32, -0.32, 0.32, -3.3, 2.0, 'tin')     # tails
    m.cyl(3.0 * (n - 1) / 2, -4.32, 1.4, -2.0, 0.0, 'natural')       # locating peg
    m.write('Molex_Micro-Fit_3.0_43650-%02d00_simple' % n)


def wson12():
    m = Model()
    m.box(-1.0, 1.0, -1.5, 1.5, 0.0, 0.75, 'black')
    for i in range(6):
        y = -1.25 + 0.5 * i
        for x0, x1 in ((-1.0, -0.75), (0.75, 1.0)):
            m.box(x0, x1, y - 0.125, y + 0.125, -0.01, 0.2, 'tin')
    m.cyl(-0.6, -1.1, 0.15, 0.75, 0.77, 'white')                    # pin 1 dot
    m.write('WSON-12-1EP_3x2mm_simple')


def keystone_5000():
    m = Model()
    h, t = 5.0, 0.8
    m.box(-0.4, 0.4, -t / 2, t / 2, -1.6, h, 'red')                 # leg into the hole
    m.box(-0.97, 1.59, -t / 2, t / 2, h - t, h, 'red')              # top of the loop
    m.box(0.79, 1.59, -t / 2, t / 2, h - 3.0, h, 'red')             # loop side
    m.write('TestPoint_Keystone_5000_simple')


if __name__ == '__main__':
    da2034(); mini_fl1(); rt_s02(); xt30pw(); microfit_43650(3); wson12(); keystone_5000()
