"""planche.py <dossier> : range les vues de controle six par planche."""
import sys, glob
from PIL import Image, ImageDraw
d = sys.argv[1]; F = sorted([f for f in glob.glob(d+'/'+(sys.argv[2] if len(sys.argv) > 2 else '[01]*')+'.jpg') if 'planche' not in f]); W, H = 800, 450
for k in range(0, len(F), 6):
    p = Image.new('RGB', (W*2, H*3))
    for i, f in enumerate(F[k:k+6]):
        a = Image.open(f).convert('RGB').resize((W, H)); ImageDraw.Draw(a).text((8, 6), f[-20:], fill=(255, 255, 255)); p.paste(a, (i % 2*W, i//2*H))
    p.save(f'{d}/planche{k//6}.jpg', quality=88)
