"""Build the README GIF from the offline practice example. Requires Pillow."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
STEPS = ("Ask", "Plan", "Run", "Decide")


def draw(index, heading, lines, font_path, status=None):
    image = Image.new("RGB", (440, 300), "#101c2e")
    pen = ImageDraw.Draw(image)
    small = ImageFont.truetype(str(font_path), 15)
    body = ImageFont.truetype(str(font_path), 19)
    title = ImageFont.truetype(str(font_path), 26)
    accent = {"PASS": "#91e5b4", "FAIL": "#ffc1ba"}.get(status, "#a9d5ff")
    pen.text((24, 19), "RELEASE CHECK   /   TRY IT YOURSELF", font=small, fill="#b3c4da")
    for step, label in enumerate(STEPS):
        x = 24 + 100 * step
        color = accent if index == step else "#b3c4da"
        pen.rounded_rectangle((x, 52, x + 89, 80), radius=6,
                              fill="#2a415e" if index == step else "#1d2d44")
        pen.text((x + 12, 57), label, font=small, fill=color)
    pen.text((24, 101), heading, font=title, fill="#ffffff")
    pen.rounded_rectangle((24, 145, 416, 258), radius=10, fill="#1d2d44")
    for number, line in enumerate(lines):
        pen.text((38, 159 + 29 * number), line, font=body,
                 fill=accent if number == 0 else "#edf4ff")
    pen.text((24, 274), "OFFLINE EXAMPLE  /  shout hello", font=small, fill="#b3c4da")
    return image


def outcome(case, expected_exit):
    run = subprocess.run([sys.executable, HERE / "practice.py", case],
                         text=True, capture_output=True, timeout=15)
    observation, verdict = run.stdout.splitlines()
    if run.returncode != expected_exit:
        raise ValueError(f"Unexpected result from {case}: {run.stdout}")
    return verdict.split(" | ")[0], observation.rsplit(" | observed ", 1)[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--font", type=Path, required=True, help="Path to a readable TrueType font")
    args = parser.parse_args()
    good, upper = outcome("pass", 0)
    bad, lower = outcome("fail", 1)
    scenes = [
        (0, "Start in Codex chat", ["$release-check", "Run a full check on this project.", "Show what passed or failed."]),
        (1, "Agree on the expected result", ["Command: shout hello", "Expected output: HELLO", "Check the words and the exit code."]),
        (2, "Run the check", ["> shout hello", upper, "Output and exit code match."]),
        (3, "Read the decision", [f"{good}  /  Release checks passed", "The report includes fresh evidence.", "This example has one required check."]),
        (2, "Try a broken version", ["> shout hello", lower, "The command still exits with 0."]),
        (3, "Wrong output stops release", [f"{bad}  /  Expected HELLO", f"The program printed {lower}.", "Fix the output and run again."]),
    ]
    with tempfile.TemporaryDirectory(prefix="release-demo-") as tmp:
        frames = []
        for number, (step, heading, lines) in enumerate(scenes):
            frame = Path(tmp) / f"{number}.png"
            status = lines[0].split()[0] if step == 3 else None
            draw(step, heading, lines, args.font, status).save(frame)
            frames.append(frame)
        subprocess.run([sys.executable, HERE.parent / "scripts/tour.py",
                        args.output, *frames, "--frame-ms", "3000"], check=True)


if __name__ == "__main__":
    main()
