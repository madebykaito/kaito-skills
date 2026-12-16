"""A parametric trefoil in a studio environment, drawn with CPU triangles."""
import numpy as np
import skia

def geometry(rings=160, sides=48):
    u = np.arange(rings) * (2 * np.pi / rings)
    v = np.arange(sides) * (2 * np.pi / sides)
    r = 1 + .44 * np.cos(3 * u)
    spine = np.stack([r*np.cos(2*u), r*np.sin(2*u), .51*np.sin(3*u)], axis=1)
    tangent = np.roll(spine, -1, 0) - np.roll(spine, 1, 0)
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
    side = np.cross(tangent, [0, 0, 1])
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    up = np.cross(tangent, side)
    normals = side[:,None,:]*np.cos(v)[None,:,None] + up[:,None,:]*np.sin(v)[None,:,None]
    vertices = spine[:,None,:] + .326 * normals
    ids = np.arange(rings*sides).reshape(rings, sides)
    a, b = ids.ravel(), np.roll(ids, -1, 0).ravel()
    c = np.roll(ids, -1, 1).ravel()
    d = np.roll(ids, (-1, -1), (0, 1)).ravel()
    faces = np.vstack([np.column_stack([a, b, d]), np.column_stack([a, d, c])])
    return vertices.reshape(-1, 3), normals.reshape(-1, 3), faces

VERTS, NORMALS, FACES = geometry()

def rotation(a, b, c):
    x, y, z = np.cos([a, b, c])
    i, j, k = np.sin([a, b, c])
    return (np.array([[z,-k,0],[k,z,0],[0,0,1]]) @
            np.array([[y,0,j],[0,1,0],[-j,0,y]]) @
            np.array([[1,0,0],[0,x,-i],[0,i,x]]))

def draw(canvas, t, radius, accent, spin):
    rot = rotation(.32*np.sin(2*t), .45*np.cos(1.7*t)+spin, t*.86)
    p = VERTS @ rot.T
    n = NORMALS @ rot.T
    # An orthographic view lets the reflection be evaluated per vertex.
    rx, ry, rz = (2 * n[:,2:3] * n - [0, 0, 1]).T
    band = ry + .23*rx + .13*np.sin(3*rz + t)
    light = .12 + .16*(1-ry)
    for center, width, gain in [(-.62,.15,.68), (-.2,.055,.78), (.48,.23,.8)]:
        light += gain * np.exp(-((band-center)/width)**4)
    light += .67*np.exp(-((rx-.58)/.095)**4)
    rgb = light[:,None]*[.96, .99, 1.03]
    tint = np.clip((-rz-.03)*1.8, 0, .9)[:,None]
    rgb = rgb*(1-tint) + tint*(np.array(accent)/255 + .07)
    rgb *= (.81 + .16*p[:,2:3])
    rgb += .28*(1-np.abs(n[:,2:3]))**3
    r, g, b = np.uint32(np.clip(rgb*255,0,255)).T
    colors = 0xff000000 | (r<<16) | (g<<8) | b
    # Front faces sorted back to front. For intersecting models use a depth buffer.
    front = FACES[n[FACES,2].mean(1)>0]
    order = np.argsort(p[front,2].mean(1))
    positions = [skia.Point(x,y) for x,y in (p[:,:2]*(radius/1.76)).tolist()]
    mesh = skia.Vertices.MakeCopy(skia.Vertices.kTriangles_VertexMode,
        positions, None, colors.tolist(), front[order].ravel().tolist())
    canvas.drawVertices(mesh, skia.Paint(AntiAlias=True,Color=skia.ColorWHITE), skia.BlendMode.kDst)
