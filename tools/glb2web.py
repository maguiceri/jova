"""Convierte un .glb en los archivos que usa la web:
  <nombre>.json        glTF con la geometría (la web publicada no acepta .glb)
  <nombre>-label.webp   la etiqueta, más liviana
  <nombre>.js          lo mismo, para abrir la página directo desde el archivo (file://)
Uso: python3 tools/glb2web.py img/ritual-03-rest.glb
"""
import json, struct, base64, io, sys, os
from PIL import Image

src = sys.argv[1]
base = os.path.splitext(src)[0]
name = os.path.basename(base)
b = open(src, 'rb').read()
L = struct.unpack('<I', b[12:16])[0]
j = json.loads(b[20:20 + L])
o = 20 + L
BL = struct.unpack('<I', b[o:o + 4])[0]
bin_ = b[o + 8:o + 8 + BL]
img = j['images'][0]
ibv = img['bufferView']
pv = j['bufferViews'][ibv]
png = bin_[pv.get('byteOffset', 0):pv.get('byteOffset', 0) + pv['byteLength']]
im = Image.open(io.BytesIO(png)).convert('RGB')
if im.width > 2048:
    im = im.resize((2048, round(im.height * 2048 / im.width)), Image.LANCZOS)
im.save(base + '-label.webp', 'WEBP', quality=86, method=6)
new = bytearray(); remap = {}; views = []
for i, v in enumerate(j['bufferViews']):
    if i == ibv:
        continue
    while len(new) % 4:
        new += b'\0'
    d = bin_[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]
    nv = dict(v); nv['byteOffset'] = len(new); new += d
    remap[i] = len(views); views.append(nv)
j['bufferViews'] = views
for a in j.get('accessors', []):
    if 'bufferView' in a:
        a['bufferView'] = remap[a['bufferView']]
img.pop('bufferView'); img.pop('mimeType', None); img['uri'] = name + '-label.webp'
j['buffers'] = [{'byteLength': len(new), 'uri': 'data:application/octet-stream;base64,' + base64.b64encode(bytes(new)).decode()}]
json.dump(j, open(base + '.json', 'w'), separators=(',', ':'))
lab = base64.b64encode(open(base + '-label.webp', 'rb').read()).decode()
open(base + '.js', 'w').write('/* Modelo 3D ' + name + ' para abrir la página directo desde el archivo (file://) */\n'
    'window.JOVAN_JARS=window.JOVAN_JARS||{};window.JOVAN_JARS[' + json.dumps(name) + ']='
    + json.dumps({'gltf': j, 'label': lab}, separators=(',', ':')) + ';\n')
print('ok', name, os.path.getsize(base + '.json'), os.path.getsize(base + '-label.webp'), os.path.getsize(base + '.js'))
