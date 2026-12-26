"""Bake an angular UV strip using the front, rear and orthogonal profile references."""
from pathlib import Path
import bpy
import numpy as np

W, H = 1024, 2304
U0, U1, V0 = 12, 1012, 1548


def head_outline(y, male):
    if male:
        keys = [20,26,39,60,84,103,119,135,151,162,178,193,203,212]
        radii = [12,34,54,69,77,79,71,68,62,56,51,48,47,47]
        centre = [261,261,261,260,260,260,260,260,260,260,260,260,260,260]
    else:
        keys = [16,20,27,34,37,46,57,72,94,114,130,144,157,166,183,198,214,227,245]
        radii = [10,17,22,24,29,42,49,56,60,60,61,61,58,49,45,39,36,36,40]
        centre = [268,268,267,264,262,261,261,261,261,261,261,261,261,261,261,261,261,261,261]
    r = np.interp(y,keys,radii)
    cx = np.interp(y,keys,centre)
    return cx-r,cx+r


def photograph(pixels,x,y):
    y = np.clip(y,0,pixels.shape[0]-2)
    x = np.clip(x,0,pixels.shape[1]-2)
    i,j = x.astype(int), y.astype(int)
    fx,fy = (x-i)[:,None], (y-j)[:,None]
    return ((pixels[j,i]*(1-fx)+pixels[j,i+1]*fx)*(1-fy)
            + (pixels[j+1,i]*(1-fx)+pixels[j+1,i+1]*fx)*fy)


def bake(source, top, neck, male, tx):
    profile = bpy.data.images.load(str(Path(__file__).with_name('profiles.png')),check_existing=True)
    data = np.empty(len(profile.pixels),np.float32)
    profile.pixels.foreach_get(data)
    side = data.reshape(887,1774,4)[::-1,:,:3]
    result = np.ones((H,W,4),np.float32)
    result[:1536,:] = source
    if male:
        ys = [20,40,65,86,110,137,144,161,182,195,200,210]
        side_y = [39,112,187,270,369,460,491,550,627,674,697,722]
        ear_x,scale,back = 1274,3.54,771
    else:
        ys = [16,29,43,62,86,114,138,166,173,193,211,218,228,245]
        side_y = [31,82,117,168,244,320,399,497,524,590,669,690,711,778]
        ear_x,scale,back = 428,3.5,772
    theta = np.clip((np.arange(W)-U0)/(U1-U0),0,1)*2*np.pi
    u,v = -np.cos(theta),np.sin(theta)
    # Strip boundaries lie behind the ear. Neither eye nor lip crosses a seam.
    m = np.clip((np.abs(u)-np.where(v>0,.58,.27))/np.where(v>0,.33,.54),0,1)
    m = (m*m*(3-2*m))[:,None]
    for row in range(V0-4,V0+3*(neck+3-top)+6):
        y = np.clip((row-V0)/3+top,top,neck+2)
        a,b = head_outline(y,male)
        radius = (b-a)/2
        x = np.where(v>=0,(a+b)/2 + radius*u,back - radius*u)
        front = photograph(source[:,:,:3],x,np.full(W,y))
        dest_y = np.interp(y,ys,side_y)
        # Normalise the side projection to the local temple and neck depth.
        lateral = ear_x + v*scale*np.interp(y,[top,44,80,145,174,200,223,245],
                                          [20,50,78,86,80,69,43,39])
        if not male:
            lateral -= np.interp(y,[16,30,42,65],[160,132,61,0])
        else:
            lateral += np.interp(y,[20,42,80],[52,26,0])
        other = photograph(side,lateral,np.full(W,dest_y))
        # Ignore white beyond the hairline.
        good = np.clip((.93-other.min(axis=1))/.27,0,1)[:,None]
        front_gutter = np.clip((front.min(axis=1)-.64)/.24,0,1)[:,None]
        weight = np.maximum(m,front_gutter)*good
        result[row,:,:3] = (1-weight)*front + weight*other
    atlas = bpy.data.images.new('Leo UV' if male else 'Mila UV',width=W,height=H,alpha=False)
    atlas.pixels.foreach_set(result[::-1].ravel())
    atlas.pack()
    tx.image = atlas
