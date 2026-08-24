#!/usr/bin/env python3
"""
snapshot.py — sunburst interativo da estrutura de pastas.
Coloca na pasta mae e corre: python snapshot.py

Opcoes:
    --no-browser    gera o HTML mas nao abre o browser
    --out <path>    caminho de saida (default: snapshot.html)
    --depth <n>     profundidade maxima (default: sem limite)
"""

import json
import webbrowser
import argparse
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).parent

SKIP_NAMES = {
    ".DS_Store", "__pycache__", ".git", "Thumbs.db",
    "snapshot.html", "snapshot.py", "arvore.py",
}

# ---------------------------------------------------------------------------
# Sondagem
# ---------------------------------------------------------------------------

def fmt_size(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return (str(round(n)) + " " + unit) if unit == "B" else (("%.1f" % n) + " " + unit)
        n /= 1024
    return ("%.1f" % n) + " TB"


def tree_max_depth(node, d=0):
    if not node.get("children"):
        return d
    return max((tree_max_depth(c, d+1) for c in node["children"]), default=d)


def calc_ring(max_d, raio_util=270, r0=42):
    """RING em px para que todos os aneis caibam no raio util."""
    if max_d <= 0:
        return 50
    ring = int((raio_util - r0) / (max_d + 1))
    return max(ring, 10)   # minimo de 10px por anel


def build_tree(path, max_depth=None, depth=0):
    node = {"name": path.name, "type": "dir" if path.is_dir() else "file"}
    if path.is_file():
        try:
            node["size_fmt"] = fmt_size(path.stat().st_size)
        except OSError:
            node["size_fmt"] = "?"
        return node
    if max_depth is not None and depth >= max_depth:
        node["children"] = []
        return node
    try:
        entries = sorted(
            [e for e in path.iterdir() if e.name not in SKIP_NAMES],
            key=lambda e: (e.is_file(), e.name.lower()),
        )
    except PermissionError:
        node["children"] = []
        return node
    node["children"] = [build_tree(e, max_depth, depth + 1) for e in entries]
    return node


# ---------------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------------

CSS = """
  @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@300;400;500&display=swap');
  :root {
    --bg: #0f1117; --bg2: #171a23; --border: #252a3a;
    --text: #b8bccb; --dim: #4a4f68; --hi: #e4e6f0;
    --mono: 'IBM Plex Mono', monospace; --sans: 'IBM Plex Sans', sans-serif;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { height: 100%; }
  body {
    background: var(--bg); color: var(--text); font-family: var(--mono);
    font-size: 13px; display: flex; flex-direction: column;
    align-items: center; padding: 20px 16px 12px; min-height: 100vh;
  }
  header {
    width: 100%; max-width: 640px; display: flex; align-items: center;
    gap: 12px; flex-wrap: wrap; border-bottom: 1px solid var(--border);
    padding-bottom: 12px; margin-bottom: 14px;
  }
  header h1 { font-family: var(--sans); font-size: 14px; font-weight: 500; color: var(--hi); }
  .meta { font-size: 11px; color: var(--dim); }
  .btn {
    margin-left: auto; background: none; border: 1px solid var(--border);
    color: var(--dim); font-family: var(--mono); font-size: 11px;
    padding: 3px 9px; border-radius: 3px; cursor: pointer;
  }
  .btn:hover { border-color: var(--text); color: var(--hi); }
  #breadcrumb {
    width: 100%; max-width: 640px; min-height: 20px; margin-bottom: 8px;
    font-size: 12px; color: var(--dim); display: flex; gap: 4px;
    align-items: center; flex-wrap: wrap;
  }
  #breadcrumb .crumb { cursor: pointer; color: var(--dim); }
  #breadcrumb .crumb:hover { color: var(--hi); }
  #breadcrumb .current { color: var(--hi); cursor: default; }
  #breadcrumb .sep { color: var(--border); }
  svg#sb { display: block; cursor: default; }
  #hint { font-size: 11px; color: var(--dim); margin-bottom: 4px; text-align: center; }
  #tooltip {
    min-height: 18px; margin-top: 6px; font-size: 12px;
    color: var(--dim); text-align: center; font-family: var(--mono);
  }
  #legend {
    display: flex; gap: 16px; margin-top: 12px; font-size: 11px;
    color: var(--dim); flex-wrap: wrap; justify-content: center;
  }
  .leg { display: flex; align-items: center; gap: 5px; }
  .leg-dot { width: 10px; height: 10px; border-radius: 2px; flex-shrink: 0; }
"""

# ---------------------------------------------------------------------------
# JS — sem chavetas Python: escrito como string simples
# ---------------------------------------------------------------------------

JS = """
const CX = 290, CY = 290, R0 = 42, TAU = Math.PI * 2;
const DIR_COLORS = ["#C8C3F8","#A49FF0","#7F77DD","#534AB7","#3C3489","#26215C"];
const FILE_MAP = {wav:"#E8854A",mp3:"#E8854A",docx:"#4A90D9",doc:"#4A90D9",pdf:"#D94A4A",mp4:"#9B6DD4"};

function fileColor(name) {
  return FILE_MAP[(name.split('.').pop()||'').toLowerCase()] || "#888780";
}
function countLeaves(n) {
  if (!n.children || !n.children.length) return 1;
  return n.children.reduce(function(s,c) { return s + countLeaves(c); }, 0);
}
function arcPath(r1, r2, a1, a2) {
  var lg = (a2-a1) > Math.PI ? 1 : 0, c = Math.cos, s = Math.sin;
  return 'M'+(CX+r1*c(a1))+','+(CY+r1*s(a1))
       +' L'+(CX+r2*c(a1))+','+(CY+r2*s(a1))
       +' A'+r2+','+r2+' 0 '+lg+' 1 '+(CX+r2*c(a2))+','+(CY+r2*s(a2))
       +' L'+(CX+r1*c(a2))+','+(CY+r1*s(a2))
       +' A'+r1+','+r1+' 0 '+lg+' 0 '+(CX+r1*c(a1))+','+(CY+r1*s(a1))+'Z';
}

// --- zoom/pan state ---------------------------------------------------------
var vx = 0, vy = 0, vw = 580, vh = 580;
var isPanning = false, panStartX = 0, panStartY = 0, panStartVX = 0, panStartVY = 0;

function applyViewBox() {
  document.getElementById('sb').setAttribute('viewBox', vx+' '+vy+' '+vw+' '+vh);
}
function resetZoom() {
  vx = 0; vy = 0; vw = 580; vh = 580; applyViewBox();
}

document.addEventListener('DOMContentLoaded', function() {
  var svg = document.getElementById('sb');

  // scroll = zoom centrado no cursor
  svg.addEventListener('wheel', function(e) {
    e.preventDefault();
    var factor = e.deltaY < 0 ? 0.85 : 1.18;
    var rect = svg.getBoundingClientRect();
    var mx = vx + (e.clientX - rect.left) / rect.width  * vw;
    var my = vy + (e.clientY - rect.top)  / rect.height * vh;
    vw *= factor; vh *= factor;
    vx = mx - (e.clientX - rect.left) / rect.width  * vw;
    vy = my - (e.clientY - rect.top)  / rect.height * vh;
    applyViewBox();
  }, {passive: false});

  // botao do meio ou alt+drag = pan
  svg.addEventListener('mousedown', function(e) {
    if (e.button === 1 || e.altKey) {
      e.preventDefault();
      isPanning = true;
      panStartX = e.clientX; panStartY = e.clientY;
      panStartVX = vx; panStartVY = vy;
      svg.style.cursor = 'grabbing';
    }
  });
  window.addEventListener('mousemove', function(e) {
    if (!isPanning) return;
    var rect = document.getElementById('sb').getBoundingClientRect();
    vx = panStartVX - (e.clientX - panStartX) * (vw / rect.width);
    vy = panStartVY - (e.clientY - panStartY) * (vh / rect.height);
    applyViewBox();
  });
  window.addEventListener('mouseup', function() {
    if (isPanning) {
      isPanning = false;
      document.getElementById('sb').style.cursor = '';
    }
  });

  document.getElementById('btn-reset').addEventListener('click', function() {
    resetZoom();
  });
});

// --- render -----------------------------------------------------------------
var currentRoot = DATA, history = [];

function render(root) {
  var svg = document.getElementById('sb');
  svg.innerHTML = '';
  resetZoom();

  var inDrill = history.length > 0;

  // arvore de fundo esbatida (raiz original)
  if (inDrill) {
    var gBg = document.createElementNS('http://www.w3.org/2000/svg','g');
    gBg.setAttribute('opacity','0.15');
    gBg.setAttribute('pointer-events','none');
    drawTree(history[0], gBg, 0, -Math.PI/2, -Math.PI/2 + TAU, false);
    svg.appendChild(gBg);
  }

  // arvore do ramo atual, interativa
  var gFg = document.createElementNS('http://www.w3.org/2000/svg','g');
  drawTree(root, gFg, 0, -Math.PI/2, -Math.PI/2 + TAU, true);
  svg.appendChild(gFg);

  // circulo central
  var circle = document.createElementNS('http://www.w3.org/2000/svg','circle');
  circle.setAttribute('cx', CX); circle.setAttribute('cy', CY);
  circle.setAttribute('r', R0-3);
  circle.setAttribute('fill', inDrill ? '#534AB7' : '#3C3489');
  circle.setAttribute('stroke','#0f1117');
  circle.setAttribute('stroke-width','2');
  circle.style.cursor = inDrill ? 'pointer' : 'default';
  if (inDrill) {
    circle.addEventListener('click', function() {
      currentRoot = history.pop();
      render(currentRoot);
      updateBC();
    });
  }
  svg.appendChild(circle);

  var ct = document.createElementNS('http://www.w3.org/2000/svg','text');
  ct.setAttribute('x', CX); ct.setAttribute('y', CY);
  ct.setAttribute('text-anchor','middle');
  ct.setAttribute('dominant-baseline','central');
  ct.setAttribute('font-size', inDrill ? '20' : '12');
  ct.setAttribute('font-family',"'IBM Plex Sans',sans-serif");
  ct.setAttribute('fill','#ede9ff');
  ct.setAttribute('pointer-events','none');
  ct.textContent = inDrill ? '\u2190' : root.name;
  svg.appendChild(ct);
}

function drawTree(root, g, startDepth, a1, a2, interactive) {
  var total = countLeaves(root);
  var cur = a1;
  var children = root.children || [];
  for (var i = 0; i < children.length; i++) {
    var child = children[i];
    var end = cur + (a2 - a1) * countLeaves(child) / total;
    drawNode(child, g, startDepth, cur, end, interactive);
    cur = end;
  }
}

function drawNode(node, g, depth, a1, a2, interactive) {
  if (a2 - a1 < 0.008) return;
  var r1 = R0 + depth*RING, r2 = r1 + RING - 2;
  var gap = Math.min(0.01, (a2-a1)*0.06);
  var ga1 = a1+gap, ga2 = a2-gap;
  if (ga2 <= ga1) return;

  var p = document.createElementNS('http://www.w3.org/2000/svg','path');
  p.setAttribute('d', arcPath(r1, r2, ga1, ga2));
  p.setAttribute('fill', node.type==='dir'
    ? DIR_COLORS[Math.min(depth, DIR_COLORS.length-1)]
    : fileColor(node.name));
  p.setAttribute('stroke','#0f1117');
  p.setAttribute('stroke-width','1.5');

  var canDrill = interactive && node.type==='dir' && (node.children||[]).length > 0;
  p.style.cursor = canDrill ? 'pointer' : 'default';
  p.style.transition = 'opacity .1s';

  if (interactive) {
    var label = node.name + (node.type==='dir' ? '/' : (node.size_fmt ? '  '+node.size_fmt : ''));
    (function(lbl, path, nd) {
      path.addEventListener('mouseenter', function() {
        path.style.opacity = '.72';
        document.getElementById('tooltip').textContent = lbl;
      });
      path.addEventListener('mouseleave', function() {
        path.style.opacity = '1';
        document.getElementById('tooltip').textContent = '';
      });
      if (canDrill) {
        path.addEventListener('click', function() {
          history.push(currentRoot);
          currentRoot = nd;
          render(nd);
          updateBC();
        });
      }
    })(label, p, node);
  }
  g.appendChild(p);

  var midR = (r1+r2)/2, midA = (ga1+ga2)/2, arcLen = (ga2-ga1)*midR;
  if (arcLen > 22) {
    var tx = CX+midR*Math.cos(midA), ty = CY+midR*Math.sin(midA);
    var t = document.createElementNS('http://www.w3.org/2000/svg','text');
    t.setAttribute('x', tx); t.setAttribute('y', ty);
    t.setAttribute('text-anchor','middle');
    t.setAttribute('dominant-baseline','central');
    var fs = arcLen > 48 ? 11 : 9;
    t.setAttribute('font-size', fs);
    t.setAttribute('font-family', "'IBM Plex Mono',monospace");
    t.setAttribute('fill', depth <= 1 ? '#1e1d2e' : '#ede9ff');
    t.setAttribute('pointer-events','none');
    var rot = midA*180/Math.PI, flip = (rot>90 && rot<270) ? 180 : 0;
    t.setAttribute('transform','rotate('+(rot+flip)+','+tx+','+ty+')');
    var mc = Math.floor(arcLen/(fs*0.62));
    t.textContent = node.name.length > mc ? node.name.slice(0,mc-1)+'\u2026' : node.name;
    g.appendChild(t);
  }

  if (node.children && node.children.length) {
    var total = countLeaves(node);
    var cur = a1;
    for (var i = 0; i < node.children.length; i++) {
      var child = node.children[i];
      var end = cur + (a2-a1)*countLeaves(child)/total;
      drawNode(child, g, depth+1, cur, end, interactive);
      cur = end;
    }
  }
}

function updateBC() {
  var bc = document.getElementById('breadcrumb');
  bc.innerHTML = '';
  var trail = history.concat([currentRoot]);
  trail.forEach(function(node, i) {
    var s = document.createElement('span');
    s.textContent = node.name;
    if (i < trail.length-1) {
      s.className = 'crumb';
      (function(n, idx) {
        s.addEventListener('click', function() {
          while (history.length > idx) history.pop();
          currentRoot = n;
          render(n);
          updateBC();
        });
      })(node, i);
    } else {
      s.className = 'current';
    }
    bc.appendChild(s);
    if (i < trail.length-1) {
      var sep = document.createElement('span');
      sep.className = 'sep';
      sep.textContent = ' / ';
      bc.appendChild(sep);
    }
  });
}

render(currentRoot);
updateBC();
"""

# ---------------------------------------------------------------------------
# Montar HTML por concatenacao
# ---------------------------------------------------------------------------

def build_html(title, timestamp, data_json, ring=50):
    js_init = 'const DATA = ' + data_json + ';\nconst RING = ' + str(ring) + ';\n'
    return (
        '<!DOCTYPE html>\n<html lang="pt">\n<head>\n'
        '<meta charset="UTF-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<title>Snapshot \u2014 ' + title + '</title>\n'
        '<style>\n' + CSS + '\n</style>\n'
        '</head>\n<body>\n'
        '<header>\n'
        '  <h1>&#128193; ' + title + '</h1>\n'
        '  <span class="meta">' + timestamp + '</span>\n'
        '  <button class="btn" id="btn-reset">reset zoom</button>\n'
        '</header>\n'
        '<div id="breadcrumb"></div>\n'
        '<div id="hint">scroll para zoom &nbsp;&middot;&nbsp; alt+drag para pan &nbsp;&middot;&nbsp; clique numa pasta para entrar</div>\n'
        '<svg id="sb" width="580" height="580" viewBox="0 0 580 580"></svg>\n'
        '<div id="tooltip"></div>\n'
        '<div id="legend">\n'
        '  <div class="leg"><div class="leg-dot" style="background:#7F77DD"></div>pasta</div>\n'
        '  <div class="leg"><div class="leg-dot" style="background:#4A90D9"></div>.docx</div>\n'
        '  <div class="leg"><div class="leg-dot" style="background:#E8854A"></div>.wav / .mp3</div>\n'
        '  <div class="leg"><div class="leg-dot" style="background:#9B6DD4"></div>.mp4</div>\n'
        '  <div class="leg"><div class="leg-dot" style="background:#D94A4A"></div>.pdf</div>\n'
        '  <div class="leg"><div class="leg-dot" style="background:#888780"></div>outros</div>\n'
        '</div>\n'
        '<script>\n' + js_init + JS +
        '\n</script>\n</body>\n</html>\n'
    )

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--out", default=None)
    parser.add_argument("--depth", type=int, default=None)
    args = parser.parse_args()

    print("A sondar: " + str(ROOT))
    tree = build_tree(ROOT, max_depth=args.depth)

    max_d = tree_max_depth(tree)
    ring  = calc_ring(max_d)
    print("Profundidade maxima: " + str(max_d) + "  RING=" + str(ring) + "px")

    html = build_html(
        title=ROOT.name,
        timestamp=datetime.now().strftime("%d/%m/%Y  %H:%M"),
        data_json=json.dumps(tree, ensure_ascii=False),
        ring=ring,
    )

    out = Path(args.out) if args.out else ROOT / "snapshot.html"
    out.write_text(html, encoding="utf-8")
    print("Gerado: " + str(out))

    if not args.no_browser:
        webbrowser.open(out.as_uri())


if __name__ == "__main__":
    main()