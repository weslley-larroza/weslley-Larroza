"""Gera os SVGs do README (capa e cards de projeto).

Uso:  python assets/gerar_svgs.py
Requer: pip install fonttools brotli

As fontes (Barlow, Barlow Condensed e Saira Stencil One, licença OFL) ficam em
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

# Paleta do porto: casco de navio, cores de contêiner e amarelo de sinalização
COR = {
    "cais": "#10202D",
    "cais2": "#172C3C",
    "linha": "#2B4457",
    "borda": "#3A5A72",
    "nevoa": "#E6EBEF",
    "mare": "#9FB3C2",
    "corten": "#B24A2E",
    "azul": "#2F6690",
    "verde": "#3F7356",
    "sinal": "#F0B43C",
}

# Tons mais claros das cores de contêiner, para texto sobre o fundo escuro
TOM_TEXTO = {"corten": "#E58466", "azul": "#7DB0DA", "verde": "#86BF9A", "sinal": "#F0B43C"}

FAMILIAS = {
    "titulo": ("Barlow Condensed", 700, "barlow-condensed-latin-700-normal.woff2"),
    "rotulo": ("Barlow Condensed", 600, "barlow-condensed-latin-600-normal.woff2"),
    "texto": ("Barlow", 400, "barlow-latin-400-normal.woff2"),
    "forte": ("Barlow", 500, "barlow-latin-500-normal.woff2"),
    "stencil": ("Saira Stencil One", 400, "saira-stencil-one-latin-400-normal.woff2"),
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


# ---------------------------------------------------------------- contêiner
def conteiner(x, y, w, h, cor, codigo, carga, txt, nervuras=True):
    """Contêiner visto de lado: nervuras verticais, cantoneiras e marcação em stencil."""
    p = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{cor}"/>']
    if nervuras:
        passo = 9
        xi = x + 10
        while xi < x + w - 8:
            p.append(
                f'<rect x="{xi}" y="{y+5}" width="3" height="{h-10}" fill="#000" opacity=".13"/>'
            )
            xi += passo
    # trilhos superior e inferior
    p.append(f'<rect x="{x}" y="{y}" width="{w}" height="5" fill="#000" opacity=".22"/>')
    p.append(f'<rect x="{x}" y="{y+h-5}" width="{w}" height="5" fill="#000" opacity=".28"/>')
    # cantoneiras
    for cx in (x, x + w - 9):
        for cy in (y, y + h - 9):
            p.append(f'<rect x="{cx}" y="{cy}" width="9" height="9" fill="#0B151E" opacity=".55"/>')
    # marcação
    p.append(txt.t(x + 18, y + 25, codigo, "stencil", 14, COR["nevoa"], espaco=1.2, extra=' opacity=".5"'))
    p.append(txt.t(x + w / 2, y + h - 20, carga, "stencil", 32, COR["nevoa"], anchor="middle", espaco=1))
    return "".join(p)


# ---------------------------------------------------------------- capa
def capa():
    W, H = 1200, 460
    txt = Texto()
    c = COR
    cais_y = 396  # linha do cais
    corpo = [f'<rect width="{W}" height="{H}" fill="{c["cais"]}"/>']

    # água abaixo do cais
    corpo.append(f'<rect x="0" y="{cais_y}" width="{W}" height="{H-cais_y}" fill="#0C1924"/>')
    for i, yy in enumerate(range(cais_y + 22, H, 16)):
        off = (i % 2) * 40
        corpo.append(
            f'<path d="M{off} {yy} ' + " ".join(f"q20 -5 40 0 t40 0" for _ in range(16)) +
            f'" fill="none" stroke="{c["linha"]}" stroke-width="1.5" opacity=".7"/>'
        )
    corpo.append(f'<rect x="0" y="{cais_y}" width="{W}" height="8" fill="{c["sinal"]}"/>')
    # faixas zebradas da borda do cais
    for xx in range(0, W, 36):
        corpo.append(f'<path d="M{xx} {cais_y} l12 0 l-8 8 l-12 0 z" fill="{c["cais"]}"/>')

    # texto
    corpo.append(txt.t(72, 158, "Weslley Larroza", "titulo", 96, c["nevoa"], espaco=-1))
    corpo.append(txt.t(76, 212, "Desenvolvedor full stack em Itajaí, SC", "rotulo", 36, c["sinal"]))
    linhas = [
        "APIs, robôs RPA e apps que tiram",
        "o trabalho manual da operação.",
    ]
    for i, l in enumerate(linhas):
        corpo.append(txt.t(76, 282 + i * 40, l, "texto", 30, c["mare"]))

    # pilha de contêineres (lado direito)
    cw, ch = 300, 86
    base_x = 576
    pilha = [
        # (coluna, nível, cor, código, carga)
        (0, 0, c["azul"], "WSLU 230517 2", "PYTHON"),
        (1, 0, c["verde"], "WSLU 230518 8", "FLUTTER"),
        (0, 1, c["corten"], "WSLU 230519 3", "C# / .NET"),
        (1, 1, c["azul"], "WSLU 230520 7", "SQL"),
    ]
    for col, nivel, cor, cod, carga in pilha:
        x = base_x + col * (cw + 12)
        y = cais_y - (nivel + 1) * ch
        corpo.append(conteiner(x, y, cw, ch, cor, cod, carga, txt))

    # contêiner sendo baixado pelo spreader (o único movimento da página)
    top_x = base_x + (cw + 12) // 2
    top_y = cais_y - 3 * ch
    desce = [
        f'<g class="desce">',
        # cabos que sobem para fora da imagem
        f'<rect x="{top_x+40}" y="-400" width="3" height="{top_y-14+400}" fill="{c["mare"]}" opacity=".6"/>',
        f'<rect x="{top_x+cw-43}" y="-400" width="3" height="{top_y-14+400}" fill="{c["mare"]}" opacity=".6"/>',
        # spreader
        f'<rect x="{top_x+10}" y="{top_y-16}" width="{cw-20}" height="12" fill="{c["sinal"]}"/>',
        f'<rect x="{top_x+10}" y="{top_y-16}" width="{cw-20}" height="3" fill="#000" opacity=".2"/>',
        conteiner(top_x, top_y, cw, ch, c["sinal"], "WSLU 230521 2", "JS / TS", txt).replace(
            f'fill="{c["nevoa"]}"', f'fill="{c["cais"]}"'
        ),
        "</g>",
    ]
    corpo.append("".join(desce))

    css = (
        ".desce{animation:baixar 2.2s cubic-bezier(.22,.8,.3,1) .5s both}"
        "@keyframes baixar{from{transform:translateY(-230px)}to{transform:translateY(0)}}"
        "@media (prefers-reduced-motion:reduce){.desce{animation:none}}"
    )
    (AQUI / "capa.svg").write_text(
        svg(W, H, "".join(corpo), txt,
            "Weslley Larroza, desenvolvedor full stack em Itajaí, SC. Automatizo a operação com APIs, robôs RPA e apps.",
            css),
        encoding="utf-8",
    )


# ---------------------------------------------------------------- cards
PROJETOS = [
    dict(
        arq="fotos-de-carga", destaque=True, cor="verde", area="Mobile, API e nuvem",
        titulo="Fotos de Carga",
        desc=["Fotos de cada carregamento, de várias empresas:",
              "app Android que funciona sem internet e API",
              "assinada para integrar a ERP, WMS ou painel."],
        stack=["Flutter", "PHP 8", "MySQL", "Amazon S3", "HMAC-SHA256"],
        numeros=[("3.900", ["fotos por minuto no", "teste de carga, 0 erros"]), ("63", ["testes automatizados"])],
    ),
    dict(arq="logiplan", cor="sinal", area="Web e 3D", titulo="LogiPlan",
         desc=["Monta a carga do veículo em 3D."],
         stack=["JavaScript", "Plotly.js", "Abrir demo"]),
    dict(arq="automacao-fiscal", cor="corten", area="RPA", titulo="Automação fiscal",
         desc=["Valida e transmite notas fiscais."],
         stack=["Python", "Playwright", "OpenCV"]),
    dict(arq="processador-transacoes", cor="azul", area="Desafio técnico, back-end",
         titulo="Processador de transações",
         desc=["Cada transação uma vez, sem duplicar."],
         stack=["NestJS", "PostgreSQL", "SQS"]),
    dict(arq="eve-trade-circuit", cor="azul", area="Algoritmos e API", titulo="Arbitragem no EVE Online",
         desc=["Rota de maior lucro por volume."],
         stack=["Python", "OAuth", "Otimização"]),
]


def chips(x, y, itens, txt, max_x):
    out = []
    for item in itens:
        cheio = item.startswith("Abrir")
        w = largura(item, "forte", 20) + 28
        if x + w > max_x:
            break
        out.append(
            f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="40" rx="3" '
            + (f'fill="{COR["sinal"]}"/>' if cheio else f'fill="none" stroke="{COR["borda"]}" stroke-width="2"/>')
        )
        out.append(txt.t(x + w / 2, y + 27, item, "forte", 20, COR["cais"] if cheio else COR["nevoa"], anchor="middle"))
        x += w + 8
    return "".join(out)


def card(p):
    txt = Texto()
    c = COR
    W, H = (1200, 340) if p.get("destaque") else (590, 280)
    cor = c[p["cor"]]
    corpo = [
        f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="6" fill="{c["cais2"]}" stroke="{c["borda"]}" stroke-width="2"/>',
        # faixa lateral na cor do "contêiner" da área
        f'<path d="M7 1h20v{H-2}h-20a6 6 0 0 1 -6 -6v{-(H-14)}a6 6 0 0 1 6 -6z" fill="{cor}"/>',
    ]
    x0 = 56
    destaque = p.get("destaque")
    corpo.append(txt.t(x0, 56, p["area"], "rotulo", 26, TOM_TEXTO[p["cor"]]))
    corpo.append(txt.t(x0, 108, p["titulo"], "titulo", 52 if destaque else 48, c["nevoa"]))
    for i, l in enumerate(p["desc"]):
        corpo.append(txt.t(x0, 152 + i * 34, l, "texto", 26, c["mare"]))
    y_chips = H - 68
    corpo.append(chips(x0, y_chips, p["stack"], txt, W - 30))
    if p.get("numeros"):
        nx = 830
        for i, (n, rot) in enumerate(p["numeros"]):
            yy = 100 + i * 120
            corpo.append(txt.t(nx, yy, n, "titulo", 64, c["sinal"]))
            for j, l in enumerate(rot):
                corpo.append(txt.t(nx, yy + 34 + j * 26, l, "forte", 22, c["nevoa"]))
        corpo.append(f'<rect x="796" y="40" width="2" height="260" fill="{c["borda"]}"/>')
    rotulo = f'{p["titulo"]}: {" ".join(p["desc"])}'
    (SAIDA / f'{p["arq"]}.svg').write_text(svg(W, H, "".join(corpo), txt, rotulo), encoding="utf-8")


if __name__ == "__main__":
    SAIDA.mkdir(exist_ok=True)
    capa()
    for p in PROJETOS:
        card(p)
    print("SVGs gerados em", AQUI)
