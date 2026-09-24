#!/usr/bin/env python3
"""
Render a 64x32 or 128x64 Tidbyt animation as a physical LED display with circular pixels.
Simulates the actual physical circular aperture mask and optional Tidbyt wooden frame bezel.
"""

import argparse
import os
import sys
from PIL import Image, ImageDraw


def render_circular_led_display(
    input_path: str,
    output_path: str,
    scale: int = 8,
    dot_ratio: float = 0.82,
    add_bezel: bool = False,
    bezel_type: str = "wood",
):
    """
    Renders every 1x1 pixel as a round LED aperture dot on a matte matrix grid.
    """
    if not os.path.exists(input_path):
        print(f"Error: input file '{input_path}' not found.")
        sys.exit(1)

    im = Image.open(input_path)
    n_frames = getattr(im, "n_frames", 1)

    # Determine input grid dimensions
    im.seek(0)
    w_leds, h_leds = im.size
    pitch = scale
    radius = (pitch * dot_ratio) / 2.0

    screen_w = w_leds * pitch
    screen_h = h_leds * pitch

    bezel_thickness = pitch * 2 if add_bezel else 0
    total_w = screen_w + bezel_thickness * 2
    total_h = screen_h + bezel_thickness * 2

    frames = []
    durations = []

    # Bezel color schemes
    if bezel_type == "black":
        bezel_bg = (25, 25, 28)
        bezel_border = (15, 15, 18)
        bezel_inner = (8, 8, 10)
    else:  # walnut wood
        bezel_bg = (58, 38, 26)
        bezel_border = (38, 24, 16)
        bezel_inner = (15, 12, 10)

    for f in range(n_frames):
        im.seek(f)
        frame_rgb = im.convert("RGBA")
        dur = im.info.get("duration", 140)
        durations.append(dur)

        canvas = Image.new("RGB", (total_w, total_h), (5, 5, 8))
        draw = ImageDraw.Draw(canvas)

        if add_bezel:
            draw.rectangle([0, 0, total_w, total_h], fill=bezel_bg)
            draw.rectangle([0, 0, total_w - 1, total_h - 1], outline=bezel_border, width=2)
            draw.rectangle(
                [
                    bezel_thickness - 2,
                    bezel_thickness - 2,
                    bezel_thickness + screen_w + 1,
                    bezel_thickness + screen_h + 1,
                ],
                fill=bezel_inner,
            )
            draw.rectangle(
                [
                    bezel_thickness,
                    bezel_thickness,
                    bezel_thickness + screen_w - 1,
                    bezel_thickness + screen_h - 1,
                ],
                fill=(5, 5, 8),
            )

        offset_x = bezel_thickness
        offset_y = bezel_thickness

        for y in range(h_leds):
            for x in range(w_leds):
                if x < frame_rgb.width and y < frame_rgb.height:
                    r, g, b, a = frame_rgb.getpixel((x, y))
                else:
                    r, g, b, a = 0, 0, 0, 255

                cx = offset_x + x * pitch + pitch / 2.0
                cy = offset_y + y * pitch + pitch / 2.0

                # Lit vs unlit LED check
                if a > 0 and (r > 8 or g > 8 or b > 8):
                    col = (r, g, b)
                    draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], fill=col)
                else:
                    # Unlit dark aperture recess
                    draw.ellipse(
                        [cx - radius, cy - radius, cx + radius, cy + radius],
                        fill=(12, 12, 16),
                    )

        frames.append(canvas)

    avg_dur = int(sum(durations) / len(durations)) if durations else 140
    frames[0].save(
        output_path,
        save_all=True,
        append_images=frames[1:],
        duration=avg_dur,
        loop=0,
    )
    print(f"Successfully generated '{output_path}' ({total_w}x{total_h}, {len(frames)} frames)")


def main():
    parser = argparse.ArgumentParser(
        description="Render Tidbyt animations with circular LED pixels."
    )
    parser.add_argument("input", help="Path to input .webp or .gif animation file")
    parser.add_argument(
        "-o", "--output", help="Path to output .gif file (default: <input>_circular.gif)"
    )
    parser.add_argument(
        "-s",
        "--scale",
        type=int,
        default=8,
        help="Pixel magnification scale factor (default: 8, yields 512x256)",
    )
    parser.add_argument(
        "--dot-ratio",
        type=float,
        default=0.82,
        help="Ratio of circular LED diameter to grid pitch (default: 0.82)",
    )
    parser.add_argument(
        "--bezel",
        action="store_true",
        help="Add physical Tidbyt hardware frame around the display",
    )
    parser.add_argument(
        "--bezel-color",
        choices=["wood", "black"],
        default="wood",
        help="Frame color: wood or black (default: wood)",
    )

    args = parser.parse_args()

    if not args.output:
        base, _ = os.path.splitext(args.input)
        suffix = "_bezel.gif" if args.bezel else "_circular.gif"
        args.output = base + suffix

    render_circular_led_display(
        input_path=args.input,
        output_path=args.output,
        scale=args.scale,
        dot_ratio=args.dot_ratio,
        add_bezel=args.bezel,
        bezel_type=args.bezel_color,
    )


if __name__ == "__main__":
    main()
