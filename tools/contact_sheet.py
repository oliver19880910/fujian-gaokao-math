"""抽帧拼成一张预览图，用来快速检查视频版面。用法：contact_sheet.py video.mp4 out.png [张数]"""
import subprocess, sys, re, io
import imageio_ffmpeg
from PIL import Image

F = imageio_ffmpeg.get_ffmpeg_exe()
video, out = sys.argv[1], sys.argv[2]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 6
info = subprocess.run([F, "-i", video], capture_output=True, text=True).stderr
h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info).groups()
dur = int(h) * 3600 + int(m) * 60 + float(s)
tiles = []
for i in range(n):
    t = dur * (i + 0.5) / n
    png = subprocess.run([F, "-loglevel", "error", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1",
                          "-vf", "scale=640:-1", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
    tiles.append(Image.open(io.BytesIO(png)))
cols = 2
rows = (n + cols - 1) // cols
sheet = Image.new("RGB", (640 * cols, 360 * rows), "white")
for i, im in enumerate(tiles):
    sheet.paste(im, ((i % cols) * 640, (i // cols) * 360))
sheet.save(out)
