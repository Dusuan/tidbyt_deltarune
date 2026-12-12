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

def dedupe_hold_frames(frames):
    for i in range(1, len(frames)):
        if frames[i].tobytes() == frames[i - 1].tobytes():
            r, g, b = frames[i].getpixel((0, 0))
            frames[i].putpixel((0, 0), (r, g, min(255, b + 1)))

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
    im_n = Image.open('raw_assets/noelle.png')
    im_r = Image.open('raw_assets/ralsei.png')
    im_l = Image.open('raw_assets/lancer.png')
    im_l_dance = Image.open('raw_assets/lancer_strip_1300_1600.png')
    im_f = Image.open('raw_assets/flowey.png')
    im_hf = Image.open('extracted/highfive_row.png')
    heart = Image.open('extracted/red_heart.gif').convert('RGBA')

    # ==========================================
    # 1. PARTY WALK (4 frames, 64x32)
    # All 5 characters walking LEFT in formation:
    # Kris (leader) -> Susie -> Noelle -> Ralsei -> Lancer
    # ==========================================
    print("Extracting Party Walk frames (uniform union bounding boxes)...")
    k_walk = clean_animation_frames([im_k.crop((x, 69, x+20, 111)) for x in [103, 127, 151, 175]])
    s_walk = clean_animation_frames([im_s.crop((x, 57, x+24, 107)) for x in [509, 539, 569, 599]])
    n_walk = clean_animation_frames([im_n.crop((x, 421, x+23, 467)) for x in [5, 33, 61, 89]])
    n_walk = [f.transpose(Image.FLIP_LEFT_RIGHT) for f in n_walk]
    r_walk = clean_animation_frames([im_r.crop((x, 155, x+23, 200)) for x in [5, 33, 61, 89]])
    
    l_crops = [
        im_l.crop((6, 120, 40, 165)),
        im_l.crop((47, 120, 81, 165)),
        im_l.crop((87, 120, 121, 165)),
        im_l.crop((127, 120, 161, 165)),
    ]
    l_cleaned = [clean_sprite_no_crop(c) for c in l_crops]
    l_bboxes = [c.getbbox() for c in l_cleaned]
    l_aligned = [c.crop((0, b[3]-35, 34, b[3])) for c, b in zip(l_cleaned, l_bboxes)]
    l_walk = [f.transpose(Image.FLIP_LEFT_RIGHT) for f in l_aligned]

    scale_party = 0.50
    k_w = max(1, int(round(k_walk[0].width * scale_party)))
    k_h = max(1, int(round(k_walk[0].height * scale_party)))
    k_down = [supersample(f, k_w, k_h) for f in k_walk]

    s_w = max(1, int(round(s_walk[0].width * scale_party)))
    s_h = max(1, int(round(s_walk[0].height * scale_party)))
    s_down = [supersample(f, s_w, s_h) for f in s_walk]

    n_w = max(1, int(round(n_walk[0].width * scale_party)))
    n_h = max(1, int(round(n_walk[0].height * scale_party)))
    n_down = [supersample(f, n_w, n_h) for f in n_walk]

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
        # 2. Susie (x=14)
        sw = s_down[f_idx]
        frame.paste(sw, (14, ground_y - sw.height + 1), sw)
        # 3. Noelle (x=26)
        nw = n_down[f_idx]
        frame.paste(nw, (26, ground_y - nw.height + 1), nw)
        # 4. Ralsei (x=36)
        rw = r_down[f_idx]
        frame.paste(rw, (36, ground_y - rw.height + 1), rw)
        # 5. Lancer (x=47)
        lw = l_down[f_idx]
        frame.paste(lw, (47, ground_y - lw.height + 1), lw)
        party_frames.append(frame)

    # 280ms duration (half-speed / twice as slow)
    party_frames[0].save('extracted/party_walk.gif', save_all=True, append_images=party_frames[1:], duration=280, loop=0)
    print("  -> Saved extracted/party_walk.gif (duration=280ms, 5 characters)")

    # ==========================================
    # 2. KRIS SPOTLIGHT (6 frames, 64x32)
    # ==========================================
    print("Extracting Kris Spotlight (full sword uncut, uniform union bounding boxes)...")
    k_crops = [im_k.crop((b_start - 1, 232, b_start + 37, 272)) for b_start in [7, 48, 89, 130, 171, 212]]
    k_idle = clean_animation_frames(k_crops)
    k_target_h = 27
    k_idle_w = max(1, int(round(k_idle[0].width * (k_target_h / k_idle[0].height))))
    k_idle_down = [supersample(f, k_idle_w, k_target_h) for f in k_idle]

    kris_scenes = []
    for kf in k_idle_down:
        canvas = Image.new('RGB', (64, 32), BG_COLOR)
        canvas.paste(kf, (1, 32 - kf.height - 1), kf)
        canvas.paste(heart, (32, 4), heart)
        draw_text(canvas, 'KRIS', 41, 5, (0, 212, 255))
        draw_text(canvas, 'LV 1', 41, 13, (160, 160, 160))
        draw_text(canvas, 'HP 90/90', 31, 21, (255, 225, 68))
        draw_hp_bar(canvas, 31, 28, 30, 1.0, bar_color=(38, 222, 129))
        kris_scenes.append(canvas)

    kris_scenes[0].save('scenes/kris_scene.gif', save_all=True, append_images=kris_scenes[1:], duration=130, loop=0)
    print("  -> Saved scenes/kris_scene.gif (full sword uncut)")

    # ==========================================
    # 3. SUSIE SPOTLIGHT (6 frames, 64x32)
    # ==========================================
    print("Extracting Susie Spotlight (uniform union bounding boxes)...")
    s_crops = [im_s.crop((x, 606, x+55, 651)) for x in [6, 65, 124, 183, 242, 301]]
    s_cleaned = clean_animation_frames(s_crops)
    s_target_h = 24
    s_idle_w = max(1, int(round(s_cleaned[0].width * (s_target_h / s_cleaned[0].height))))
    s_idle_down = [supersample(f, s_idle_w, s_target_h) for f in s_cleaned]

    susie_scenes = []
    for sf in s_idle_down:
        canvas = Image.new('RGB', (64, 32), BG_COLOR)
        canvas.paste(sf, (1, 32 - sf.height - 1), sf)
        draw_text(canvas, 'SUSIE', 36, 4, (255, 68, 170))
        draw_text(canvas, 'LV 1', 39, 12, (160, 160, 160))
        draw_text(canvas, 'HP 110', 35, 20, (255, 225, 68))
        draw_hp_bar(canvas, 35, 27, 26, 1.0, bar_color=(255, 68, 170))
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

    # Pillow merges identical consecutive frames into one longer frame, but
    # Pixlet plays every frame at the Root delay and ignores per-frame durations,
    # so a merged "hold" frame would be shortened. Nudge one corner pixel of any
    # repeated frame imperceptibly so each frame survives as its own GIF frame.
    dedupe_hold_frames(lancer_scenes)

    lancer_scenes[0].save('scenes/lancer_dance_scene.gif', save_all=True, append_images=lancer_scenes[1:], duration=130, loop=0)
    print("  -> Saved scenes/lancer_dance_scene.gif")

    # ==========================================
    # 6. LANCER BIKE JOYRIDE (6 frames, 64x32)
    # ==========================================
    print("Extracting Lancer Bike Joyride (uniform union bounding boxes)...")
    l_bike = clean_animation_frames([im_l.crop((x, 207, x+58, 251)) for x in [6, 72, 138, 204, 270, 336]])
    l_bike_w = max(1, int(round(l_bike[0].width * (27.0 / l_bike[0].height))))
    l_bike_down = [supersample(f, l_bike_w, 27) for f in l_bike]

    def create_lancer_lock_in_box():
        white = (255, 255, 255)
        white_dim = (165, 170, 210)
        black = (0, 0, 0)
        cyan = (92, 230, 255)

        w, h = 21, 15
        box = Image.new('RGB', (w, h), black)

        # Top & Bottom borders
        for x in range(1, w - 1):
            box.putpixel((x, 0), white)
            box.putpixel((x, h - 1), white)

        # Left & Right borders
        for y in range(1, h - 1):
            box.putpixel((0, y), white)
            box.putpixel((w - 1, y), white)

        # 4 Exact Corners (gray beveled corner pixels)
        box.putpixel((0, 0), white_dim)
        box.putpixel((w - 1, 0), white_dim)
        box.putpixel((0, h - 1), white_dim)
        box.putpixel((w - 1, h - 1), white_dim)

        FONT_CLEAN = {
            'L': ['10', '10', '11'],
            'O': ['111', '101', '111'],
            'C': ['11', '10', '11'],
            'K': ['101', '110', '101'],
            'I': ['1', '1', '1'],
            'N': ['1001', '1101', '1011'],
            'T': ['111', '010', '010'],
            'W': ['10001', '10101', '01010'],
        }

        def draw_line(text, y, col):
            total_w = sum(len(FONT_CLEAN[ch][0]) for ch in text) + (len(text) - 1)
            start_x = (w - total_w) // 2
            cx = start_x
            for ch in text:
                rows = FONT_CLEAN[ch]
                for r, row in enumerate(rows):
                    for c, bit in enumerate(row):
                        if bit == '1':
                            box.putpixel((cx + c, y + r), col)
                cx += len(rows[0]) + 1

        draw_line('LOCK', 2, white)
        draw_line('IN', 6, white)
        draw_line('TWIN', 10, cyan)
        return box

    lock_in_box = create_lancer_lock_in_box()
    lancer_bike_scenes = []
    for bf in l_bike_down:
        canvas = Image.new('RGB', (64, 32), BG_COLOR)
        canvas.paste(bf, (2, 32 - bf.height - 1), bf)
        canvas.paste(lock_in_box, (21, 2))
        lancer_bike_scenes.append(canvas)

    lancer_bike_scenes[0].save('scenes/lancer_bike_scene.gif', save_all=True, append_images=lancer_bike_scenes[1:], duration=130, loop=0)
    print("  -> Saved scenes/lancer_bike_scene.gif (with compact Deltarune dialogue box)")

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
        hx = max(0, (64 - hf.width) // 2)
        canvas.paste(hf, (hx, 32 - hf.height - 1), hf)
        highfive_scenes.append(canvas)

    highfive_scenes[0].save('scenes/highfive_scene.gif', save_all=True, append_images=highfive_scenes[1:], duration=160, loop=0)
    print("  -> Saved scenes/highfive_scene.gif (BAD GUYS text removed)")

    # ==========================================
    # 8. NOELLE SPOTLIGHT (Battle idle & Scared jump)
    # Default battle idle: row 1018 (calm, smiling, swaying, 10 frames)
    # Scared reaction: row 902 (trembling with jump arc, 5 frames)
    # ==========================================
    print("Extracting Noelle Spotlight (calm battle idle + scared jump)...")
    foot_centers = [19, 50, 81, 112, 143, 179, 210, 241, 272, 303]
    n_battle_crops = [clean_sprite_no_crop(im_n.crop((fc - 14, 1018, fc + 14, 1064))) for fc in foot_centers]

    n_target_h = 26
    n_bw = max(1, int(round(n_battle_crops[0].width * (n_target_h / n_battle_crops[0].height))))
    n_battle_down = [supersample(f, n_bw, n_target_h) for f in n_battle_crops]

    noelle_scenes = []
    for nf in n_battle_down:
        canvas = Image.new('RGB', (64, 32), BG_COLOR)
        canvas.paste(nf, (4, 5), nf)
        draw_text(canvas, 'NOELLE', 33, 4, (119, 224, 255))
        draw_text(canvas, 'MAGE', 37, 12, (160, 160, 160))
        draw_text(canvas, 'HP 90/90', 30, 20, (255, 225, 68))
        draw_hp_bar(canvas, 30, 27, 31, 1.0, bar_color=(119, 224, 255))
        noelle_scenes.append(canvas)

    noelle_scenes[0].save('scenes/noelle_scene.gif', save_all=True, append_images=noelle_scenes[1:], duration=130, loop=0)
    print("  -> Saved scenes/noelle_scene.gif (calm battle idle anchored, zero wobble, 10 frames)")

    # Scared jump animation (5 frames from row 902)
    n_scared_crops = [im_n.crop((x, 902, x+38, 946)) for x in [127, 165, 207, 245, 287]]
    n_scared_clean = clean_animation_frames(n_scared_crops)
    n_sw = max(1, int(round(n_scared_clean[0].width * (n_target_h / n_scared_clean[0].height))))
    n_scared_down = [supersample(f, n_sw, n_target_h) for f in n_scared_clean]

    jump_offsets = [-2, -4, -4, -2, 0]
    noelle_scared_scenes = []
    for f, dy in zip(n_scared_down, jump_offsets):
        canvas = Image.new('RGB', (64, 32), BG_COLOR)
        canvas.paste(f, (5, 5 + dy), f)
        draw_text(canvas, 'NOELLE', 33, 4, (119, 224, 255))
        draw_text(canvas, 'MAGE', 37, 12, (160, 160, 160))
        draw_text(canvas, 'HP 90/90', 30, 20, (255, 225, 68))
        draw_hp_bar(canvas, 30, 27, 31, 1.0, bar_color=(119, 224, 255))
        noelle_scared_scenes.append(canvas)

    noelle_scared_scenes[0].save('scenes/noelle_scared_scene.gif', save_all=True, append_images=noelle_scared_scenes[1:], duration=140, loop=0)
    print("  -> Saved scenes/noelle_scared_scene.gif (jumping scared reaction, 5 frames)")

    # ==========================================
    # 9. FLOWERY SPOTLIGHT (Deltarune Dialogue Box with Face & Font)
    # Face portrait on left, authentic Determination Mono font phrases on right
    # ==========================================
    print("Extracting Flowery Spotlight (Face portrait + crisp Deltarune font dialogue)...")
    from PIL import ImageFont
    font_path = 'raw_assets/DeterminationMono.ttf'
    f8 = ImageFont.truetype(font_path, 8)
    flowery_face = Image.open('raw_assets/flowery_face.png')

    raw_quotes = [
        '* Glue',
        '* Here I\ncome, San\nFrandisco!',
        '* Jarona',
        '* You guys\nare gonna\nsave world',
        '* Leaf it\nto me!',
        '* All\naccording\nto plant.',
        '* Hey guys,\nI found a\nglue!',
        '* A great\nstyle!',
        "* It's me,\nFlowery!",
        '* Hey,\nRaly!',
        '* Grown\nlike a\nturnip!',
        '* Flowers\nbloom in\nyour heart',
        '* Blingo\nBlizzard!',
        '* Serving\nhumans?',
        '* Hey\nthere,\nlittle guy!',
    ]

    def render_char(ch):
        im = Image.new('L', (20, 12), 0)
        d = ImageDraw.Draw(im)
        d.text((0, 0), ch, font=f8, fill=255)
        bin_im = im.point(lambda p: 255 if p > 50 else 0)
        ys, xs = np.where(np.array(bin_im) > 0)
        if len(xs) > 0:
            return bin_im.crop((xs.min(), 0, xs.max() + 1, 12))
        return Image.new('L', (3, 12), 0)

    all_chars = set("".join(raw_quotes))
    GLYPHS = {ch: render_char(ch) for ch in all_chars if ch != ' ' and ch != '\n'}

    def render_line_text(line, word_gap=4, letter_gap=1):
        words = line.split(' ')
        word_imgs = []
        for w in words:
            if not w:
                continue
            c_imgs = [GLYPHS.get(c, render_char(c)) for c in w]
            w_width = sum(c.width for c in c_imgs) + letter_gap * (len(c_imgs) - 1)
            w_img = Image.new('L', (w_width, 12), 0)
            cx = 0
            for c in c_imgs:
                w_img.paste(c, (cx, 0))
                cx += c.width + letter_gap
            word_imgs.append(w_img)
        total_w = sum(wi.width for wi in word_imgs) + word_gap * (len(word_imgs) - 1)
        line_img = Image.new('L', (total_w, 12), 0)
        cx = 0
        for wi in word_imgs:
            line_img.paste(wi, (cx, 0))
            cx += wi.width + word_gap
        return line_img

    white = (255, 255, 255)
    white_dim = (165, 170, 210)

    flowey_scenes = []
    for q in raw_quotes:
        box = Image.new('RGB', (64, 32), (0, 0, 0))
        for x in range(2, 62):
            box.putpixel((x, 1), white)
            box.putpixel((x, 30), white)
        for y in range(2, 30):
            box.putpixel((1, y), white)
            box.putpixel((62, y), white)
        box.putpixel((1, 1), white_dim)
        box.putpixel((62, 1), white_dim)
        box.putpixel((1, 30), white_dim)
        box.putpixel((62, 30), white_dim)

        box.paste(flowery_face, (3, 4))

        lines = q.split('\n')
        n = len(lines)
        if n == 1:
            y_positions = [11]
        elif n == 2:
            y_positions = [6, 16]
        else:
            y_positions = [2, 11, 20]

        for line_text, y_pos in zip(lines, y_positions):
            wgap = 5 if line_text == 'come, San' else 4
            line_mask = render_line_text(line_text, word_gap=wgap, letter_gap=1)
            box.paste(Image.new('RGB', (line_mask.width, line_mask.height), white), (19, y_pos), line_mask)

        flowey_scenes.append(box)

    # One still image per quote: the app picks one per render, so the device
    # never sits on a 5-minute animation.
    os.makedirs('scenes/flowey_quotes', exist_ok=True)
    for qi, q_img in enumerate(flowey_scenes):
        q_img.save(f'scenes/flowey_quotes/quote_{qi:02d}.png', optimize=True)

    flowey_scenes[0].save('scenes/flowey_scene.gif', save_all=True, append_images=flowey_scenes[1:], duration=20000, loop=0)
    print("  -> Saved scenes/flowey_scene.gif (15 quotes, individual character spacing, 20s per quote, face portrait)")

    # ==========================================
    # 10. SAVE STAR (4 frames, 7x7)
    # Rotating and pulsating Dark World white-silver/ice-cyan star
    # ==========================================
    print("Generating Save Star (Dark World white-ish shimmering with disposal=2)...")
    def build_save_star_frames():
        f0 = Image.new('RGBA', (7, 7), (0, 0, 0, 0))
        for p in [(3, 0), (6, 3), (3, 6), (0, 3)]:
            f0.putpixel(p, (150, 215, 255, 255))
        for p in [(2, 1), (3, 1), (4, 1), (1, 2), (5, 2), (1, 4), (5, 4), (2, 5), (3, 5), (4, 5)]:
            f0.putpixel(p, (200, 235, 255, 255))
        for p in [(2, 2), (3, 2), (4, 2), (1, 3), (2, 3), (4, 3), (5, 3), (2, 4), (3, 4), (4, 4)]:
            f0.putpixel(p, (240, 250, 255, 255))
        f0.putpixel((3, 3), (255, 255, 255, 255))

        f1 = Image.new('RGBA', (7, 7), (0, 0, 0, 0))
        for p in [(1, 1), (5, 1), (5, 5), (1, 5)]:
            f1.putpixel(p, (150, 215, 255, 255))
        for p in [(2, 1), (4, 1), (1, 2), (5, 2), (1, 4), (5, 4), (2, 5), (4, 5)]:
            f1.putpixel(p, (200, 235, 255, 255))
        for p in [(2, 2), (3, 2), (4, 2), (2, 3), (4, 3), (2, 4), (3, 4), (4, 4)]:
            f1.putpixel(p, (240, 250, 255, 255))
        f1.putpixel((3, 3), (255, 255, 255, 255))

        f2 = Image.new('RGBA', (7, 7), (0, 0, 0, 0))
        for p in [(3, 0), (6, 3), (3, 6), (0, 3)]:
            f2.putpixel(p, (180, 230, 255, 255))
        for p in [(2, 1), (3, 1), (4, 1), (1, 2), (5, 2), (1, 4), (5, 4), (2, 5), (3, 5), (4, 5)]:
            f2.putpixel(p, (225, 245, 255, 255))
        for p in [(2, 2), (3, 2), (4, 2), (1, 3), (2, 3), (4, 3), (5, 3), (2, 4), (3, 4), (4, 4)]:
            f2.putpixel(p, (250, 255, 255, 255))
        f2.putpixel((3, 3), (255, 255, 255, 255))

        f3 = Image.new('RGBA', (7, 7), (0, 0, 0, 0))
        for p in [(1, 1), (5, 1), (5, 5), (1, 5)]:
            f3.putpixel(p, (180, 230, 255, 255))
        for p in [(2, 1), (4, 1), (1, 2), (5, 2), (1, 4), (5, 4), (2, 5), (4, 5)]:
            f3.putpixel(p, (225, 245, 255, 255))
        for p in [(2, 2), (3, 2), (4, 2), (2, 3), (4, 3), (2, 4), (3, 4), (4, 4)]:
            f3.putpixel(p, (250, 255, 255, 255))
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
    print("  -> Saved extracted/save_star.gif (disposal=2, Dark World white-ish)")

    # Update base64 constants in deltarune.star
    def get_b64(path):
        with open(path, 'rb') as f:
            return base64.b64encode(f.read()).decode('ascii')

    party_b64 = get_b64('extracted/party_walk.gif')
    kris_b64 = get_b64('scenes/kris_scene.gif')
    hf_b64 = get_b64('scenes/highfive_scene.gif')
    star_b64 = get_b64('extracted/save_star.gif')
    bike_b64 = get_b64('scenes/lancer_bike_scene.gif')
    susie_b64 = get_b64('scenes/susie_scene.gif')
    noelle_b64 = get_b64('scenes/noelle_scene.gif')
    noelle_scared_b64 = get_b64('scenes/noelle_scared_scene.gif')
    flowey_b64 = get_b64('scenes/flowey_scene.gif')
    ralsei_b64 = get_b64('scenes/ralsei_scene.gif')
    lancer_dance_b64 = get_b64('scenes/lancer_dance_scene.gif')
    flowey_quote_b64s = [get_b64(f'scenes/flowey_quotes/quote_{qi:02d}.png') for qi in range(len(raw_quotes))]

    with open('deltarune.star', 'r') as f:
        app_code = f.read()

    import re
    app_code = re.sub(r'PARTY_WALK_B64 = \"[^\"]+\"', f'PARTY_WALK_B64 = \"{party_b64}\"', app_code)
    app_code = re.sub(r'KRIS_SCENE_B64 = \"[^\"]+\"', f'KRIS_SCENE_B64 = \"{kris_b64}\"', app_code)
    app_code = re.sub(r'HIGHFIVE_B64 = \"[^\"]+\"', f'HIGHFIVE_B64 = \"{hf_b64}\"', app_code)
    app_code = re.sub(r'SAVE_STAR_B64 = \"[^\"]+\"', f'SAVE_STAR_B64 = \"{star_b64}\"', app_code)
    app_code = re.sub(r'LANCER_BIKE_B64 = \"[^\"]+\"', f'LANCER_BIKE_B64 = \"{bike_b64}\"', app_code)
    app_code = re.sub(r'SUSIE_SCENE_B64 = \"[^\"]+\"', f'SUSIE_SCENE_B64 = \"{susie_b64}\"', app_code)
    app_code = re.sub(r'NOELLE_SCENE_B64 = \"[^\"]+\"', f'NOELLE_SCENE_B64 = \"{noelle_b64}\"', app_code)

    if 'NOELLE_SCARED_B64 = ' in app_code:
        app_code = re.sub(r'NOELLE_SCARED_B64 = \"[^\"]+\"', f'NOELLE_SCARED_B64 = \"{noelle_scared_b64}\"', app_code)
    else:
        app_code = re.sub(r'(NOELLE_SCENE_B64 = \"[^\"]+\")', f'\\1\nNOELLE_SCARED_B64 = "{noelle_scared_b64}"', app_code)

    app_code = re.sub(r'RALSEI_SCENE_B64 = \"[^\"]+\"', f'RALSEI_SCENE_B64 = \"{ralsei_b64}\"', app_code)
    app_code = re.sub(r'LANCER_SCENE_B64 = \"[^\"]+\"', f'LANCER_SCENE_B64 = \"{lancer_dance_b64}\"', app_code)

    # Flowey quotes: a list of single-frame PNGs (replaces the old 20s/frame GIF)
    quotes_block = 'FLOWEY_QUOTES_B64 = [\n' + ''.join(f'    \"{b}\",\n' for b in flowey_quote_b64s) + ']'
    if 'FLOWEY_QUOTES_B64 = [' in app_code:
        app_code = re.sub(r'FLOWEY_QUOTES_B64 = \[[^\]]*\]', lambda m: quotes_block, app_code)
    else:
        app_code = re.sub(r'FLOWEY_SCENE_B64 = \"[^\"]+\"', lambda m: quotes_block, app_code)

    if 'NOELLE_SCARED = ' not in app_code:
        app_code = re.sub(r'(NOELLE_SCENE = base64\.decode\(NOELLE_SCENE_B64\))', f'\\1\nNOELLE_SCARED = base64.decode(NOELLE_SCARED_B64)', app_code)

    with open('deltarune.star', 'w') as f:
        f.write(app_code)
    print("  -> Embedded updated base64 assets into deltarune.star")

    print("\nAll scenes successfully built and saved!")

if __name__ == '__main__':
    main()
