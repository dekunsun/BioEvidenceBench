"""Build the transcription tool for the British Library IOR/H/375 test pages (exploratory).

    <venv with pillow-heif>/bin/python src/make_bl_transcription_tool.py
        -> results/bl/transcribe_test.html

One self-contained HTML page (photos embedded) that the author opens locally. For each test page of
data/bl/split.csv: the photograph (zoom with the wheel, drag to pan) and an empty text box. Nothing is
pre-filled: no OCR and no model text. Progress and minutes per page are kept in the browser
(localStorage); "Export" downloads one JSON file with every page's text, minutes and the photo's
SHA-256. Photos are converted from the HEIC originals in data/cache/bl/originals/ (private), resized to
2600 px on the long side, with all metadata (including GPS) removed. The HTML is not committed.
Rules for typing: docs/notes/bl_transcription_guide.md.
"""
from __future__ import annotations

import base64
import csv
import io
import json
from pathlib import Path

from PIL import Image, ImageOps
import pillow_heif

pillow_heif.register_heif_opener()
ROOT = Path(__file__).resolve().parents[1]
ORIG = ROOT / "data" / "cache" / "bl" / "originals"
OUT = ROOT / "results" / "bl" / "transcribe_test.html"


def jpeg_b64(path: Path) -> str:
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    im.thumbnail((2600, 2600))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=82)  # a fresh JPEG carries no EXIF/GPS
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def build() -> None:
    index = {r["file"]: r for r in csv.DictReader(open(ROOT / "data" / "bl" / "page_index.csv"))}
    test = [r["file"] for r in csv.DictReader(open(ROOT / "data" / "bl" / "split.csv")) if r["split"] == "test"]
    pages = []
    for f in sorted(test):
        r = index[f]
        pages.append({"file": f, "sha256": r["sha256"], "part": r["part"], "document": r["document"],
                      "folio": r["folio_seen"], "desc": r["description"], "img": jpeg_b64(ORIG / f)})
    html = TEMPLATE.replace("__DATA__", json.dumps(pages, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print(f"{OUT} ({len(pages)} pages, {OUT.stat().st_size / 1e6:.1f} MB)")


TEMPLATE = r"""<!doctype html>
<html lang="zh"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>IOR/H/375 transcription</title>
<style>
:root{--ink:#1d2433;--soft:#5b6475;--line:#d9dde5;--bg:#f6f7f9;--ok:#1e7d4f}
*{box-sizing:border-box}body{margin:0;font:14px/1.45 -apple-system,Segoe UI,Helvetica,Arial,sans-serif;color:var(--ink);background:var(--bg)}
header{display:flex;gap:10px;align-items:center;padding:8px 12px;background:#fff;border-bottom:1px solid var(--line);flex-wrap:wrap}
button,select{font:inherit;padding:4px 10px;border:1px solid var(--line);border-radius:6px;background:#fff;cursor:pointer}
button.primary{background:var(--ink);color:#fff;border-color:var(--ink)}
main{display:flex;height:calc(100vh - 50px)}
#wrap{flex:1.2;position:relative;overflow:hidden;background:#3b3f47;cursor:grab}
canvas{position:absolute;left:0;top:0}
#side{flex:1;display:flex;flex-direction:column;padding:10px;gap:8px;min-width:340px;background:#fff;border-left:1px solid var(--line)}
#meta{font-size:12.5px;color:var(--soft)}
#help{font-size:12px;color:var(--soft);background:var(--bg);border-radius:6px;padding:6px 8px;line-height:1.5}
textarea{flex:1;width:100%;font:15px/1.6 Georgia,'Times New Roman',serif;padding:10px;border:1px solid var(--line);border-radius:6px;resize:none;white-space:pre;overflow:auto}
#st{font-size:12px;color:var(--soft)}
</style></head><body>
<header><b>IOR/H/375 · 转录（测试页）</b><select id="pg"></select>
<button id="prev">← 上一页</button><button id="next">下一页 →</button>
<button id="done">标记完成</button><span id="prog"></span>
<button id="exp" class="primary">Export</button><span id="saved" style="font-size:12px;color:var(--soft)"></span></header>
<main><div id="wrap"><canvas id="cv"></canvas></div>
<div id="side"><div id="meta"></div>
<div id="help">一行写一行；拼写、大小写、标点照原样。上标照常打（Honble）。行上插入 <code>[+词]</code>，划掉 <code>[-词]</code>，
没把握 <code>[?词]</code>，认不出 <code>[illeg]</code>，页边 <code>[margin] …</code>，页脚提示词 <code>[catch] …</code>，页码不打。
滚轮缩放，拖动平移。进度自动存在本浏览器。</div>
<textarea id="tx" spellcheck="false" placeholder="在这里逐行转录这一页……"></textarea>
<div id="st"></div></div></main>
<script>
const PAGES=__DATA__, KEY='bl_ior_h375_transcribe_v1';
let st={};try{st=JSON.parse(localStorage.getItem(KEY)||'{}')}catch(e){st={}}
let pi=0,img=new Image(),z=1,ox=0,oy=0,pan=null,t0=Date.now();
const cv=document.getElementById('cv'),cx=cv.getContext('2d'),wrap=document.getElementById('wrap'),tx=document.getElementById('tx');
function rec(i){const f=PAGES[i].file;st[f]=st[f]||{text:'',seconds:0,done:false};return st[f]}
function tick(){if(document.hidden)return;const r=rec(pi);r.seconds+=Math.round((Date.now()-t0)/1000);t0=Date.now()}
function save(){try{localStorage.setItem(KEY,JSON.stringify(st));document.getElementById('saved').textContent='已保存 '+new Date().toLocaleTimeString()}catch(e){document.getElementById('saved').textContent='未能自动保存，请及时导出'}}
function prog(){const d=PAGES.filter((p,i)=>rec(i).done).length;document.getElementById('prog').textContent=d+' / '+PAGES.length+' 页完成'}
function status(){const r=rec(pi);document.getElementById('st').textContent=(r.done?'已完成 · ':'')+'本页用时约 '+Math.round(r.seconds/60)+' 分钟 · '+(r.text?r.text.split('\n').length:0)+' 行';document.getElementById('done').textContent=r.done?'取消完成':'标记完成'}
function fit(){const W=wrap.clientWidth,H=wrap.clientHeight;z=Math.min(W/img.width,H/img.height);ox=(W-img.width*z)/2;oy=(H-img.height*z)/2}
function draw(){cv.width=wrap.clientWidth;cv.height=wrap.clientHeight;cx.setTransform(1,0,0,1,0,0);cx.clearRect(0,0,cv.width,cv.height);cx.setTransform(z,0,0,z,ox,oy);cx.drawImage(img,0,0)}
function load(){const p=PAGES[pi];document.getElementById('pg').value=pi;document.getElementById('meta').textContent=p.file+' · '+p.part+' · '+p.document+(p.folio?' · folio '+p.folio:'')+' — '+p.desc;
tx.value=rec(pi).text;img=new Image();img.onload=()=>{fit();draw()};img.src=p.img;prog();status()}
const sel=document.getElementById('pg');PAGES.forEach((p,i)=>{const o=document.createElement('option');o.value=i;o.textContent=p.file.replace('.HEIC','')+' · '+p.document;sel.appendChild(o)});
sel.onchange=()=>{tick();save();pi=+sel.value;load()};
tx.addEventListener('input',()=>{rec(pi).text=tx.value;tick();save();status()});
document.getElementById('next').onclick=()=>{tick();save();if(pi<PAGES.length-1){pi++;load()}};
document.getElementById('prev').onclick=()=>{tick();save();if(pi>0){pi--;load()}};
document.getElementById('done').onclick=()=>{tick();const r=rec(pi);r.done=!r.done;save();prog();status()};
cv.addEventListener('mousedown',e=>{pan={x:e.clientX,y:e.clientY,ox,oy}});
window.addEventListener('mousemove',e=>{if(pan){ox=pan.ox+e.clientX-pan.x;oy=pan.oy+e.clientY-pan.y;draw()}});
window.addEventListener('mouseup',()=>{pan=null});
cv.addEventListener('wheel',e=>{e.preventDefault();const r=cv.getBoundingClientRect(),mx=e.clientX-r.left,my=e.clientY-r.top,f=Math.exp(-e.deltaY*0.0015),nz=Math.min(6,Math.max(0.05,z*f));ox=mx-(mx-ox)*nz/z;oy=my-(my-oy)*nz/z;z=nz;draw()},{passive:false});
window.addEventListener('resize',()=>{fit();draw()});
document.addEventListener('visibilitychange',()=>{if(!document.hidden)t0=Date.now();else{tick();save()}});
setInterval(()=>{tick();save();status()},30000);
document.getElementById('exp').onclick=()=>{tick();save();const out={tool:'bl_transcribe_v1',exported:new Date().toISOString(),guide:'docs/notes/bl_transcription_guide.md v0.1',
pages:PAGES.map((p,i)=>({file:p.file,sha256:p.sha256,document:p.document,done:rec(i).done,seconds:rec(i).seconds,text:rec(i).text}))};
const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(out,null,1)],{type:'application/json'}));a.download='bl_transcription_'+new Date().toISOString().slice(0,10)+'.json';a.click()};
load();
</script></body></html>
"""

if __name__ == "__main__":
    build()
