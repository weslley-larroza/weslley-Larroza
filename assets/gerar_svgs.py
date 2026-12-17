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
def no(x, y, w, h, rotulo, cor, txt, porta_esq=False, porta_dir=False, fs=17):
    """Nó do diagrama: caixa com o nome do sistema e portas de conexão."""
    c = COR
    p = [f'<rect x="{x}" y="{y-h/2}" width="{w}" height="{h}" rx="8" fill="{c["painel"]}" stroke="{c["borda"]}" stroke-width="2"/>',
         f'<circle cx="{x+20}" cy="{y}" r="5" fill="{cor}"/>',
         txt.t(x + 34, y + fs * 0.35, rotulo, "mono5", fs, c["texto"])]
    if porta_esq:
        p.append(f'<circle cx="{x}" cy="{y}" r="5" fill="{c["tinta"]}" stroke="{cor}" stroke-width="2.5"/>')
    if porta_dir:
        p.append(f'<circle cx="{x+w}" cy="{y}" r="5" fill="{c["tinta"]}" stroke="{cor}" stroke-width="2.5"/>')
    return "".join(p)


ENTRADAS = ["E-mail", "Planilha", "ERP", "Site sem API"]
SAIDAS = [("Relatórios", "saida"), ("Painel web", "saida"), ("App mobile", "saida"), ("Robô RPA", "robo")]


def diagrama(txt, ys, ex, ew, nx, nw, ny, nh, sx, sw, fs=17, nh_no=46):
    """Entradas -> API -> saídas, com pacotes de dados animados nos fios."""
    c = COR
    corpo, fios, pacotes = [], [], []
    passo = min(30, (nh - 60) / 3)
    for i, y in enumerate(ys):
        a = (ex + ew, y)
        b = (nx, ny - 1.5 * passo + i * passo)
        d = f"M{a[0]} {a[1]} C{a[0]+45} {a[1]} {b[0]-45} {b[1]} {b[0]} {b[1]}"
        fios.append(f'<path d="{d}" fill="none" stroke="{c["entrada"]}" stroke-width="2.5" opacity=".55"/>')
        pacotes.append((d, c["entrada"], i * 0.45))
        a2 = (nx + nw, b[1])
        b2 = (sx, y)
        cor_s = c[SAIDAS[i][1]]
        d2 = f"M{a2[0]} {a2[1]} C{a2[0]+40} {a2[1]} {b2[0]-40} {b2[1]} {b2[0]} {b2[1]}"
        fios.append(f'<path d="{d2}" fill="none" stroke="{cor_s}" stroke-width="2.5" opacity=".55"/>')
        pacotes.append((d2, cor_s, 1.6 + i * 0.45))
    corpo += fios
    for y, nome in zip(ys, ENTRADAS):
        corpo.append(no(ex, y, ew, nh_no, nome, c["entrada"], txt, porta_dir=True, fs=fs))
    for y, (nome, cor) in zip(ys, SAIDAS):
        corpo.append(no(sx, y, sw, nh_no, nome, c[cor], txt, porta_esq=True, fs=fs))
    corpo.append(f'<rect x="{nx}" y="{ny-nh/2}" width="{nw}" height="{nh}" rx="12" fill="{c["painel"]}" stroke="{c["nucleo"]}" stroke-width="2.5"/>')
    corpo.append(txt.t(nx + nw / 2, ny - 4, "API", "titulo", 40, c["texto"], anchor="middle"))
    corpo.append(txt.t(nx + nw / 2, ny + 28, "/v1/integracao", "mono5", 15, c["nucleo"], anchor="middle"))
    css = []
    for k, (d, cor, atraso) in enumerate(pacotes):
        corpo.append(f'<circle class="pk p{k}" r="5" fill="{cor}"/>')
        css.append(f'.p{k}{{offset-path:path("{d}");animation-delay:{atraso:.2f}s}}')
    css.append(".pk{offset-distance:0%;opacity:0;animation:fluxo 3.2s cubic-bezier(.45,0,.55,1) infinite}"
               "@keyframes fluxo{0%{offset-distance:0%;opacity:0}8%{opacity:1}42%{offset-distance:100%;opacity:1}"
               "48%,100%{offset-distance:100%;opacity:0}}"
               "@media (prefers-reduced-motion:reduce){.pk{display:none}}")
    return corpo, css


def grade(x, y, w, h):
    """Grade de pontos discreta, como a área de um editor de diagramas."""
    return ('<defs><pattern id="pt" width="24" height="24" patternUnits="userSpaceOnUse">'
            f'<circle cx="2" cy="2" r="1.3" fill="{COR["borda"]}"/></pattern></defs>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#pt)"/>')


ROTULO_CAPA = ("Weslley Larroza, desenvolvedor full stack. Conecto sistemas que não se falam "
               "e automatizo o que ainda é manual.")
TECS = ["C#/.NET", "Python", "TypeScript", "Flutter", "SQL"]


def capa():
    W, H = 1200, 500
    txt = Texto()
    c = COR
    corpo = [f'<rect width="{W}" height="{H}" fill="{c["tinta"]}"/>', grade(560, 0, W - 560, H)]
    corpo.append(txt.t(64, 160, "Weslley Larroza", "titulo", 66, c["texto"], espaco=-1.2))
    corpo.append(txt.t(66, 212, "Desenvolvedor full stack", "rotulo", 34, c["texto"], extra=' opacity=".82"'))
    corpo.append(txt.t(66, 280, "// conecto sistemas que não se falam", "mono", 21, c["suave"]))
    corpo.append(txt.t(66, 314, "// e automatizo o que ainda é manual", "mono", 21, c["suave"]))
    xt = 66
    for tec in TECS:
        corpo.append(txt.t(xt, 400, tec, "mono5", 20, c["entrada"]))
        xt += largura(tec, "mono5", 20) + 22
    corpo.append(txt.t(66, 434, "Itajaí, SC", "mono", 18, c["suave"]))
    d, css = diagrama(txt, [110, 200, 290, 380], 584, 172, 820, 150, 245, 150, 1030, 150)
    corpo += d
    (AQUI / "capa.svg").write_text(svg(W, H, "".join(corpo), txt, ROTULO_CAPA, "".join(css)), encoding="utf-8")


def capa_mobile():
    """Versão vertical da capa para telas estreitas: texto em cima, diagrama embaixo."""
    W, H = 720, 860
    txt = Texto()
    c = COR
    corpo = [f'<rect width="{W}" height="{H}" fill="{c["tinta"]}"/>', grade(0, 400, W, H - 400)]
    corpo.append(txt.t(44, 112, "Weslley Larroza", "titulo", 76, c["texto"], espaco=-1.4))
    corpo.append(txt.t(46, 170, "Desenvolvedor full stack", "rotulo", 40, c["texto"], extra=' opacity=".82"'))
    corpo.append(txt.t(46, 236, "// conecto sistemas que não se falam", "mono", 25, c["suave"]))
    corpo.append(txt.t(46, 274, "// e automatizo o que ainda é manual", "mono", 25, c["suave"]))
    xt = 46
    for tec in TECS:
        corpo.append(txt.t(xt, 344, tec, "mono5", 25, c["entrada"]))
        xt += largura(tec, "mono5", 25) + 22
    d, css = diagrama(txt, [490, 572, 654, 736], 24, 200, 280, 154, 613, 200, 490, 206, fs=21, nh_no=52)
    corpo += d
    (AQUI / "capa-mobile.svg").write_text(svg(W, H, "".join(corpo), txt, ROTULO_CAPA, "".join(css)), encoding="utf-8")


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
        w = largura(item, "mono", 22) + 24
        if x + w > max_x:
            break
        out.append(f'<circle cx="{x+7:.1f}" cy="{y-7}" r="7" fill="{COR_TEC.get(item, COR["suave"])}"/>')
        out.append(txt.t(x + 22, y, item, "mono", 22, COR["texto"]))
        x += w + 18
    return "".join(out), x


def card(p):
    txt = Texto()
    c = COR
    destaque = p.get("destaque")
    W, H = (1200, 350) if destaque else (590, 280)
    cor = c[p["cor"]]
    corpo = [
        f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="10" fill="{c["painel"]}" stroke="{c["borda"]}" stroke-width="2"/>',
    ]
    x0 = 44
    corpo.append(txt.t(x0, 66, p["area"], "mono", 22, cor))
    corpo.append(txt.t(x0, 118, p["titulo"], "titulo", 50 if destaque else 42, c["texto"], espaco=-0.5))
    for i, l in enumerate(p["desc"]):
        corpo.append(txt.t(x0, 168 + i * 38, l, "texto", 30, c["suave"]))
    linha_tec, xf = tecnologias(x0, H - 44, p["stack"], txt, W - 30)
    corpo.append(linha_tec)
    if p.get("acao"):
        w = largura(p["acao"], "mono5", 22) + 34
        bx = W - 40 - w
        corpo.append(f'<rect x="{bx:.1f}" y="{H-78}" width="{w:.1f}" height="48" rx="8" fill="{c["saida"]}"/>')
        corpo.append(txt.t(bx + w / 2, H - 46, p["acao"], "mono5", 22, c["tinta"], anchor="middle"))
    if p.get("numeros"):
        nx = 830
        for i, (n, rot) in enumerate(p["numeros"]):
            yy = 112 + i * 128
            corpo.append(txt.t(nx, yy, n, "titulo", 62, c["saida"]))
            for j, l in enumerate(rot):
                corpo.append(txt.t(nx, yy + 34 + j * 26, l, "texto", 22, c["texto"]))
        corpo.append(f'<rect x="796" y="44" width="2" height="262" fill="{c["borda"]}"/>')
    rotulo = f'{p["titulo"]}: {" ".join(p["desc"])}'
    (SAIDA / f'{p["arq"]}.svg').write_text(svg(W, H, "".join(corpo), txt, rotulo), encoding="utf-8")


# ---------------------------------------------------------------- ícones de contato
def icones():
    """Ícones de 48px na paleta da capa: site, LinkedIn e e-mail."""
    c = COR
    base = (f'<rect x="1" y="1" width="46" height="46" rx="10" fill="{c["painel"]}" '
            f'stroke="{c["borda"]}" stroke-width="2"/>')
    traco = f'fill="none" stroke="{c["texto"]}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"'
    desenhos = {
        "site": ("Site", f'<circle cx="24" cy="24" r="12" {traco}/>'
                 f'<ellipse cx="24" cy="24" rx="5.5" ry="12" {traco}/>'
                 f'<path d="M12 24h24M14 17.5h20M14 30.5h20" {traco}/>'),
        "linkedin": ("LinkedIn", f'<rect x="13.5" y="21" width="4.4" height="13" rx="1" fill="{c["texto"]}"/>'
                     f'<circle cx="15.7" cy="15.8" r="2.6" fill="{c["texto"]}"/>'
                     f'<path d="M22 34V21h4.2v1.9c.9-1.4 2.5-2.3 4.6-2.3 3.4 0 5.2 2.1 5.2 6V34h-4.4v-6.9'
                     f'c0-1.9-.8-2.9-2.3-2.9-1.6 0-2.9 1.1-2.9 3.1V34z" fill="{c["texto"]}"/>'),
        "email": ("E-mail", f'<rect x="12" y="15" width="24" height="18" rx="3" {traco}/>'
                  f'<path d="M13 17l11 8.5L35 17" {traco}/>'),
    }
    for arq, (rotulo, d) in desenhos.items():
        (AQUI / "contato").mkdir(exist_ok=True)
        (AQUI / "contato" / f"{arq}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 48 48" '
            f'role="img" aria-label="{rotulo}">{base}{d}</svg>\n', encoding="utf-8")


if __name__ == "__main__":
    SAIDA.mkdir(exist_ok=True)
    capa()
    capa_mobile()
    for p in PROJETOS:
        card(p)
    icones()
    print("SVGs gerados em", AQUI)
