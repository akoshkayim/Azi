"""Тік (9:16) қысқа видео жасаушы: мәтін -> ElevenLabs дауысы -> сурет + субтитр -> MP4."""
import json, math, os, random, subprocess, sys, urllib.request
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
VOICE = "wbGUrCE6cHpRbU9idaMy"  # Adi - Kazakh Storyteller
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def tts(text, out):
    if os.path.exists(out):
        return
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}?output_format=mp3_44100_128",
        data=json.dumps({"text": text, "model_id": "eleven_multilingual_v2",
                         "voice_settings": {"stability": 0.5, "similarity_boost": 0.8, "style": 0.3}}).encode(),
        headers={"xi-api-key": "proxy-injected", "content-type": "application/json"})
    with urllib.request.urlopen(req) as r, open(out, "wb") as f:
        f.write(r.read())

def duration(path):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", path]).decode())

def wrap(draw, text, font, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= maxw:
            cur = t
        else:
            lines.append(cur); cur = w
    lines.append(cur)
    return lines

def background(sky_top, sky_bot, seed):
    """Дала көрінісі: аспан, күн, таулар, дала."""
    rnd = random.Random(seed)
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        k = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * k) for a, b in zip(sky_top, sky_bot)))
    # күн
    sx, sy = rnd.randint(250, 830), rnd.randint(500, 800)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for r in range(260, 90, -10):
        gd.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 210, 120, 8))
    gd.ellipse([sx - 90, sy - 90, sx + 90, sy + 90], fill=(255, 225, 150, 255))
    img.paste(glow, (0, 0), glow)
    # таулар (3 қабат)
    for layer, (base, shade) in enumerate([(1050, 0.55), (1200, 0.38), (1350, 0.22)]):
        pts, x = [(0, H)], 0
        y = base + rnd.randint(-60, 60)
        while x <= W:
            pts.append((x, y)); x += rnd.randint(60, 160)
            y = max(base - 260, min(base + 80, y + rnd.randint(-140, 140)))
        pts += [(W, H)]
        col = tuple(int(c * shade) for c in sky_bot)
        d.polygon(pts, fill=col)
    # жылқышы силуэті (жиекте)
    hx, hy = rnd.choice([180, 820]), 1430
    s = (20, 14, 12)
    d.ellipse([hx - 70, hy - 30, hx + 70, hy + 30], fill=s)              # дене
    d.polygon([(hx + 55, hy - 10), (hx + 110, hy - 80), (hx + 125, hy - 70), (hx + 80, hy + 5)], fill=s)  # мойын
    d.ellipse([hx + 100, hy - 95, hx + 145, hy - 65], fill=s)            # бас
    for lx in (-55, -30, 35, 60):
        d.rectangle([hx + lx, hy + 15, hx + lx + 10, hy + 85], fill=s)    # аяқ
    d.polygon([(hx - 70, hy - 15), (hx - 120, hy + 40), (hx - 100, hy + 45)], fill=s)  # құйрық
    d.rectangle([hx - 12, hy - 110, hx + 12, hy - 25], fill=s)           # батыр денесі
    d.ellipse([hx - 18, hy - 150, hx + 18, hy - 110], fill=s)            # бас
    d.polygon([(hx - 22, hy - 140), (hx, hy - 185), (hx + 22, hy - 140)], fill=s)  # дулыға
    d.line([(hx + 10, hy - 90), (hx + 60, hy - 230)], fill=s, width=7)  # найза
    return img

def ornament(d, y):
    """Қарапайым қошқар мүйіз өрнегі сызығы."""
    gold = (222, 178, 80)
    d.line([(90, y), (W - 90, y)], fill=gold, width=4)
    for x in range(140, W - 100, 160):
        d.arc([x - 30, y - 40, x + 10, y], 180, 360, fill=gold, width=5)
        d.arc([x + 10, y - 40, x + 50, y], 180, 360, fill=gold, width=5)

def frame(bg, text, title):
    img = bg.copy().convert("RGBA")
    over = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(over)
    od.rectangle([0, 0, W, 330], fill=(0, 0, 0, 120))
    od.rectangle([0, 1480, W, H], fill=(0, 0, 0, 150))
    img = Image.alpha_composite(img, over)
    d = ImageDraw.Draw(img)
    tf = ImageFont.truetype(FONT, 76)
    tw = d.textlength(title, font=tf)
    d.text(((W - tw) / 2, 150), title, font=tf, fill=(240, 200, 100))
    ornament(d, 290)
    f = ImageFont.truetype(FONT, 58)
    lines = wrap(d, text, f, W - 140)
    y = 1530 + max(0, (300 - len(lines) * 76) // 2)
    for ln in lines:
        lw = d.textlength(ln, font=f)
        d.text(((W - lw) / 2, y), ln, font=f, fill="white", stroke_width=4, stroke_fill="black")
        y += 76
    return img.convert("RGB")

PALETTES = [((20, 30, 70), (230, 120, 60)), ((10, 20, 50), (180, 70, 50)),
            ((40, 70, 120), (240, 170, 90)), ((25, 15, 45), (200, 90, 70)),
            ((15, 40, 80), (90, 160, 200)), ((30, 20, 60), (240, 140, 80))]

def main(script_path, out_path):
    cfg = json.load(open(script_path, encoding="utf-8"))
    work = os.path.splitext(out_path)[0] + "_parts"
    os.makedirs(work, exist_ok=True)
    clips = []
    for i, text in enumerate(cfg["scenes"]):
        mp3, png, mp4 = (f"{work}/{i:02d}.{e}" for e in ("mp3", "png", "mp4"))
        tts(text, mp3)
        dur = duration(mp3) + 0.35
        top, bot = PALETTES[i % len(PALETTES)]
        frame(background(top, bot, i * 7 + 3), text, cfg["title"]).save(png)
        n = int(dur * 30)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", png, "-i", mp3,
                        "-vf", f"scale=1296:2304,zoompan=z='min(1+0.0009*on,1.2)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s={W}x{H}:fps=30,fade=t=in:d=0.3",
                        "-af", "apad", "-t", f"{dur:.2f}", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-ar", "44100", mp4], check=True)
        clips.append(mp4)
        print(f"сахна {i+1}/{len(cfg['scenes'])}: {dur:.1f} с")
    lst = f"{work}/list.txt"
    open(lst, "w").write("".join(f"file '{os.path.abspath(c)}'\n" for c in clips))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c", "copy", "-movflags", "+faststart", out_path], check=True)
    print("Дайын:", out_path, f"{duration(out_path):.1f} с")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
