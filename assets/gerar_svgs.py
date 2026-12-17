"""Gera os SVGs do README (capa e cards de projeto).

Uso:  python assets/gerar_svgs.py
Requer: pip install fonttools brotli

As fontes (Familjen Grotesk e JetBrains Mono, licença OFL) ficam em
assets/fonts e são embutidas em cada SVG só com os caracteres usados, para o
GitHub mostrar a tipografia certa mesmo renderizando o SVG como imagem.
Para mudar um projeto, edite a lista PROJETOS e rode o script de novo.
"""

import base64
import io
from html import escape
from pathlib import Path

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont

AQUI = Path(__file__).parent
FONTES = AQUI / "fonts"
SAIDA = AQUI / "projetos"

# Paleta: tinta escura de editor e uma cor por tipo de conexão
COR = {
    "tinta": "#121A2B",
    "painel": "#1A2438",
    "borda": "#2E3B57",
    "texto": "#E8ECF4",
    "suave": "#A3AEC6",
    "entrada": "#5CC8E8",   # de onde vêm os dados
    "nucleo": "#A68BF5",    # onde a integração acontece
    "saida": "#F2B544",     # o que é entregue
    "robo": "#EF7B6C",      # automação/RPA
}

FAMILIAS = {
    "titulo": ("Familjen Grotesk", 700, "familjen-grotesk-latin-700-normal.woff2"),
    "rotulo": ("Familjen Grotesk", 600, "familjen-grotesk-latin-600-normal.woff2"),
    "texto": ("Familjen Grotesk", 400, "familjen-grotesk-latin-400-normal.woff2"),
    "mono": ("JetBrains Mono", 400, "jetbrains-mono-latin-400-normal.woff2"),
    "mono5": ("JetBrains Mono", 500, "jetbrains-mono-latin-500-normal.woff2"),
}

_cache = {}


def fonte(chave):
    if chave not in _cache:
        _cache[chave] = TTFont(FONTES / FAMILIAS[chave][2])
    return _cache[chave]


def largura(texto, chave, tamanho, espaco=0.0):
    f = fonte(chave)
    cmap = f.getBestCmap()
    hmtx = f["hmtx"]
    upm = f["head"].unitsPerEm
    total = sum(hmtx[cmap.get(ord(c), cmap[ord("?")])][0] for c in texto)
    return total * tamanho / upm + espaco * max(len(texto) - 1, 0)


class Texto:
    """Acumula os caracteres usados por fonte para gerar o subset."""

    def __init__(self):
        self.usados = {k: set() for k in FAMILIAS}

    def t(self, x, y, s, chave, tamanho, cor, anchor="start", espaco=0, extra=""):
        self.usados[chave].update(s)
        fam, peso, _ = FAMILIAS[chave]
        ls = f' letter-spacing="{espaco}"' if espaco else ""
        an = f' text-anchor="{anchor}"' if anchor != "start" else ""
        return (
            f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam}" font-weight="{peso}" '
            f'font-size="{tamanho}" fill="{cor}"{an}{ls}{extra}>{escape(s)}</text>'
        )

    def css_fontes(self):
        regras = []
        for chave, chars in self.usados.items():
            if not chars:
                continue
            fam, peso, arq = FAMILIAS[chave]
            f = TTFont(FONTES / arq)
            opts = Options()
            opts.flavor = "woff2"
            opts.layout_features = ["kern", "liga"]
            sub = Subsetter(options=opts)
            sub.populate(text="".join(sorted(chars)) + " ")
            sub.subset(f)
            buf = io.BytesIO()
            f.flavor = "woff2"
            f.save(buf)
            b64 = base64.b64encode(buf.getvalue()).decode()
            regras.append(
                f"@font-face{{font-family:'{fam}';font-weight:{peso};"
                f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}"
            )
        return "".join(regras)


def svg(w, h, corpo, txt, rotulo, css_extra=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img" aria-label="{escape(rotulo)}">'
        f"<style>{txt.css_fontes()}{css_extra}</style>{corpo}</svg>\n"
    )


# ---------------------------------------------------------------- capa
def no(x, y, w, h, rotulo, cor, txt, porta_esq=False, porta_dir=False):
    """Nó do diagrama: caixa com o nome do sistema e portas de conexão."""
    c = COR
    p = [f'<rect x="{x}" y="{y-h/2}" width="{w}" height="{h}" rx="8" fill="{c["painel"]}" stroke="{c["borda"]}" stroke-width="2"/>',
         f'<circle cx="{x+20}" cy="{y}" r="5" fill="{cor}"/>',
         txt.t(x + 34, y + 6, rotulo, "mono5", 17, c["texto"])]
    if porta_esq:
        p.append(f'<circle cx="{x}" cy="{y}" r="5" fill="{c["tinta"]}" stroke="{cor}" stroke-width="2.5"/>')
    if porta_dir:
        p.append(f'<circle cx="{x+w}" cy="{y}" r="5" fill="{c["tinta"]}" stroke="{cor}" stroke-width="2.5"/>')
    return "".join(p)


def capa():
    W, H = 1200, 500
    txt = Texto()
    c = COR
    corpo = [f'<rect width="{W}" height="{H}" fill="{c["tinta"]}"/>']
    # grade de pontos discreta, como a área de um editor de diagramas
    corpo.append('<defs><pattern id="pt" width="24" height="24" patternUnits="userSpaceOnUse">'
                 f'<circle cx="2" cy="2" r="1.3" fill="{c["borda"]}"/></pattern></defs>'
                 f'<rect x="560" width="{W-560}" height="{H}" fill="url(#pt)"/>')

    # texto
    corpo.append(txt.t(64, 160, "Weslley Larroza", "titulo", 66, c["texto"], espaco=-1.2))
    corpo.append(txt.t(66, 210, "Desenvolvedor full stack", "rotulo", 34, c["saida"]))
    corpo.append(txt.t(66, 274, "// conecto sistemas que não se falam", "mono", 19, c["suave"]))
    corpo.append(txt.t(66, 304, "// e automatizo o que ainda é manual", "mono", 19, c["suave"]))
    xt = 66
    for tec in ["C#/.NET", "Python", "TypeScript", "Flutter", "SQL"]:
        corpo.append(txt.t(xt, 400, tec, "mono5", 18, c["entrada"]))
        xt += largura(tec, "mono5", 18) + 20
    corpo.append(txt.t(66, 432, "Itajaí, SC", "mono", 17, c["suave"]))

    # diagrama: entradas -> núcleo -> saídas
    ys = [110, 200, 290, 380]
    entradas = ["E-mail", "Planilha", "ERP", "Site sem API"]
    saidas = [("Relatórios", c["saida"]), ("Painel web", c["saida"]), ("App mobile", c["saida"]), ("Robô RPA", c["robo"])]
    ex, ew = 584, 172
    nx, nw, ny, nh = 820, 150, 245, 150
    sx, sw = 1030, 150
    fios, pacotes = [], []
    for i, y in enumerate(ys):
        a = (ex + ew, y)
        b = (nx, ny - 45 + i * 30)
        d = f"M{a[0]} {a[1]} C{a[0]+45} {a[1]} {b[0]-45} {b[1]} {b[0]} {b[1]}"
        fios.append(f'<path d="{d}" fill="none" stroke="{c["entrada"]}" stroke-width="2.5" opacity=".55"/>')
        pacotes.append((d, c["entrada"], i * 0.45))
        a2 = (nx + nw, ny - 45 + i * 30)
        b2 = (sx, y)
        cor_s = saidas[i][1]
        d2 = f"M{a2[0]} {a2[1]} C{a2[0]+40} {a2[1]} {b2[0]-40} {b2[1]} {b2[0]} {b2[1]}"
        fios.append(f'<path d="{d2}" fill="none" stroke="{cor_s}" stroke-width="2.5" opacity=".55"/>')
        pacotes.append((d2, cor_s, 1.6 + i * 0.45))
    corpo += fios
    for i, (y, nome) in enumerate(zip(ys, entradas)):
        corpo.append(no(ex, y, ew, 46, nome, c["entrada"], txt, porta_dir=True))
    for i, (y, (nome, cor)) in enumerate(zip(ys, saidas)):
        corpo.append(no(sx, y, sw, 46, nome, cor, txt, porta_esq=True))
    # núcleo
    corpo.append(f'<rect x="{nx}" y="{ny-nh/2}" width="{nw}" height="{nh}" rx="12" fill="{c["painel"]}" stroke="{c["nucleo"]}" stroke-width="2.5"/>')
    corpo.append(txt.t(nx + nw / 2, ny - 4, "API", "titulo", 40, c["texto"], anchor="middle"))
    corpo.append(txt.t(nx + nw / 2, ny + 28, "/v1/integracao", "mono5", 15, c["nucleo"], anchor="middle"))
    # pacotes de dados correndo pelos fios
    css = []
    for k, (d, cor, atraso) in enumerate(pacotes):
        corpo.append(f'<circle class="pk p{k}" r="5" fill="{cor}"/>')
        css.append(f'.p{k}{{offset-path:path("{d}");animation-delay:{atraso:.2f}s}}')
    css.append(".pk{offset-distance:0%;opacity:0;animation:fluxo 3.2s cubic-bezier(.45,0,.55,1) infinite}"
               "@keyframes fluxo{0%{offset-distance:0%;opacity:0}8%{opacity:1}42%{offset-distance:100%;opacity:1}"
               "48%,100%{offset-distance:100%;opacity:0}}"
               "@media (prefers-reduced-motion:reduce){.pk{display:none}}")

    (AQUI / "capa.svg").write_text(
        svg(W, H, "".join(corpo), txt,
            "Weslley Larroza, desenvolvedor full stack. Conecto sistemas que não se falam e automatizo o que ainda é manual.",
            "".join(css)),
        encoding="utf-8",
    )


# ---------------------------------------------------------------- cards
PROJETOS = [
    dict(
        arq="fotos-de-carga", destaque=True, cor="entrada", area="mobile + api + nuvem",
        titulo="Fotos de Carga",
        desc=["App Android que funciona sem internet e API",
              "assinada que entrega as fotos a qualquer ERP,",
              "WMS ou painel. Multiempresa."],
        stack=["Flutter", "PHP 8", "MySQL", "Amazon S3", "HMAC"],
        numeros=[("3.900", ["fotos por minuto no", "teste de carga, 0 erros"]), ("63", ["testes automatizados"])],
    ),
    dict(arq="logiplan", cor="saida", area="web + 3d", titulo="LogiPlan",
         desc=["Monta a carga do veículo em 3D."],
         stack=["JavaScript", "Plotly.js"], acao="Abrir demo"),
    dict(arq="automacao-fiscal", cor="robo", area="rpa", titulo="Automação fiscal",
         desc=["Valida e transmite notas fiscais."],
         stack=["Python", "Playwright", "OpenCV"]),
    dict(arq="processador-transacoes", cor="nucleo", area="desafio técnico + back-end",
         titulo="Processador de transações",
         desc=["Cada transação uma vez, sem duplicar."],
         stack=["NestJS", "PostgreSQL", "SQS"]),
    dict(arq="eve-trade-circuit", cor="entrada", area="algoritmos + api", titulo="Arbitragem no EVE Online",
         desc=["Rota de maior lucro por volume."],
         stack=["Python", "OAuth", "Otimização"]),
]

# cor do ponto de cada tecnologia, como na barra de linguagens do GitHub
COR_TEC = {
    "Python": "#5CC8E8", "Flutter": "#5CC8E8", "JavaScript": "#F2B544", "Plotly.js": "#A68BF5",
    "PHP 8": "#A68BF5", "MySQL": "#F2B544", "Amazon S3": "#EF7B6C", "HMAC": "#A3AEC6",
    "Playwright": "#7FD1A0", "OpenCV": "#EF7B6C", "NestJS": "#EF7B6C", "PostgreSQL": "#5CC8E8",
    "SQS": "#F2B544", "OAuth": "#A68BF5", "Otimização": "#7FD1A0",
}


def tecnologias(x, y, itens, txt, max_x):
    out = []
    for item in itens:
        w = largura(item, "mono", 19) + 22
        if x + w > max_x:
            break
        out.append(f'<circle cx="{x+6:.1f}" cy="{y-6}" r="6" fill="{COR_TEC.get(item, COR["suave"])}"/>')
        out.append(txt.t(x + 20, y, item, "mono", 19, COR["texto"]))
        x += w + 18
    return "".join(out), x


def card(p):
    txt = Texto()
    c = COR
    destaque = p.get("destaque")
    W, H = (1200, 330) if destaque else (590, 280)
    cor = c[p["cor"]]
    corpo = [
        f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="10" fill="{c["painel"]}" stroke="{c["borda"]}" stroke-width="2"/>',
    ]
    x0 = 44
    corpo.append(txt.t(x0, 66, p["area"], "mono", 20, cor))
    corpo.append(txt.t(x0, 118, p["titulo"], "titulo", 50 if destaque else 42, c["texto"], espaco=-0.5))
    for i, l in enumerate(p["desc"]):
        corpo.append(txt.t(x0, 164 + i * 34, l, "texto", 26, c["suave"]))
    linha_tec, xf = tecnologias(x0, H - 44, p["stack"], txt, W - 30)
    corpo.append(linha_tec)
    if p.get("acao"):
        w = largura(p["acao"], "mono5", 19) + 32
        bx = W - 40 - w
        corpo.append(f'<rect x="{bx:.1f}" y="{H-74}" width="{w:.1f}" height="44" rx="8" fill="{c["saida"]}"/>')
        corpo.append(txt.t(bx + w / 2, H - 45, p["acao"], "mono5", 19, c["tinta"], anchor="middle"))
    if p.get("numeros"):
        nx = 830
        for i, (n, rot) in enumerate(p["numeros"]):
            yy = 104 + i * 122
            corpo.append(txt.t(nx, yy, n, "titulo", 62, c["saida"]))
            for j, l in enumerate(rot):
                corpo.append(txt.t(nx, yy + 34 + j * 26, l, "texto", 22, c["texto"]))
        corpo.append(f'<rect x="796" y="40" width="2" height="250" fill="{c["borda"]}"/>')
    rotulo = f'{p["titulo"]}: {" ".join(p["desc"])}'
    (SAIDA / f'{p["arq"]}.svg').write_text(svg(W, H, "".join(corpo), txt, rotulo), encoding="utf-8")


if __name__ == "__main__":
    SAIDA.mkdir(exist_ok=True)
    capa()
    for p in PROJETOS:
        card(p)
    print("SVGs gerados em", AQUI)
