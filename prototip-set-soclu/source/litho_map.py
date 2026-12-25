"""Sample photo placed on the shade's map, and a blurred copy, as raw RGB bytes. Same placement as LUMIS/lampa/litofanie.py (front). System python with Pillow; table.py does the rest."""
import os
from PIL import Image, ImageFilter
D = os.path.dirname(os.path.abspath(__file__)) + "/"; W, H = 2048, 1024; BAND = round(H * .035); PH = H - 2 * BAND
img = Image.open(D + "pisica.png").convert("RGB"); canvas = Image.new("RGB", (W, H), (189, 189, 189)); dw = round(W * 190 / 360); PH = round(dw * img.height / img.width)      # the whole photo fits on the half you see; dots stay plain around it
r = img.resize((dw, PH), Image.LANCZOS); X, Y = W // 2 - round(dw * .54), (H - PH) // 2 - 10; canvas.paste(r, (X, Y))
open(D + "litho.raw", "wb").write(canvas.tobytes() + canvas.filter(ImageFilter.GaussianBlur(10)).tobytes()); print(X, Y, dw, PH)
import json; json.dump([X, Y, dw, PH], open(D + "litho.json", "w"))
