from PIL import Image, ImageDraw, ImageFont
import os

W, H = 1600, 1100
img = Image.new("RGB", (W, H), (11, 18, 32))
d = ImageDraw.Draw(img)
def font(size, bold=False):
    names = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
             else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for n in names:
        if os.path.exists(n):
            return ImageFont.truetype(n, size)
    return ImageFont.load_default()

d.text((60, 45), "REWRITE, PORT AND PROVE", font=font(52, True), fill=(255, 255, 255))
d.text((60, 115), "are not the same thing — golden master before you touch it",
       font=font(30), fill=(140, 170, 210))

cols = [
    ("1  CAPTURE", (31, 111, 235), [
        "Characterise the legacy",
        "service before changing it",
        "",
        "• Golden-master store",
        "• Input / output / branches",
        "• Edge cases nobody",
        "  documented",
        "",
        "Best for: knowing what",
        "the old system really does"]),
    ("2  REPLAY", (46, 160, 67), [
        "Replay every case against",
        "the modern port",
        "",
        "• n=10,000 x 2 seeds",
        "• 0 false regressions",
        "  on a faithful port",
        "• 7/7 seeded faults caught",
        "",
        "Best for: catching silent",
        "rounding / timezone drift"]),
    ("3  CLASSIFY", (210, 120, 30), [
        "Label every divergence",
        "before anyone argues",
        "",
        "• Intended change",
        "• Legacy nondeterminism",
        "• Regression + minimised",
        "  failing case",
        "",
        "Best for: a migration",
        "gate, not a debate"]),
]
x = 60
for title, colour, lines in cols:
    d.rounded_rectangle([x, 200, x + 460, 820], 18, fill=(22, 27, 34),
                        outline=colour, width=4)
    d.text((x + 30, 230), title, font=font(38, True), fill=colour)
    y = 310
    for line in lines:
        d.text((x + 30, y), line, font=font(27), fill=(230, 237, 243))
        y += 42
    x += 500

d.text((60, 870), "8,723 regressions detected / 10,000  •  accuracy 9,990/10,000  •  coverage 21/24 branches",
       font=font(27, True), fill=(255, 255, 255))
d.text((60, 930), "Synthetic legacy service modelled in Python — no real WCF execution. Seeded faults, generated cases.",
       font=font(24), fill=(150, 160, 175))
d.text((60, 985), "github.com/tatpudiarvind/legacy-equivalence-harness",
       font=font(26), fill=(88, 166, 255))
img.save(os.path.join(os.path.dirname(__file__), "infographic.png"))
print("saved")
