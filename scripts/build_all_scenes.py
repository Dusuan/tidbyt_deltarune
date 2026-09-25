#!/usr/bin/env python3
"""
Supersampled Area-Averaging Sprite Pipeline for Tidbyt (64x32)
Replaces nearest-neighbor decimation with linear-light, alpha-premultiplied
Lanczos area-averaging, preserving 100% of character features, shaded gradients,
and clean contours.

Uses uniform union bounding boxes across animation frames to guarantee zero
frame-to-frame displacement or jitter.
"""

import os
import base64
import numpy as np
from PIL import Image, ImageDraw

BG_COLOR = (18, 12, 34) # Dark World purple

FONT_3x5 = {
    'A': ['111','101','111','101','101'],
    'B': ['110','101','110','101','110'],
    'C': ['111','100','100','100','111'],
    'D': ['110','101','101','101','110'],
    'E': ['111','100','111','100','111'],
    'F': ['111','100','110','100','100'],
    'G': ['111','100','101','101','111'],
    'H': ['101','101','111','101','101'],
    'I': ['111','010','010','010','111'],
    'J': ['001','001','001','101','111'],
    'K': ['101','101','110','101','101'],
    'L': ['100','100','100','100','111'],
    'M': ['101','111','111','101','101'],
    'N': ['111','101','101','101','101'],
    'O': ['111','101','101','101','111'],
    'P': ['111','101','111','100','100'],
    'Q': ['111','101','101','111','001'],
    'R': ['110','101','110','101','101'],
    'S': ['111','100','111','001','111'],
    'T': ['111','010','010','010','010'],
    'U': ['101','101','101','101','111'],
    'V': ['101','101','101','101','010'],
    'W': ['101','101','101','111','101'],
    'X': ['101','101','010','101','101'],
    'Y': ['101','101','111','010','010'],
    'Z': ['111','001','010','100','111'],
    '0': ['111','101','101','101','111'],
    '1': ['010','110','010','010','111'],
    '2': ['111','001','111','100','111'],
    '3': ['111','001','111','001','111'],
    '4': ['101','101','111','001','001'],
    '5': ['111','100','111','001','111'],
    '6': ['111','100','111','101','111'],
    '7': ['111','001','010','010','010'],
    '8': ['111','101','111','101','111'],
    '9': ['111','101','111','001','111'],
    '/': ['001','001','010','100','100'],
    '-': ['000','000','111','000','000'],
    ':': ['000','010','000','010','000'],
    ' ': ['000','000','000','000','000'],
    '!': ['010','010','010','000','010'],
    '?': ['110','001','010','000','010'],
}

def draw_text(img, text, x_start, y_start, color):
    cx = x_start
    for ch in text.upper():
        rows = FONT_3x5.get(ch, FONT_3x5[' '])
        for r, row in enumerate(rows):
            for c, bit in enumerate(row):
                if bit == '1':
                    px = cx + c
                    py = y_start + r
                    if 0 <= px < img.width and 0 <= py < img.height:
                        img.putpixel((px, py), color)
        cx += 4 # 3px character width + 1px spacing

def draw_hp_bar(img, x, y, width, fill_ratio, bar_color=(38, 222, 129), bg_color=(80, 20, 40)):
    for px in range(width):
        col = bar_color if (px / width) <= fill_ratio else bg_color
        if 0 <= x + px < img.width and 0 <= y < img.height:
            img.putpixel((x + px, y), col)
            if y + 1 < img.height:
                img.putpixel((x + px, y + 1), col)

def clean_sprite_no_crop(crop_img, tolerance=15):
    im = crop_img.convert('RGBA')
    w, h = im.size
    pix = im.load()
    bg_colors = [(138, 90, 157), (195, 134, 255)]
    
    def matches_bg(r, g, b):
        return any(max(abs(r - bg[0]), abs(g - bg[1]), abs(b - bg[2])) <= tolerance for bg in bg_colors)

    visited = set()
    queue = []
    
    for x in range(w):
        for y in [0, h-1]:
            r, g, b, a = pix[x, y]
            if matches_bg(r, g, b) and (x, y) not in visited:
                visited.add((x, y))
                queue.append((x, y))
                
    for y in range(h):
        for x in [0, w-1]:
            r, g, b, a = pix[x, y]
            if matches_bg(r, g, b) and (x, y) not in visited:
                visited.add((x, y))
                queue.append((x, y))

    while queue:
        cx, cy = queue.pop(0)
        pix[cx, cy] = (0, 0, 0, 0)
        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nx, ny = cx + dx, cy + dy
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in visited:
                visited.add((nx, ny))
                r, g, b, a = pix[nx, ny]
                if matches_bg(r, g, b):
                    queue.append((nx, ny))
                    
    # Enclosed pockets
    for y in range(h):
        for x in range(w):
            r, g, b, a = pix[x, y]
            if a > 0 and matches_bg(r, g, b):
                pix[x, y] = (0, 0, 0, 0)

    return im

def clean_animation_frames(crops, tolerance=15):
    cleaned = [clean_sprite_no_crop(c, tolerance) for c in crops]
    bboxes = [c.getbbox() for c in cleaned if c.getbbox()]
    if not bboxes:
        return cleaned
    
    # Calculate union bounding box across ALL frames in this animation
    min_x = min(b[0] for b in bboxes)
    min_y = min(b[1] for b in bboxes)
    max_x = max(b[2] for b in bboxes)
    max_y = max(b[3] for b in bboxes)
    
    # Crop every frame using the EXACT SAME bounding box to guarantee zero jitter
    return [c.crop((min_x, min_y, max_x, max_y)) for c in cleaned]

def supersample(im, target_w, target_h, gamma=1.2):
    rgba = im.convert('RGBA')
    arr = np.array(rgba, dtype=np.float32) / 255.0
    
    rgb_lin = arr[:, :, :3] ** gamma
    alpha = arr[:, :, 3:4]
    
    arr_premul = np.concatenate([rgb_lin * alpha, alpha], axis=2)
    premul_im = Image.fromarray((arr_premul * 255.0).clip(0, 255).astype(np.uint8), 'RGBA')
    
    down = premul_im.resize((target_w, target_h), Image.Resampling.LANCZOS)
    down_arr = np.array(down, dtype=np.float32) / 255.0
    
    res_alpha = down_arr[:, :, 3:4]
    mask = res_alpha[:, :, 0] > 0.02
    res_rgb = np.zeros_like(down_arr[:, :, :3])
    res_rgb[mask] = down_arr[mask, :3] / res_alpha[mask]
    res_rgb[mask] = res_rgb[mask] ** (1.0 / gamma)
    
    final_alpha = np.where(res_alpha > 0.15, np.minimum(1.0, res_alpha * 1.25), 0.0)
    final_arr = np.concatenate([res_rgb, final_alpha], axis=2) * 255.0
    return Image.fromarray(final_arr.clip(0, 255).astype(np.uint8), 'RGBA')

def main():
    print("Loading sprite sheets...")
    im_k = Image.open('raw_assets/kris.png')
    im_s = Image.open('raw_assets/susie.png')
    im_r = Image.open('raw_assets/ralsei.png')
    im_l = Image.open('raw_assets/lancer.png')
    im_l_dance = Image.open('raw_assets/lancer_strip_1300_1600.png')
    im_hf = Image.open('extracted/highfive_row.png')
    heart = Image.open('extracted/red_heart.gif').convert('RGBA')

    # ==========================================
    # 1. PARTY WALK (4 frames, 64x32)
    # All characters walking LEFT in formation:
    # Kris (leader) -> Susie -> Ralsei -> Lancer
    # ==========================================
    print("Extracting Party Walk frames (uniform union bounding boxes)...")
    k_walk = clean_animation_frames([im_k.crop((x, 69, x+20, 111)) for x in [103, 127, 151, 175]])
    s_walk = clean_animation_frames([im_s.crop((x, 57, x+27, 107)) for x in [509, 539, 569, 599]])
    r_walk = clean_animation_frames([im_r.crop((x, 155, x+23, 200)) for x in [5, 33, 61, 89]])
    l_raw_crops = [
        im_l.crop((6, 124, 6+35, 160)),
        im_l.crop((46, 124, 46+35, 160)),
        im_l.crop((86, 123, 86+35, 159)),
        im_l.crop((126, 124, 126+35, 160)),
    ]
    l_clean = clean_animation_frames(l_raw_crops)
    l_walk = [f.transpose(Image.FLIP_LEFT_RIGHT) for f in l_clean]

    scale_party = 0.56
    k_w = max(1, int(round(k_walk[0].width * scale_party)))
    k_h = max(1, int(round(k_walk[0].height * scale_party)))
    k_down = [supersample(f, k_w, k_h) for f in k_walk]

    s_w = max(1, int(round(s_walk[0].width * scale_party)))
    s_h = max(1, int(round(s_walk[0].height * scale_party)))
    s_down = [supersample(f, s_w, s_h) for f in s_walk]

    r_w = max(1, int(round(r_walk[0].width * scale_party)))
    r_h = max(1, int(round(r_walk[0].height * scale_party)))
    r_down = [supersample(f, r_w, r_h) for f in r_walk]

    l_w = max(1, int(round(l_walk[0].width * scale_party)))
    l_h = max(1, int(round(l_walk[0].height * scale_party)))
    l_down = [supersample(f, l_w, l_h) for f in l_walk]

    party_frames = []
    ground_y = 28
    for f_idx in range(4):
        frame = Image.new('RGB', (64, 32), BG_COLOR)
        for gx in range(64):
            frame.putpixel((gx, 29), (35, 22, 60))
            frame.putpixel((gx, 30), (25, 16, 45))
            frame.putpixel((gx, 31), (15, 10, 30))
        
        # 1. Kris (x=2)
        kw = k_down[f_idx]
        frame.paste(kw, (2, ground_y - kw.height + 1), kw)
        # 2. Susie (x=15)
        sw = s_down[f_idx]
        frame.paste(sw, (15, ground_y - sw.height + 1), sw)
        # 3. Ralsei (x=32)
        rw = r_down[f_idx]
        frame.paste(rw, (32, ground_y - rw.height + 1), rw)
        # 4. Lancer (x=45)
        lw = l_down[f_idx]
        frame.paste(lw, (45, ground_y - lw.height + 1), lw)
        party_frames.append(frame)

    # 280ms duration (half-speed / twice as slow)
    party_frames[0].save('extracted/party_walk.gif', save_all=True, append_images=party_frames[1:], duration=280, loop=0)
    print("  -> Saved extracted/party_walk.gif (duration=280ms)")

    # ==========================================
    # 2. KRIS SPOTLIGHT (6 frames, 64x32)
    # ==========================================
    print("Extracting Kris Spotlight (uniform union bounding boxes)...")
    k_idle = clean_animation_frames([im_k.crop((x, 233, x+35, 269)) for x in [8, 49, 90, 131, 172, 213]])
    k_idle_w = max(1, int(round(k_idle[0].width * (28.0 / k_idle[0].height))))
    k_idle_down = [supersample(f, k_idle_w, 28) for f in k_idle]

    kris_scenes = []
    for kf in k_idle_down:
        canvas = Image.new('RGB', (64, 32), BG_COLOR)
        canvas.paste(kf, (2, 32 - kf.height - 1), kf)
        canvas.paste(heart, (32, 4), heart)
        draw_text(canvas, 'KRIS', 41, 5, (0, 212, 255))
        draw_text(canvas, 'LV 1', 41, 13, (160, 160, 160))
        draw_text(canvas, 'HP 90/90', 31, 21, (255, 225, 68))
        draw_hp_bar(canvas, 31, 28, 30, 1.0, bar_color=(38, 222, 129))
        kris_scenes.append(canvas)

    kris_scenes[0].save('scenes/kris_scene.gif', save_all=True, append_images=kris_scenes[1:], duration=130, loop=0)
    print("  -> Saved scenes/kris_scene.gif")

    # ==========================================
    # 3. SUSIE SPOTLIGHT (6 frames, 64x32)
    # ==========================================
    print("Extracting Susie Spotlight (uniform union bounding boxes)...")
    s_idle = clean_animation_frames([im_s.crop((x, 609, x+52, 654)) for x in [6, 65, 124, 183, 242, 301]])
    s_idle_w = max(1, int(round(s_idle[0].width * (27.0 / s_idle[0].height))))
    s_idle_down = [supersample(f, s_idle_w, 27) for f in s_idle]

    susie_scenes = []
    for sf in s_idle_down:
        canvas = Image.new('RGB', (64, 32), BG_COLOR)
        canvas.paste(sf, (1, 32 - sf.height - 1), sf)
        draw_text(canvas, 'SUSIE', 41, 4, (255, 68, 170))
        draw_text(canvas, 'LV 1', 43, 12, (160, 160, 160))
        draw_text(canvas, 'HP 110', 39, 20, (255, 225, 68))
        draw_hp_bar(canvas, 39, 27, 23, 1.0, bar_color=(255, 68, 170))
        susie_scenes.append(canvas)

    susie_scenes[0].save('scenes/susie_scene.gif', save_all=True, append_images=susie_scenes[1:], duration=130, loop=0)
    print("  -> Saved scenes/susie_scene.gif")

    # ==========================================
    # 4. RALSEI SPOTLIGHT (5 frames, 64x32)
    # ==========================================
    print("Extracting Ralsei Spotlight (uniform union bounding boxes)...")
    r_idle = clean_animation_frames([im_r.crop((x, 507, x+48, 549)) for x in [6, 61, 116, 171, 226]])
    r_idle_w = max(1, int(round(r_idle[0].width * (28.0 / r_idle[0].height))))
    r_idle_down = [supersample(f, r_idle_w, 28) for f in r_idle]

    ralsei_scenes = []
    for rf in r_idle_down:
        canvas = Image.new('RGB', (64, 32), BG_COLOR)
        canvas.paste(rf, (4, 32 - rf.height - 1), rf)
        draw_text(canvas, 'RALSEI', 33, 4, (51, 255, 136))
        draw_text(canvas, 'PRINCE', 34, 12, (160, 160, 160))
        draw_text(canvas, 'HP 70/70', 30, 20, (255, 225, 68))
        draw_hp_bar(canvas, 30, 27, 31, 1.0, bar_color=(51, 255, 136))
        ralsei_scenes.append(canvas)

    ralsei_scenes[0].save('scenes/ralsei_scene.gif', save_all=True, append_images=ralsei_scenes[1:], duration=130, loop=0)
    print("  -> Saved scenes/ralsei_scene.gif")

    # ==========================================
    # 5. LANCER SPOTLIGHT (DANCE, 6 frames, 64x32)
    # ==========================================
    print("Extracting Lancer Dance Spotlight (uniform union bounding boxes)...")
    l_dance = clean_animation_frames([im_l_dance.crop((x1, 5, x2, 48)) for x1, x2 in [(134, 171), (177, 214), (220, 257), (263, 300), (306, 343), (349, 386)]])
    l_dance_w = max(1, int(round(l_dance[0].width * (27.0 / l_dance[0].height))))
    l_dance_down = [supersample(f, l_dance_w, 27) for f in l_dance]

    lancer_scenes = []
    for lf in l_dance_down:
        canvas = Image.new('RGB', (64, 32), BG_COLOR)
        canvas.paste(lf, (4, 32 - lf.height - 1), lf)
        draw_text(canvas, 'LANCER', 33, 4, (0, 212, 255))
        draw_text(canvas, 'DARK JACK', 28, 12, (160, 160, 160))
        draw_text(canvas, 'HP 80/80', 30, 20, (255, 225, 68))
        draw_hp_bar(canvas, 30, 27, 31, 1.0, bar_color=(0, 212, 255))
        lancer_scenes.append(canvas)

    lancer_scenes[0].save('scenes/lancer_dance_scene.gif', save_all=True, append_images=lancer_scenes[1:], duration=130, loop=0)
    print("  -> Saved scenes/lancer_dance_scene.gif")

    # ==========================================
    # 6. LANCER BIKE JOYRIDE (6 frames, 64x32)
    # ==========================================
    print("Extracting Lancer Bike Joyride (uniform union bounding boxes)...")
    l_bike = clean_animation_frames([im_l.crop((x, 207, x+58, 251)) for x in [6, 72, 138, 204, 270, 336]])
    l_bike_w = max(1, int(round(l_bike[0].width * (27.0 / l_bike[0].height))))
    l_bike_down = [supersample(f, l_bike_w, 27) for f in l_bike]

    lancer_bike_scenes = []
    for bf in l_bike_down:
        canvas = Image.new('RGB', (64, 32), BG_COLOR)
        canvas.paste(bf, (2, 32 - bf.height - 1), bf)
        lancer_bike_scenes.append(canvas)

    lancer_bike_scenes[0].save('scenes/lancer_bike_scene.gif', save_all=True, append_images=lancer_bike_scenes[1:], duration=130, loop=0)
    print("  -> Saved scenes/lancer_bike_scene.gif (text removed)")

    # ==========================================
    # 7. HIGH FIVE SCENE (5 frames, 64x32)
    # ==========================================
    print("Extracting Susie & Lancer High Five (uniform union bounding boxes)...")
    hf_frames = clean_animation_frames([im_hf.crop((x1, 11, x2, 54)) for x1, x2 in [(6, 85), (93, 172), (180, 259), (267, 346), (354, 433)]])
    hf_w = max(1, int(round(hf_frames[0].width * (25.0 / hf_frames[0].height))))
    hf_down = [supersample(f, hf_w, 25) for f in hf_frames]

    highfive_scenes = []
    for hf in hf_down:
        canvas = Image.new('RGB', (64, 32), BG_COLOR)
        draw_text(canvas, 'BAD GUYS!', 16, 2, (255, 225, 68))
        hx = max(0, (64 - hf.width) // 2)
        canvas.paste(hf, (hx, 32 - hf.height), hf)
        highfive_scenes.append(canvas)

    highfive_scenes[0].save('scenes/highfive_scene.gif', save_all=True, append_images=highfive_scenes[1:], duration=160, loop=0)
    print("  -> Saved scenes/highfive_scene.gif")

    # ==========================================
    # 8. SAVE STAR (4 frames, 7x7)
    # Rotating and pulsating Undertale/Deltarune Save Point
    # ==========================================
    print("Generating Save Star (rotating + shimmering with disposal=2)...")
    def build_save_star_frames():
        f0 = Image.new('RGBA', (7, 7), (0, 0, 0, 0))
        for p in [(3, 0), (6, 3), (3, 6), (0, 3)]:
            f0.putpixel(p, (240, 175, 15, 255))
        for p in [(2, 1), (3, 1), (4, 1), (1, 2), (5, 2), (1, 4), (5, 4), (2, 5), (3, 5), (4, 5)]:
            f0.putpixel(p, (255, 215, 35, 255))
        for p in [(2, 2), (3, 2), (4, 2), (1, 3), (2, 3), (4, 3), (5, 3), (2, 4), (3, 4), (4, 4)]:
            f0.putpixel(p, (255, 240, 90, 255))
        f0.putpixel((3, 3), (255, 255, 235, 255))

        f1 = Image.new('RGBA', (7, 7), (0, 0, 0, 0))
        for p in [(1, 1), (5, 1), (5, 5), (1, 5)]:
            f1.putpixel(p, (240, 175, 15, 255))
        for p in [(2, 1), (4, 1), (1, 2), (5, 2), (1, 4), (5, 4), (2, 5), (4, 5)]:
            f1.putpixel(p, (255, 215, 35, 255))
        for p in [(2, 2), (3, 2), (4, 2), (2, 3), (4, 3), (2, 4), (3, 4), (4, 4)]:
            f1.putpixel(p, (255, 240, 90, 255))
        f1.putpixel((3, 3), (255, 255, 235, 255))

        f2 = Image.new('RGBA', (7, 7), (0, 0, 0, 0))
        for p in [(3, 0), (6, 3), (3, 6), (0, 3)]:
            f2.putpixel(p, (255, 200, 30, 255))
        for p in [(2, 1), (3, 1), (4, 1), (1, 2), (5, 2), (1, 4), (5, 4), (2, 5), (3, 5), (4, 5)]:
            f2.putpixel(p, (255, 235, 60, 255))
        for p in [(2, 2), (3, 2), (4, 2), (1, 3), (2, 3), (4, 3), (5, 3), (2, 4), (3, 4), (4, 4)]:
            f2.putpixel(p, (255, 250, 140, 255))
        f2.putpixel((3, 3), (255, 255, 255, 255))

        f3 = Image.new('RGBA', (7, 7), (0, 0, 0, 0))
        for p in [(1, 1), (5, 1), (5, 5), (1, 5)]:
            f3.putpixel(p, (255, 200, 30, 255))
        for p in [(2, 1), (4, 1), (1, 2), (5, 2), (1, 4), (5, 4), (2, 5), (4, 5)]:
            f3.putpixel(p, (255, 235, 60, 255))
        for p in [(2, 2), (3, 2), (4, 2), (2, 3), (4, 3), (2, 4), (3, 4), (4, 4)]:
            f3.putpixel(p, (255, 250, 140, 255))
        f3.putpixel((3, 3), (255, 255, 255, 255))

        return [f0, f1, f2, f3]

    star_frames = build_save_star_frames()
    star_frames[0].save(
        'extracted/save_star.gif',
        save_all=True,
        append_images=star_frames[1:],
        duration=140,
        loop=0,
        disposal=2
    )
    print("  -> Saved extracted/save_star.gif (disposal=2)")

    # Update SAVE_STAR_B64 and LANCER_BIKE_B64 in deltarune.star
    with open('extracted/save_star.gif', 'rb') as f:
        star_b64 = base64.b64encode(f.read()).decode('ascii')
    
    with open('scenes/lancer_bike_scene.gif', 'rb') as f:
        bike_b64 = base64.b64encode(f.read()).decode('ascii')

    with open('deltarune.star', 'r') as f:
        app_code = f.read()
    
    import re
    app_code = re.sub(r'SAVE_STAR_B64 = \"[^\"]+\"', f'SAVE_STAR_B64 = \"{star_b64}\"', app_code)
    app_code = re.sub(r'LANCER_BIKE_B64 = \"[^\"]+\"', f'LANCER_BIKE_B64 = \"{bike_b64}\"', app_code)
    with open('deltarune.star', 'w') as f:
        f.write(app_code)
    print("  -> Embedded SAVE_STAR_B64 and LANCER_BIKE_B64 into deltarune.star")

    print("\nAll scenes successfully built and saved!")

if __name__ == '__main__':
    main()
