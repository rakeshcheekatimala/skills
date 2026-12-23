#!/usr/bin/env python3
"""Encode ordered PNG checkpoints from one successful test run as a small GIF."""
import argparse
import io
import os
from pathlib import Path

from PIL import Image, ImageOps


def encode(paths, limit, frame_ms=1250):
    if not 2 <= len(paths) <= 32:
        raise ValueError("Select 2 to 32 distinct checkpoints.")
    if len(set(p.resolve() for p in paths)) != len(paths):
        raise ValueError("Duplicate checkpoint path.")
    frames = []
    for path in paths:
        with Image.open(path, formats=["PNG"]) as source:
            if source.width * source.height > 12_000_000 or source.is_animated:
                raise ValueError(f"Use a static viewport screenshot under 12 MP: {path.name}")
            source.thumbnail((440, 300), Image.Resampling.LANCZOS)
            rgba = source.convert("RGBA")
            canvas = Image.new("RGB", (440, 300), "#faf9f6")
            offset = ((440 - rgba.width) // 2, (300 - rgba.height) // 2)
            canvas.paste(rgba, offset, rgba.getchannel("A"))
            frames.append(canvas)

    for width, height, colors in [(440, 300, 128), (440, 300, 64), (352, 240, 64), (352, 240, 32)]:
        indexed = [
            ImageOps.contain(frame, (width, height), Image.Resampling.LANCZOS)
            .quantize(colors=colors, dither=Image.Dither.NONE)
            for frame in frames
        ]
        buf = io.BytesIO()
        indexed[0].save(buf, format="GIF", save_all=True, append_images=indexed[1:],
                        duration=frame_ms, loop=0, optimize=True)
        if buf.tell() > limit:
            continue
        buf.seek(0)
        with Image.open(buf) as result:
            if result.n_frames != len(frames):
                raise ValueError("Some checkpoints look identical. Choose distinct visible outcomes.")
            for i in range(result.n_frames):
                result.seek(i)
                result.load()
                if result.info.get("duration") != frame_ms:
                    raise ValueError("Unexpected frame timing.")
        return buf.getvalue()
    raise ValueError("GIF exceeds budget. Simplify the scenes or select fewer checkpoints.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New .gif file in an existing directory")
    parser.add_argument("frames", type=Path, nargs="+", help="Ordered, sanitized PNG files")
    parser.add_argument("--max-kib", type=int, default=512)
    parser.add_argument("--frame-ms", type=int, default=1250, help="Time per frame in milliseconds")
    args = parser.parse_args()
    if not 10 <= args.frame_ms <= 10_000 or args.frame_ms % 10:
        parser.error("Use a frame time from 10 to 10000 ms in 10 ms steps.")
    if args.output.suffix.lower() != ".gif" or args.max_kib < 1:
        parser.error("Use a .gif output and a positive KiB budget.")
    try:
        data = encode(args.frames, args.max_kib * 1024, args.frame_ms)
        with args.output.open("xb") as file:
            try:
                file.write(data)
                file.flush()
                os.fsync(file.fileno())
            except OSError:
                args.output.unlink(missing_ok=True)
                raise
    except (ValueError, OSError, Image.DecompressionBombError) as error:
        parser.error(str(error))
    print(f"{args.output} | {len(args.frames)} frames | {len(data)} bytes")


if __name__ == "__main__":
    main()
