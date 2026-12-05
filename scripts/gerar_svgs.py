"""Gera as artes animadas do README do perfil (Critical Role · Mighty Nein, RPG e gatinhos).

- dist/banner.svg   nome e frases à esquerda; à direita, Essek, Caleb (com o Frumpkin), Jester
                    e a minha gata escaminha num círculo arcano, sob as duas luas de Exandria
- dist/mochila.svg  bolsa de componentes: linguagens viram poções, números viram recursos e conquistas (com a Jester)
- dist/jornada.svg  Caleb e Essek atravessam o gráfico de contribuições rumo ao Beacon, onde a gata espera

Toda animação parte de um estado final visível: renderizadores que não rodam CSS
mostram a arte completa em vez de elementos vazios.

Só usa a biblioteca padrão do Python. Roda todo dia pelo GitHub Actions
(.github/workflows/atualizar-svgs.yml). Para rodar local:
    GITHUB_TOKEN=$(gh auth token) python scripts/gerar_svgs.py
"""
import json
import math
import os
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

USUARIO = os.environ.get("GITHUB_USER", "guxzi")
NOME = "Gustavo Zimmermann"
SAIDA = Path(__file__).resolve().parent.parent / "dist"

# Paleta: tinta da noite, ouro envelhecido de ficha de personagem e a luz da dunamancia
FUNDO_1, FUNDO_2 = "#12111f", "#0c1424"
CARTAO = "#171628"
BORDA = "#2a2944"
TEXTO, TEXTO_2 = "#f4f0e6", "#a7a3bb"
LAVANDA, ROXO, TEAL = "#b9a0ff", "#7c4dff", "#7fd6c8"
FOGO, OURO, ROSA, AZUL = "#ff9a52", "#ffd27a", "#ff86c8", "#5aa9ff"
DOURADO = "#cfae6e"  # ornamentos e títulos
FONTE = "'Segoe UI', Ubuntu, 'Helvetica Neue', Arial, sans-serif"
SERIFA = "Georgia, 'Palatino Linotype', 'Book Antiqua', 'Times New Roman', serif"
MONO = "Consolas, 'SFMono-Regular', 'DejaVu Sans Mono', monospace"


# ------------------------------------------------------------------ dados
CONSULTA = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
  }
}
"""


def buscar_dados():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("Defina GITHUB_TOKEN (no Actions ele já existe; local: gh auth token).")
    corpo = json.dumps({"query": CONSULTA, "variables": {"login": USUARIO}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=corpo,
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "readme-svgs"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        resposta = json.load(r)
    if "errors" in resposta:
        sys.exit(f"Erro da API: {resposta['errors']}")
    u = resposta["data"]["user"]
    cc = u["contributionsCollection"]

    linguagens = {}
    cores = {}
    estrelas = 0
    for repo in u["repositories"]["nodes"]:
        estrelas += repo["stargazerCount"]
        for e in repo["languages"]["edges"]:
            nome = e["node"]["name"]
            linguagens[nome] = linguagens.get(nome, 0) + e["size"]
            cores[nome] = e["node"]["color"] or ROXO

    dias = [d for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    return {
        "total": cc["contributionCalendar"]["totalContributions"],
        "commits": cc["totalCommitContributions"],
        "prs_issues": cc["totalPullRequestContributions"] + cc["totalIssueContributions"],
        "repos": u["repositories"]["totalCount"],
        "seguidores": u["followers"]["totalCount"],
        "estrelas": estrelas,
        "linguagens": sorted(linguagens.items(), key=lambda kv: -kv[1]),
        "cores": cores,
        "semanas": [w["contributionDays"] for w in cc["contributionCalendar"]["weeks"]],
        "dias": dias,
    }


def maior_sequencia(dias):
    melhor = atual = 0
    for d in dias:
        atual = atual + 1 if d["contributionCount"] > 0 else 0
        melhor = max(melhor, atual)
    return melhor


# ------------------------------------------------------------------ util SVG
def plural(n, um, varios):
    return f"{n} {um if n == 1 else varios}"


def esc(t):
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# Animações compartilhadas pelos mini personagens
ESTILO_CHIBI = [
    "@keyframes flutua { 0%,100% { transform: translateY(0) } 50% { transform: translateY(-7px) } }",
    ".flutua { animation: flutua 3.2s ease-in-out infinite; }",
    "@keyframes sombra { 0%,100% { transform: scale(1); opacity: .45 } 50% { transform: scale(.78); opacity: .22 } }",
    ".sombra { transform-box: fill-box; transform-origin: center; animation: sombra 3.2s ease-in-out infinite; }",
    "@keyframes capa { 0%,100% { transform: skewX(-4deg) } 50% { transform: skewX(4deg) } }",
    ".capa { transform-box: fill-box; transform-origin: 50% 0; animation: capa 3.6s ease-in-out infinite; }",
    "@keyframes labareda { 0%,100% { transform: scale(1,1) } 30% { transform: scale(.88,1.12) } 60% { transform: scale(1.08,.9) } }",
    ".labareda { transform-box: fill-box; transform-origin: 50% 100%; animation: labareda .7s ease-in-out infinite; }",
    "@keyframes pulsa { 0%,100% { opacity: .45 } 50% { opacity: 1 } }",
    ".pulsa { animation: pulsa 2.6s ease-in-out infinite; }",
    "@keyframes pisca_olho { 0%,94%,100% { transform: scaleY(1) } 97% { transform: scaleY(.1) } }",
    ".olho { transform-box: fill-box; transform-origin: center; animation: pisca_olho 5s infinite; }",
]


def ornamento(x, y, larg=46, cor=DOURADO, op=.7):
    """Filete com losango no meio, como divisória de livro de regras."""
    return (f'<g opacity="{op}"><path d="M{x - larg} {y} H{x - 7} M{x + 7} {y} H{x + larg}" stroke="{cor}" stroke-width="1"/>'
            f'<path d="M{x} {y - 4.2} L{x + 4.2} {y} L{x} {y + 4.2} L{x - 4.2} {y} Z" fill="none" stroke="{cor}" stroke-width="1.1"/>'
            f'<circle cx="{x}" cy="{y}" r="1.3" fill="{cor}"/>'
            f'<circle cx="{x - larg - 3}" cy="{y}" r="1.1" fill="{cor}"/><circle cx="{x + larg + 3}" cy="{y}" r="1.1" fill="{cor}"/></g>')


def moldura(w, h, conteudo, estilo=""):
    chibi = "\n  ".join(ESTILO_CHIBI)
    cantos = "".join(
        f'<path d="M{x} {y + 14 * sy} V{y} H{x + 14 * sx}" fill="none" stroke="{DOURADO}" stroke-opacity=".55" stroke-width="1.2"/>'
        f'<rect x="{x + 3 * sx - 1.6}" y="{y + 3 * sy - 1.6}" width="3.2" height="3.2" fill="{DOURADO}" fill-opacity=".6" '
        f'transform="rotate(45 {x + 3 * sx} {y + 3 * sy})"/>'
        for x, y, sx, sy in [(12, 12, 1, 1), (w - 12, 12, -1, 1), (12, h - 12, 1, -1), (w - 12, h - 12, -1, -1)]
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">
<defs>
  <linearGradient id="fundo" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="{FUNDO_1}"/><stop offset="1" stop-color="{FUNDO_2}"/>
  </linearGradient>
  <radialGradient id="vinheta" cx=".78" cy=".2" r=".7"><stop offset="0" stop-color="{ROXO}" stop-opacity=".16"/><stop offset="1" stop-color="{ROXO}" stop-opacity="0"/></radialGradient>
  <linearGradient id="arcano" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="{FOGO}"/><stop offset=".45" stop-color="{LAVANDA}"/><stop offset="1" stop-color="{TEAL}"/>
  </linearGradient>
  <linearGradient id="filete" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="{DOURADO}" stop-opacity="0"/><stop offset=".5" stop-color="{DOURADO}"/><stop offset="1" stop-color="{DOURADO}" stop-opacity="0"/>
  </linearGradient>
  <radialGradient id="brilhoLavanda"><stop offset="0" stop-color="{LAVANDA}" stop-opacity=".5"/><stop offset="1" stop-color="{LAVANDA}" stop-opacity="0"/></radialGradient>
  <radialGradient id="brilhoFogo"><stop offset="0" stop-color="{FOGO}" stop-opacity=".6"/><stop offset="1" stop-color="{FOGO}" stop-opacity="0"/></radialGradient>
  <radialGradient id="brilhoRosa"><stop offset="0" stop-color="{ROSA}" stop-opacity=".5"/><stop offset="1" stop-color="{ROSA}" stop-opacity="0"/></radialGradient>
  <radialGradient id="brilhoTeal"><stop offset="0" stop-color="{TEAL}" stop-opacity=".45"/><stop offset="1" stop-color="{TEAL}" stop-opacity="0"/></radialGradient>
  <radialGradient id="brilhoOuro"><stop offset="0" stop-color="{OURO}" stop-opacity=".35"/><stop offset="1" stop-color="{OURO}" stop-opacity="0"/></radialGradient>
  <radialGradient id="rubor"><stop offset="0" stop-color="#ff8fb0" stop-opacity=".75"/><stop offset="1" stop-color="#ff8fb0" stop-opacity="0"/></radialGradient>
  <linearGradient id="irisCaleb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1d3263"/><stop offset="1" stop-color="#7cc0ff"/></linearGradient>
  <linearGradient id="irisEssek" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3a1d7a"/><stop offset="1" stop-color="#cfa8ff"/></linearGradient>
  <linearGradient id="irisJester" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4a1c72"/><stop offset="1" stop-color="#ea92ff"/></linearGradient>
  <linearGradient id="irisGata" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8a5a12"/><stop offset="1" stop-color="#f6d35a"/></linearGradient>
</defs>
<style>
  text {{ font-family: {FONTE}; }}
  .mono {{ font-family: {MONO}; }}
  .serifa {{ font-family: {SERIFA}; }}
  @keyframes pisca {{ 0%,100% {{ opacity: .15 }} 50% {{ opacity: 1 }} }}
  {chibi}
  {estilo}
</style>
<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="16" fill="url(#fundo)" stroke="{BORDA}" stroke-width="1.5"/>
<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="16" fill="url(#vinheta)"/>
<rect x="8" y="8" width="{w - 16}" height="{h - 16}" rx="11" fill="none" stroke="{DOURADO}" stroke-opacity=".16" stroke-width="1"/>
{cantos}
{conteudo}
</svg>
"""


def estrelinhas(w, h, n, semente, topo=14, base=None):
    """Brilhinhos fixos que piscam (posições determinísticas)."""
    base = h - 14 if base is None else base
    out = []
    x = semente
    for i in range(n):
        x = (x * 1103515245 + 12345) % 2147483648
        px = 20 + (x % (w - 40))
        x = (x * 1103515245 + 12345) % 2147483648
        py = topo + (x % max(1, base - topo))
        dur = 2.2 + (i % 5) * 0.6
        cor = TEXTO if i % 4 else TEAL
        out.append(f'<circle cx="{px}" cy="{py}" r="{1 + (i % 3) * 0.5}" fill="{cor}" '
                   f'style="animation: pisca {dur:.1f}s ease-in-out {i * 0.37:.2f}s infinite; opacity:.2"/>')
    return "\n".join(out)


def faisca(x, y, r, cor, atraso=0.0, classe="pulsa"):
    """Estrelinha de quatro pontas."""
    k = r * 0.28
    return (f'<path class="{classe}" style="animation-delay: {atraso:.2f}s" fill="{cor}" '
            f'd="M{x} {y - r} Q{x + k} {y - k} {x + r} {y} Q{x + k} {y + k} {x} {y + r} '
            f'Q{x - k} {y + k} {x - r} {y} Q{x - k} {y - k} {x} {y - r} Z"/>')


def gira(cx, cy, dur, sentido=1):
    fim = 360 * sentido
    return (f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" '
            f'to="{fim} {cx} {cy}" dur="{dur}s" repeatCount="indefinite"/>')


def balanca(cx, cy, ang, dur, atraso=0.0):
    return (f'<animateTransform attributeName="transform" type="rotate" '
            f'values="{-ang} {cx} {cy};{ang} {cx} {cy};{-ang} {cx} {cy}" keyTimes="0;.5;1" '
            f'calcMode="spline" keySplines=".45 0 .55 1;.45 0 .55 1" dur="{dur}s" begin="-{atraso}s" repeatCount="indefinite"/>')


# ------------------------------------------------------------------ mini personagens
# Desenhados em coordenadas locais: centro da cabeça em (0, 0). Proporção chibi:
# a cabeça (uns 55px) é maior que o corpo (uns 40px). Todo traço usa a cor de
# contorno do próprio personagem, com cantos arredondados.

def _n(v):
    """Número curto para o SVG (sem -0.0 nem casas sobrando)."""
    s = f"{v:.1f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def traco(cor, largura=1.6):
    return f'stroke="{cor}" stroke-width="{largura}" stroke-linejoin="round" stroke-linecap="round"'


def olho(cx, cy, grad, linha, lado, rx=5.6, ry=7.0):
    """Olho grande de anime: íris em degradê, pupila, dois brilhos e cílio de cima."""
    k = lado
    return (f'<g class="olho">'
            f'<ellipse cx="{_n(cx)}" cy="{_n(cy)}" rx="{rx}" ry="{ry}" fill="url(#{grad})" {traco(linha, 1.1)}/>'
            f'<ellipse cx="{_n(cx)}" cy="{_n(cy + ry * .2)}" rx="{_n(rx * .5)}" ry="{_n(ry * .52)}" fill="{linha}" opacity=".8"/>'
            f'<circle cx="{_n(cx + rx * .36)}" cy="{_n(cy - ry * .38)}" r="{_n(rx * .42)}" fill="#fff"/>'
            f'<circle cx="{_n(cx - rx * .38)}" cy="{_n(cy + ry * .45)}" r="{_n(rx * .2)}" fill="#fff" opacity=".9"/>'
            f'<path d="M{_n(cx - rx - 1)} {_n(cy - ry * .5)} Q{_n(cx)} {_n(cy - ry * 1.4)} {_n(cx + rx + 1)} {_n(cy - ry * .5)}" '
            f'fill="none" {traco(linha, 2.3)}/>'
            f'<path d="M{_n(cx + (rx + .6) * k)} {_n(cy - ry * .56)} l{_n(2.2 * k)} -1.8" fill="none" {traco(linha, 1.7)}/>'
            f'</g>')


def bochechas(dx=14.5, cy=10.0, rx=5.6, ry=3.2):
    return (f'<ellipse cx="{-dx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#rubor)"/>'
            f'<ellipse cx="{dx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#rubor)"/>')


def frumpkin():
    """Frumpkin, o gato feérico do Caleb: laranja, listrado e de olhinhos fechados."""
    lar, lis, lin, cre = "#f3a95e", "#cc7434", "#7a3f18", "#fff1df"
    L = traco(lin, 1.4)
    return f"""<g>
  <g>{balanca(7, 13, 14, 2.4)}
    <path d="M7 13 C18 16 21 5 15 0" fill="none" {traco(lin, 5.6)}/>
    <path d="M7 13 C18 16 21 5 15 0" fill="none" {traco(lar, 3.2)}/>
  </g>
  <ellipse cx="2" cy="10" rx="10.5" ry="7.5" fill="{lar}" {L}/>
  <path d="M-1 4 q1 3 0 6 M3 3.6 q1 3 0 6.4 M7 4.4 q1 3 0 5.6" fill="none" stroke="{lis}" stroke-width="1.2" stroke-linecap="round"/>
  <ellipse cx="-3" cy="16.6" rx="3" ry="2.1" fill="{cre}" {L}/><ellipse cx="4" cy="16.8" rx="3" ry="2.1" fill="{cre}" {L}/>
  <path d="M-9.5 -2 L-10.5 -13 L-2.6 -7.4 Z" fill="{lar}" {L}/><path d="M9.5 -2 L10.5 -13 L2.6 -7.4 Z" fill="{lar}" {L}/>
  <path d="M-8.4 -4.6 L-9 -10 L-5.4 -7.4 Z M8.4 -4.6 L9 -10 L5.4 -7.4 Z" fill="#ff9fb4"/>
  <ellipse cx="0" cy="0" rx="10.5" ry="8.6" fill="{lar}" {L}/>
  <path d="M-3 -8.2 l.7 3 M0 -8.6 v3.2 M3 -8.2 l-.7 3" fill="none" stroke="{lis}" stroke-width="1.2" stroke-linecap="round"/>
  <ellipse cx="0" cy="3.6" rx="4.8" ry="3.3" fill="{cre}"/>
  <path d="M-6.6 0.4 q2.1 -2.4 4.2 0 M2.4 0.4 q2.1 -2.4 4.2 0" fill="none" {traco(lin, 1.4)}/>
  <path d="M-1.1 2.4 h2.2 l-1.1 1.2 Z" fill="#ff8fa8"/>
  <path d="M-1.8 4.6 q.9 1 1.8 0 q.9 1 1.8 0" fill="none" {traco(lin, .9)}/>
  <ellipse cx="-6.4" cy="3.6" rx="2.4" ry="1.4" fill="url(#rubor)"/><ellipse cx="6.4" cy="3.6" rx="2.4" ry="1.4" fill="url(#rubor)"/>
</g>"""


def mini_caleb():
    """Caleb Widogast: cabelo ruivo bagunçado, casaco surrado, cachecol, livro de magias, fogo na mão e o Frumpkin no ombro."""
    pele, linha = "#f8dfcc", "#5a3326"
    cab, cab_s, cab_l = "#c65c3b", "#98432c", "#ec9a72"
    casaco, casaco_s = "#7a5a43", "#5c4231"
    L = traco(linha)
    return f"""<path d="M-28 -2 C-32 14 -30 26 -21 31 L21 31 C30 26 32 14 28 -2 Z" fill="{cab_s}" {L}/>
<rect x="-10" y="51" width="8.5" height="10" rx="3.2" fill="#3b2b24" {L}/>
<rect x="1.5" y="51" width="8.5" height="10" rx="3.2" fill="#3b2b24" {L}/>
<path d="M-14 20 Q-19 36 -21 53 Q0 58.5 21 53 Q19 36 14 20 Z" fill="{casaco}" {L}/>
<path d="M-6 21 L-6.6 52.6 Q0 54 6.6 52.6 L6 21 Z" fill="#efe4cf"/>
<path d="M-6 21 L-7 54.4 M6 21 L7 54.4" fill="none" stroke="{casaco_s}" stroke-width="1.5"/>
<path d="M-14 24 Q-22 31 -21 41 L-15 42 Q-15 34 -11 28 Z" fill="{casaco}" {L}/>
<g transform="rotate(-12 -17 44)">
  <rect x="-25" y="37" width="14" height="16" rx="2" fill="#7d2f3d" {L}/>
  <rect x="-23.4" y="38.6" width="2.2" height="12.8" fill="#f1e3c3"/>
  <path d="M-15.6 41.2 l1.1 2.3 2.5 .35 -1.8 1.7 .45 2.5 -2.25 -1.2 -2.25 1.2 .45 -2.5 -1.8 -1.7 2.5 -.35 Z" fill="#f2c45a"/>
</g>
<circle cx="-14.6" cy="44" r="3.5" fill="{pele}" {L}/>
<path d="M13 24 Q22 26 26 34 L21 37.4 Q18 31 11 30 Z" fill="{casaco}" {L}/>
<circle cx="24.4" cy="35.4" r="3.7" fill="{pele}" {L}/>
<circle cx="25" cy="23" r="15" fill="url(#brilhoFogo)" class="pulsa"/>
<g class="labareda"><path d="M25 11 C31.5 18 32.5 24.5 29.2 28.6 Q25 32.2 20.8 28.6 C17.5 24.5 18.5 18 25 11 Z" fill="{FOGO}"/>
<path d="M25 18.4 C28.2 22 28.7 25.6 27 27.8 Q25 29.4 23 27.8 C21.3 25.6 21.8 22 25 18.4 Z" fill="#ffe39a"/></g>
<path d="M-15 16.5 Q0 26 15 16.5 L16.4 23 Q0 32 -16.4 23 Z" fill="#6c5a8f" {L}/>
<path d="M3.4 25.6 L8.6 40.4 L2.6 41.8 L.4 27.4 Z" fill="#5d4c7e" {L}/>
<ellipse cx="0" cy="0" rx="26" ry="24" fill="{pele}" {L}/>
<path d="M-27 7 C-32 -18 -15 -31 2 -30 C20 -29 32 -17 27 7 Q25 -1 20 -4 Q20 3 16 5 Q14 -3 9 -8 Q8 0 3 2 Q1 -5 -4 -9 Q-4 -1 -9 1 Q-11 -5 -16 -7 Q-17 1 -21 3 Q-24 -1 -27 7 Z" fill="{cab}" {L}/>
<path d="M-27 2 C-31 12 -29 20 -24 25 C-25 17 -24 10 -21 4 Z" fill="{cab}" {L}/>
<path d="M27 2 C31 12 29 20 24 25 C25 17 24 10 21 4 Z" fill="{cab}" {L}/>
<path d="M3 -29.6 Q8 -40 14.6 -37 Q8.4 -35.6 7.4 -29" fill="{cab}" {L}/>
<path d="M-12 -24 Q-16 -17 -17 -10 M2 -26.6 Q0 -20 -1 -14 M14 -23 Q17 -17 17 -11" fill="none" stroke="{cab_l}" stroke-width="1.4" stroke-linecap="round" opacity=".85"/>
<path d="M-15 -5 Q-11 -7.4 -6.6 -7.2 M6.6 -7.2 Q11 -7.4 15 -5" fill="none" {traco(cab_s, 1.6)}/>
{olho(-10.4, 5, "irisCaleb", "#29223f", -1)}{olho(10.4, 5, "irisCaleb", "#29223f", 1)}
{bochechas()}
<path d="M-2.6 14.4 Q0 16.6 2.6 14.4" fill="none" {traco(linha, 1.4)}/>
<g transform="translate(-33,13)">{frumpkin()}</g>"""


def mini_essek():
    """Essek Thelyss: pele lavanda, cabelo branco de lado, orelhas longas, gola de pelo e o relógio da dunamancia."""
    pele, pele_s, linha = "#aca8dc", "#8d88c4", "#362a63"
    cab, cab_s = "#f6f4fd", "#c9c4e8"
    manto, manto_s = "#43327f", "#2b2058"
    L = traco(linha)
    marcas = "".join(
        f'<line x1="0" y1="-33" x2="0" y2="{-36.5 if i % 3 else -39.5}" stroke="{LAVANDA}" stroke-width="{1.3 if i % 3 else 2}" '
        f'transform="rotate({i * 30} 0 0)"/>'
        for i in range(12)
    )
    relogio = f"""<g transform="translate(0,12)">
  <circle r="54" fill="url(#brilhoLavanda)" class="pulsa"/>
  <circle r="42" fill="none" stroke="{LAVANDA}" stroke-opacity=".4" stroke-width="1.4" stroke-dasharray="2 5">{gira(0, 0, 40, -1)}</circle>
  <circle r="37" fill="{ROXO}" fill-opacity=".08" stroke="{LAVANDA}" stroke-opacity=".6" stroke-width="1.4"/>
  <g stroke-linecap="round" opacity=".8">{marcas}</g>
  <g><line x1="0" y1="0" x2="0" y2="-28" stroke="{LAVANDA}" stroke-width="1.8" stroke-linecap="round"/>{gira(0, 0, 9)}</g>
</g>"""
    pelo = [(-24, 18, 6.6), (-17, 23.5, 7.6), (-8, 26.6, 7.8), (0, 27.4, 7.8), (8, 26.6, 7.8), (17, 23.5, 7.6), (24, 18, 6.6)]
    gola = "".join(f'<circle cx="{x}" cy="{y}" r="{r + 1.5}" fill="{linha}"/>' for x, y, r in pelo)
    gola += "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#e2def2"/>' for x, y, r in pelo)
    gola += "".join(f'<circle cx="{x - .8}" cy="{y - 1.4}" r="{r * .72:.1f}" fill="#fbfaff"/>' for x, y, r in pelo)
    return f"""{relogio}
<g class="capa"><path d="M-16 19 C-37 34 -35 58 -21 70 Q0 64 21 70 C35 58 37 34 16 19 Z" fill="{manto_s}" {L}/></g>
<path d="M-13 21 Q-18 40 -15 57 Q-7 62.6 0 67.6 Q7 62.6 15 57 Q18 40 13 21 Z" fill="{manto}" {L}/>
<path d="M0 32 V66" stroke="{LAVANDA}" stroke-opacity=".55" stroke-width="1.3"/>
<path d="M-14.6 56 Q-7 61.4 0 66 Q7 61.4 14.6 56" fill="none" stroke="{LAVANDA}" stroke-opacity=".6" stroke-width="1.2"/>
<g>
  <line x1="0" y1="42" x2="0" y2="56" stroke="{LAVANDA}" stroke-width="1.4"/>
  <circle cx="0" cy="61" r="6" fill="url(#brilhoLavanda)"/>
  <circle cx="0" cy="61" r="4.4" fill="#2b2058" stroke="#e9deff" stroke-width="1.6"/>
  <circle cx="0" cy="61" r="1.3" fill="#e9deff"/>
  {balanca(0, 42, 12, 2.6)}
</g>
<path d="M-13 25 Q-17.4 36 -8.4 42.4 L-3.6 38.4 Q-9.4 33.6 -8.4 26 Z" fill="{manto}" {L}/>
<path d="M13 25 Q17.4 36 8.4 42.4 L3.6 38.4 Q9.4 33.6 8.4 26 Z" fill="{manto}" {L}/>
<circle cx="-4.2" cy="40.6" r="3.3" fill="{pele}" {L}/><circle cx="4.2" cy="40.6" r="3.3" fill="{pele}" {L}/>
{gola}
<ellipse cx="0" cy="-3" rx="27" ry="25" fill="{cab_s}" {L}/>
<path d="M-23 -1 C-33 -5 -42 -11 -50 -16.5 C-44 -4 -34 6 -22 8.5 Z" fill="{pele}" {L}/>
<path d="M-26 1.4 C-33 -1.6 -39 -5.6 -43.6 -9.6 C-38.6 -3 -32.6 3 -25.4 5.4 Z" fill="{pele_s}"/>
<path d="M23 -1 C33 -5 42 -11 50 -16.5 C44 -4 34 6 22 8.5 Z" fill="{pele}" {L}/>
<path d="M26 1.4 C33 -1.6 39 -5.6 43.6 -9.6 C38.6 -3 32.6 3 25.4 5.4 Z" fill="{pele_s}"/>
<circle cx="-34" cy="5" r="2.3" fill="none" stroke="#efe9ff" stroke-width="1.2"/><circle cx="34" cy="5" r="2.3" fill="none" stroke="#efe9ff" stroke-width="1.2"/>
<ellipse cx="0" cy="0" rx="26" ry="24" fill="{pele}" {L}/>
<path d="M-27 6 C-31 -19 -14 -31 3 -30 C21 -29 31 -17 27 5 C26 -5 21 -11 14 -13 C9 -5 -3 -2.4 -15 -2.4 C-20 -1.6 -24 1.6 -27 6 Z" fill="{cab}" {L}/>
<path d="M14 -13 C25 -7 28.6 7 22 21 C21 9 17 1 9.6 -7.4 Z" fill="{cab}" {L}/>
<path d="M-26 2 C-29 10 -27 16 -23 20 C-24 12 -23 6 -20 1 Z" fill="{cab}" {L}/>
<path d="M-6 -26 C-2 -16 2 -10 8 -8 M6 -27 C10 -20 14 -16 18 -12 M-16 -21 C-14 -12 -10 -7 -4 -5" fill="none" stroke="{cab_s}" stroke-width="1.2" stroke-linecap="round"/>
<path d="M-15 -4.4 Q-11 -6.4 -6.6 -5.6 M6.6 -6.6 Q11 -8.6 15 -6.4" fill="none" {traco(cab_s, 1.6)}/>
{olho(-10.4, 5, "irisEssek", "#2a2050", -1)}{olho(10.4, 5, "irisEssek", "#2a2050", 1)}
{bochechas()}
<path d="M-3 14 Q1 16 4.6 13" fill="none" {traco(linha, 1.4)}/>"""


def mini_jester():
    """Jester Lavorre: tiefling azul, chifrinhos, sardas, laços cor-de-rosa, rabinho e o pirulito gigante."""
    pele, pele_s, linha = "#85b9f3", "#649be1", "#22407a"
    cab, cab_s = "#2f62c8", "#21499e"
    vest, vest_s = "#2f8068", "#235f4e"
    L = traco(linha)
    laco = lambda x, y: (f'<g transform="translate({x},{y})"><path d="M0 0 L-6 -3.6 L-6 3.6 Z M0 0 L6 -3.6 L6 3.6 Z" fill="{ROSA}" {traco(linha, 1.2)}/>'
                         f'<circle r="1.8" fill="{ROSA}" {traco(linha, 1.1)}/></g>')
    return f"""<g>{balanca(8, 50, 9, 1.8)}
  <path d="M8 50 C26 58 35 46 31 35" fill="none" {traco(linha, 4.6)}/>
  <path d="M8 50 C26 58 35 46 31 35" fill="none" {traco(pele_s, 2.6)}/>
  <path d="M31 36 L25.4 33.4 L31.6 26.6 L35 34.6 Z" fill="{pele_s}" {traco(linha, 1.3)}/>
</g>
<path d="M-27 -2 C-31 14 -29 24 -22 28 L22 28 C29 24 31 14 27 -2 Z" fill="{cab_s}" {L}/>
<ellipse cx="-30" cy="17" rx="7" ry="8.4" fill="{cab}" {L}/><ellipse cx="30" cy="17" rx="7" ry="8.4" fill="{cab}" {L}/>
<rect x="-9" y="49" width="6.4" height="8" fill="{pele}" {L}/><rect x="2.6" y="49" width="6.4" height="8" fill="{pele}" {L}/>
<rect x="-10.4" y="54.4" width="8.6" height="7" rx="2.6" fill="#6b3d2e" {L}/><rect x="1.8" y="54.4" width="8.6" height="7" rx="2.6" fill="#6b3d2e" {L}/>
<path d="M-12 35 Q-22 46 -24.6 53 Q0 59.4 24.6 53 Q22 46 12 35 Z" fill="{vest}" {L}/>
<path d="M-23.6 51.6 Q0 57.8 23.6 51.6" fill="none" stroke="{ROSA}" stroke-width="2"/>
<path d="M-12 20 L-13 37 L13 37 L12 20 Z" fill="{vest_s}" {L}/>
<path d="M-12 20 Q0 28 12 20 L10.4 25.4 Q0 31 -10.4 25.4 Z" fill="#f6f0fd" {L}/>
<rect x="-13.4" y="34" width="26.8" height="4.4" rx="1.6" fill="#f2c45a" {L}/>
<g>{balanca(-11, 24, 13, 1.1)}
  <path d="M-11 23 Q-24 19 -30 7 L-25.6 5 Q-21 15 -9.4 19 Z" fill="{vest_s}" {L}/>
  <circle cx="-28.4" cy="4.4" r="3.8" fill="{pele}" {L}/>
</g>
<line x1="21" y1="40" x2="31" y2="14" stroke="#f7f3ff" stroke-width="2.2" stroke-linecap="round"/>
<path d="M12 24 Q21 30 23 38 L19 40.4 Q17 34 10 30 Z" fill="{vest_s}" {L}/>
<circle cx="21" cy="40" r="3.8" fill="{pele}" {L}/>
<circle cx="32" cy="9" r="14" fill="url(#brilhoRosa)" class="pulsa"/>
<circle cx="32" cy="9" r="9" fill="{ROSA}" {L}/>
<path d="M32 9 m0 -5.6 a5.6 5.6 0 1 1 -5.1 3.3 a3.8 3.8 0 1 1 3.4 -1.3 a1.9 1.9 0 1 1 1.8 .6" fill="none" stroke="#fff" stroke-width="1.5" stroke-linecap="round">{gira(32, 9, 6)}</path>
<ellipse cx="0" cy="0" rx="26" ry="24" fill="{pele}" {L}/>
<path d="M-27 6 C-31 -18 -13 -30 2 -30 C20 -30 31 -18 27 6 C24.6 0 22.6 -5 20.4 -9 C15 -3.6 7 -4.6 3 -11 C-1 -4.6 -9 -3.6 -14 -10 C-17.4 -4 -22 0 -27 6 Z" fill="{cab}" {L}/>
<path d="M-12 -23 C-21 -33 -15 -43 -5 -41 C-11 -37 -12.4 -31 -7 -26 Z" fill="#8c7ec4" {L}/>
<path d="M12 -23 C21 -33 15 -43 5 -41 C11 -37 12.4 -31 7 -26 Z" fill="#8c7ec4" {L}/>
<path d="M-9 -28 C-13 -33 -11 -37 -7 -38" fill="none" stroke="#b6abe2" stroke-width="1.2" stroke-linecap="round"/>
<path d="M-10 -22 Q-14 -16 -15 -11 M10 -24 Q14 -19 16 -12" fill="none" stroke="#5a86e0" stroke-width="1.3" stroke-linecap="round"/>
{laco(-27, 9)}{laco(27, 9)}
<path d="M-15 -5.4 Q-11 -7.8 -6.6 -6.8 M6.6 -6.8 Q11 -7.8 15 -5.4" fill="none" {traco(cab_s, 1.6)}/>
{olho(-10.4, 5, "irisJester", "#2b1650", -1)}{olho(10.4, 5, "irisJester", "#2b1650", 1)}
{bochechas()}
<g fill="#4c80d0"><circle cx="-17" cy="8.6" r=".85"/><circle cx="-14" cy="11.4" r=".85"/><circle cx="-18.4" cy="12" r=".85"/>
<circle cx="17" cy="8.6" r=".85"/><circle cx="14" cy="11.4" r=".85"/><circle cx="18.4" cy="12" r=".85"/></g>
<path d="M-5 12.6 Q0 20.4 5 12.6 Z" fill="#3a1a4a" {traco(linha, 1.2)}/>
<path d="M-2.6 16.4 Q0 14.8 2.6 16.4 Q0 18.4 -2.6 16.4 Z" fill="#ff8fb8"/>
<path d="M1.6 12.8 l1.2 2.2 l1.1 -2.2 Z" fill="#fff"/>"""


def gata(sid="g"):
    """A minha gata: escaminha de tartaruga, pelagem preta com manchas laranja e marrom, olhos âmbar."""
    preto, laranja, marrom, cre = "#2a2321", "#e0843f", "#8e5a37", "#f0b77a"
    linha = "#76625a"
    corpo = "M-12 6 C-20 16 -21 32 -15 38 Q0 42 15 38 C21 32 20 16 12 6 Z"
    orelha_e = "M-15.4 -4 L-14.4 -20.4 L-3.6 -12 Z"
    orelha_d = "M15.4 -4 L14.4 -20.4 L3.6 -12 Z"
    cabeca = '<ellipse cx="0" cy="0" rx="17.5" ry="14.5"/>'
    formas = f'<path d="{corpo}"/><path d="{orelha_e}"/><path d="{orelha_d}"/>{cabeca}'
    manchas = f"""<path d="{orelha_d}" fill="{laranja}"/>
  <path d="M-19 -6 C-15 -13 -6 -12 -3.4 -6 C-2 0 -6 3 -9 1.6 C-12 4.6 -17 5 -19 2 Z" fill="{laranja}"/>
  <path d="M-15 -8 q3 -2 6 0" fill="none" stroke="{marrom}" stroke-width="2.4" stroke-linecap="round"/>
  <path d="M7 4 C10 1 15 2 17 6 C14 9 10 9 7 7 Z" fill="{marrom}"/>
  <path d="M10 -6 q3 -1 5 1" fill="none" stroke="{laranja}" stroke-width="2.2" stroke-linecap="round"/>
  <path d="M0 -14 L-1.6 4 L1.6 4 Z" fill="{cre}"/>
  <path d="M-15 13 C-9 11 -4 17 -6 23 C-8 29 -15 30 -18 24 Z" fill="{laranja}"/>
  <path d="M-12 18 q2 3 1 6" fill="none" stroke="{marrom}" stroke-width="2" stroke-linecap="round"/>
  <path d="M5 21 C11 17 18 21 17 29 C14 34 8 32 6 28 Z" fill="{marrom}"/>
  <path d="M9 24 q3 1 4 4" fill="none" stroke="{laranja}" stroke-width="1.8" stroke-linecap="round"/>
  <path d="M3 11 q4 2 6 6" fill="none" stroke="{laranja}" stroke-width="2.4" stroke-linecap="round"/>
  <path d="M-5 31 q3 3 7 2" fill="none" stroke="{marrom}" stroke-width="2.2" stroke-linecap="round"/>
  <path d="M-16 33 q3 -2 6 -1" fill="none" stroke="{laranja}" stroke-width="1.8" stroke-linecap="round"/>"""
    L = traco(linha, 1.5)
    return f"""<defs><clipPath id="pelagem_{sid}">{formas}</clipPath></defs>
<g>{balanca(14, 35, 9, 3.4)}
  <path d="M13 36 C30 38 32 20 23 12" fill="none" {traco(linha, 7.4)}/>
  <path d="M13 36 C30 38 32 20 23 12" fill="none" {traco(preto, 4.6)}/>
  <path d="M27 24 C28 19 26.4 15 23 12" fill="none" {traco(laranja, 4.6)}/>
</g>
<g fill="{linha}" {traco(linha, 3)}>{formas}</g>
<g fill="{preto}">{formas}</g>
<g clip-path="url(#pelagem_{sid})">{manchas}</g>
<path d="M-13.4 -6.6 L-13 -15.6 L-7.4 -11.2 Z M13.4 -6.6 L13 -15.6 L7.4 -11.2 Z" fill="#c9707e" opacity=".85"/>
<ellipse cx="-6.4" cy="38.4" rx="4.8" ry="3.2" fill="{preto}" {L}/>
<ellipse cx="6.4" cy="38.4" rx="4.8" ry="3.2" fill="{laranja}" {L}/>
<path d="M-7.6 37.4 v2 M-5.2 37.4 v2 M5.2 37.4 v2 M7.6 37.4 v2" fill="none" stroke="{linha}" stroke-width=".9" stroke-linecap="round"/>
<g class="olho"><circle cx="-6.8" cy="1.6" r="4.8" fill="url(#irisGata)" {traco("#140e0c", 1.1)}/>
<ellipse cx="-6.8" cy="2" rx="1.7" ry="3.5" fill="#140e0c"/><circle cx="-5" cy="-.6" r="1.7" fill="#fff"/><circle cx="-8.4" cy="3.8" r=".8" fill="#fff"/></g>
<g class="olho"><circle cx="6.8" cy="1.6" r="4.8" fill="url(#irisGata)" {traco("#140e0c", 1.1)}/>
<ellipse cx="6.8" cy="2" rx="1.7" ry="3.5" fill="#140e0c"/><circle cx="8.6" cy="-.6" r="1.7" fill="#fff"/><circle cx="5.2" cy="3.8" r=".8" fill="#fff"/></g>
<path d="M-1.9 6.6 h3.8 l-1.9 2.1 Z" fill="#ec95a3"/>
<path d="M-3.2 10 q1.6 1.7 3.2 0 q1.6 1.7 3.2 0" fill="none" {traco(linha, 1.1)}/>
<path d="M-9 12.8 Q0 16.4 9 12.8" fill="none" stroke="{linha}" stroke-width="1" opacity=".55"/>
<ellipse cx="-11" cy="8" rx="3.2" ry="1.8" fill="url(#rubor)"/><ellipse cx="11" cy="8" rx="3.2" ry="1.8" fill="url(#rubor)"/>
<path d="M-9 7.4 L-21 5.4 M-9 9 L-21 10 M9 7.4 L21 5.4 M9 9 L21 10" stroke="#d9cec6" stroke-width=".7" stroke-linecap="round" opacity=".7"/>"""


def personagem(desenho, x, y, escala=1.0, atraso=0.0, sombra_cor=LAVANDA, sombra_y=112):
    """Posiciona um mini personagem flutuando, com a sombrinha brilhante embaixo."""
    st = f' style="animation-delay: -{atraso:.2f}s"'
    sombra = ""
    if sombra_cor:
        sombra = f'<ellipse class="sombra"{st} cx="0" cy="{sombra_y}" rx="22" ry="4.5" fill="{sombra_cor}"/>'
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({escala})">{sombra}'
            f'<g class="flutua"{st}>{desenho}</g></g>')


def beacon(x, y, r, classe="pulsa"):
    """O Beacon da Luxon: um dodecaedro brilhante visto de frente."""
    def pt(raio, ang):
        a = math.radians(ang - 90)
        return x + raio * math.cos(a), y + raio * math.sin(a)
    externo = [pt(r, 36 * k) for k in range(10)]
    interno = [pt(r * 0.5, 72 * k) for k in range(5)]
    faces = []
    for k in range(5):
        a, b = interno[k], interno[(k + 1) % 5]
        o1, o2, o3 = externo[2 * k], externo[2 * k + 1], externo[(2 * k + 2) % 10]
        pts = " ".join(f"{px:.1f},{py:.1f}" for px, py in (a, o1, o2, o3, b))
        faces.append(f'<polygon points="{pts}" fill="{LAVANDA}" fill-opacity="{.28 + .12 * (k % 3):.2f}" stroke="#efe6ff" stroke-width="1.1" stroke-linejoin="round"/>')
    centro = " ".join(f"{px:.1f},{py:.1f}" for px, py in interno)
    return (f'<circle cx="{x}" cy="{y}" r="{r * 2.6:.1f}" fill="url(#brilhoLavanda)" class="{classe}"/>'
            f'<g>{"".join(faces)}<polygon points="{centro}" fill="#efe6ff" fill-opacity=".85" stroke="#efe6ff" stroke-width="1.1" stroke-linejoin="round"/></g>')


# ------------------------------------------------------------------ banner
def gerar_banner():
    w, h = 840, 300
    frases = [
        "front-end com carinho nos detalhes",
        "jogos em Unity e C#",
        "mestre de RPG nas horas vagas",
        "Critical Role toda quinta-feira",
    ]
    ciclo = 18
    fatia = ciclo / len(frases)
    estilo = [
        "@keyframes cursor { 0%,100% { opacity: 1 } 50% { opacity: 0 } }",
        ".cursor { animation: cursor 1.1s steps(1) infinite; }",
        "@keyframes ruidus { 0%,100% { opacity: .55 } 50% { opacity: 1 } }",
        ".ruidus { animation: ruidus 4s ease-in-out infinite; }",
        "@keyframes runas { to { stroke-dashoffset: -120 } }",
        ".runas { animation: runas 30s linear infinite; }",
    ]
    c = [estrelinhas(w, h, 26, 7, base=230)]

    # as duas luas de Exandria: Catha (crescente) e a pequena e vermelha Ruidus
    c.append(f'<defs><mask id="crescente"><rect width="{w}" height="{h}" fill="#fff"/><circle cx="798" cy="48" r="15" fill="#000"/></mask></defs>'
             f'<circle cx="792" cy="54" r="34" fill="url(#brilhoTeal)"/>'
             f'<circle cx="792" cy="54" r="16" fill="#e4f6f0" mask="url(#crescente)"/>'
             f'<circle class="ruidus" cx="512" cy="44" r="8" fill="#ff5a5a" opacity=".22"/>'
             f'<circle class="ruidus" cx="512" cy="44" r="3.8" fill="#c9424b"/>')

    # coluna de texto à esquerda
    x0 = 52
    c.append(f'<text x="{x0}" y="90" font-size="11" font-weight="700" letter-spacing="3.4" fill="{DOURADO}">CIÊNCIA DA COMPUTAÇÃO · UNIFAL-MG</text>')
    c.append(f'<text class="serifa" x="{x0 - 2}" y="136" font-size="38" font-weight="700" fill="{TEXTO}" letter-spacing=".3">{esc(NOME)}</text>')
    c.append(f'<defs><linearGradient id="fileteEsq" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{DOURADO}"/>'
             f'<stop offset="1" stop-color="{DOURADO}" stop-opacity="0"/></linearGradient></defs>'
             f'<path d="M{x0} 155 l4.2 -4.2 l4.2 4.2 l-4.2 4.2 Z" fill="none" stroke="{DOURADO}" stroke-width="1.1"/>'
             f'<rect x="{x0 + 13}" y="154.5" width="290" height="1" fill="url(#fileteEsq)"/>')

    # frases digitando (a primeira já aparece inteira onde não há animação)
    xt = x0 + 18
    c.append(f'<text x="{x0}" y="192" font-size="17" class="mono" fill="{DOURADO}">›</text>')
    for i, frase in enumerate(frases):
        ini = i * fatia / ciclo * 100
        fim = (i + 1) * fatia / ciclo * 100
        dig = ini + (fatia * 0.45) / ciclo * 100
        larg = len(frase) * 9.4 + 6
        estilo.append(
            f"@keyframes digita{i} {{ 0%,{ini:.2f}% {{ width: 0 }} {dig:.2f}%,{fim - 1.5:.2f}% {{ width: {larg:.0f}px }} {fim:.2f}%,100% {{ width: 0 }} }}"
        )
        estilo.append(f".clip{i} {{ animation: digita{i} {ciclo}s steps({len(frase)}) infinite; }}")
        c.append(
            f'<clipPath id="c{i}"><rect class="clip{i}" x="{xt}" y="174" height="26" width="{larg if i == 0 else 0:.0f}"/></clipPath>'
            f'<text clip-path="url(#c{i})" x="{xt}" y="192" font-size="17" class="mono" fill="{TEXTO_2}">{esc(frase)}</text>'
        )

    # etiquetas
    etiquetas = [("Front-end", TEAL), ("Game dev", FOGO), ("RPG de mesa", LAVANDA), ("Gatinhos", ROSA)]
    ex = x0
    for nome, cor in etiquetas:
        larg = len(nome) * 6.9 + 30
        c.append(f'<g><rect x="{ex}" y="218" width="{larg:.0f}" height="24" rx="12" fill="{CARTAO}" stroke="{BORDA}" stroke-width="1.2"/>'
                 f'<circle cx="{ex + 13}" cy="230" r="3.2" fill="{cor}"/>'
                 f'<text x="{ex + 22}" y="234.2" font-size="11.5" font-weight="600" fill="{TEXTO_2}">{esc(nome)}</text></g>')
        ex += larg + 8

    # o palco: círculo arcano em perspectiva, com o grupo em cima
    pc, py = 678, 252
    c.append(f'<ellipse cx="{pc}" cy="{py}" rx="160" ry="22" fill="url(#brilhoLavanda)" opacity=".55"/>'
             f'<ellipse cx="{pc}" cy="{py}" rx="148" ry="17" fill="none" stroke="{DOURADO}" stroke-opacity=".45" stroke-width="1"/>'
             f'<ellipse class="runas" cx="{pc}" cy="{py}" rx="132" ry="14" fill="none" stroke="{LAVANDA}" stroke-opacity=".6" stroke-width="1.4" stroke-dasharray="2 6 10 6"/>'
             f'<ellipse cx="{pc}" cy="{py}" rx="112" ry="11" fill="none" stroke="{DOURADO}" stroke-opacity=".3" stroke-width="1"/>')
    c.append(personagem(mini_essek(), 580, 160, 1.12, 0, None))
    c.append(personagem(mini_caleb(), 680, 182, 1.12, 1.1, None))
    c.append(personagem(mini_jester(), 772, 182, 1.12, 2.0, None))
    c.append(f'<g transform="translate(729,238) scale(.7)">{gata("banner")}</g>')
    c.append(f'<text class="serifa" x="{pc}" y="{h - 18}" text-anchor="middle" font-size="11.5" font-style="italic" fill="{DOURADO}" opacity=".8">já é quinta-feira?</text>')
    for k, (fx, fy, cor) in enumerate([(500, 100, LAVANDA), (630, 62, OURO), (730, 100, TEAL), (712, 34, ROSA), (488, 214, "#ffffff")]):
        c.append(faisca(fx, fy, 3.5 + k % 2 * 2, cor, k * 0.7))

    return moldura(w, h, "\n".join(c), "\n  ".join(estilo))


# ------------------------------------------------------------------ mochila
def icone_moeda(x, y):
    return (f'<g transform="translate({x},{y})"><circle r="10" fill="{OURO}"/><circle r="6.5" fill="none" stroke="#b8862b" stroke-width="1.6"/>'
            f'<rect x="-1.5" y="-4" width="3" height="8" rx="1" fill="#b8862b"/><circle cx="-4" cy="-5" r="1.6" fill="#fff6d6"/></g>')


def icone_grimorio(x, y):
    return (f'<g transform="translate({x},{y})"><rect x="-9" y="-10" width="18" height="20" rx="2" fill="#7a2e3a"/>'
            f'<rect x="-9" y="-10" width="4" height="20" rx="1.5" fill="#5a1f2a"/>'
            f'<rect x="7" y="-8.5" width="2.5" height="17" fill="#efe1c2"/>'
            f'<path d="M2 -5 l1.3 3 3 .4 -2.3 2 .6 3 -2.6 -1.5 -2.6 1.5 .6 -3 -2.3 -2 3 -.4 Z" fill="{OURO}"/></g>')


def icone_beacon(x, y):
    return beacon(x, y, 9, classe="")


def icone_estrela(x, y):
    return f'<g transform="translate({x},{y})"><polygon points="{estrela_pontos(0, 0, 10.5, 4.6)}" fill="{OURO}" stroke="#b8862b" stroke-width="1.2" stroke-linejoin="round"/></g>'


def estrela_pontos(cx, cy, r_ext, r_int, pontas=5):
    pts = []
    for k in range(pontas * 2):
        r = r_ext if k % 2 == 0 else r_int
        a = math.radians(-90 + k * 180 / pontas)
        pts.append(f"{cx + r * math.cos(a):.1f},{cy + r * math.sin(a):.1f}")
    return " ".join(pts)


def pocao(i, cx, topo, cor, nivel):
    """Frasco redondo com líquido ondulando e bolhas subindo."""
    r = 24
    cy = topo + 24 + r
    ly = cy + r - 2 * r * nivel  # altura do líquido
    onda = f"M{cx - r - 24} {ly:.1f} q6 -3 12 0" + " t12 0" * 9 + f" V{cy + r + 2} H{cx - r - 24} Z"
    bolhas = "".join(
        f'<circle class="bolha" cx="{cx - 12 + k * 11}" cy="{cy + r - 5}" r="{1.6 + (k % 2) * 0.6}" fill="#fff" '
        f'style="animation-delay: {(i * 0.5 + k * 0.7):.1f}s"/>'
        for k in range(3)
    )
    return f"""<defs><clipPath id="frasco{i}"><circle cx="{cx}" cy="{cy}" r="{r - 2}"/></clipPath>
  <radialGradient id="aura{i}"><stop offset="0" stop-color="{cor}" stop-opacity=".45"/><stop offset="1" stop-color="{cor}" stop-opacity="0"/></radialGradient></defs>
<circle class="aura" cx="{cx}" cy="{cy}" r="{r + 16}" fill="url(#aura{i})" style="animation-delay: {i * 0.6:.1f}s"/>
<g clip-path="url(#frasco{i})">
  <rect x="{cx - r}" y="{cy - r}" width="{2 * r}" height="{2 * r}" fill="#ffffff" fill-opacity=".04"/>
  <path class="onda" d="{onda}" fill="{cor}" style="animation-delay: -{i * 0.4:.1f}s"/>
  <rect x="{cx - r}" y="{ly + 3:.1f}" width="{2 * r}" height="{2 * r}" fill="#000" fill-opacity=".18"/>
  {bolhas}
</g>
<rect x="{cx - 7}" y="{topo + 9}" width="14" height="17" fill="#ffffff" fill-opacity=".05" stroke="#cfc6ea" stroke-opacity=".6" stroke-width="2.2"/>
<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#cfc6ea" stroke-opacity=".6" stroke-width="2.5"/>
<rect x="{cx - 10}" y="{topo}" width="20" height="11" rx="3" fill="#8a5a3c" stroke="#5e3b24" stroke-width="1.2"/>
<path d="M{cx - 15} {cy - 9} a17 17 0 0 1 9 -11" fill="none" stroke="#fff" stroke-opacity=".55" stroke-width="3" stroke-linecap="round"/>"""


def gerar_mochila(d):
    w, h = 840, 356
    total = d["total"]
    seq = maior_sequencia(d["dias"])
    n_ling = len(d["linguagens"])
    fama = d["seguidores"] + d["estrelas"]

    estilo = [
        "@keyframes onda { from { transform: translateX(0) } to { transform: translateX(24px) } }",
        ".onda { animation: onda 2.4s linear infinite; }",
        "@keyframes bolha { 0% { transform: translateY(0); opacity: 0 } 15% { opacity: .75 } 100% { transform: translateY(-34px); opacity: 0 } }",
        ".bolha { opacity: 0; animation: bolha 2.6s ease-in infinite; }",
        "@keyframes aura { 0%,100% { opacity: .5 } 50% { opacity: 1 } }",
        ".aura { animation: aura 3s ease-in-out infinite; }",
        "@keyframes surge { from { opacity: 0; transform: translateY(8px) } to { opacity: 1; transform: translateY(0) } }",
        # sem opacity:0 aqui: onde a animação não roda, tudo continua visível
        ".surge { animation: surge .6s ease-out backwards; }",
        "@keyframes reflexo { 0%,55% { transform: translateX(-80px) } 100% { transform: translateX(200px) } }",
        ".reflexo { animation: reflexo 4.5s ease-in-out infinite; }",
        "@keyframes brilho { 0%,100% { opacity: .55 } 50% { opacity: 1 } }",
        ".brilho { animation: brilho 2.4s ease-in-out infinite; }",
        "@keyframes enche { from { transform: scaleX(0) } to { transform: scaleX(1) } }",
        ".progresso { transform-box: fill-box; transform-origin: left; animation: enche 1.4s cubic-bezier(.2,.8,.2,1) .8s backwards; }",
    ]
    c = [estrelinhas(w, h, 14, 41)]
    c.append(f'<text x="28" y="40" font-size="11" font-weight="700" letter-spacing="3.4" fill="{DOURADO}">BOLSA DE COMPONENTES</text>')
    c.append(f'<text x="28" y="64" font-size="14" fill="{TEXTO_2}">Tudo o que juntei em '
             f'<tspan fill="{TEXTO}" font-weight="700">{plural(total, "contribuição", "contribuições")}</tspan> no último ano</text>')

    # poções = linguagens mais usadas
    soma = sum(v for _, v in d["linguagens"]) or 1
    top = d["linguagens"][:4]
    maior = (top[0][1] / soma) if top else 1
    for i, (nome, bytes_) in enumerate(top):
        x = 28 + i * 112
        pct = bytes_ / soma
        nivel = 0.25 + 0.6 * (pct / maior)  # o mais usado fica quase cheio
        cor = d["cores"].get(nome, ROXO)
        c.append(f'<g class="surge" style="animation-delay: {0.1 + i * 0.12:.2f}s">'
                 f'<rect x="{x}" y="82" width="100" height="134" rx="12" fill="{CARTAO}" stroke="{BORDA}" stroke-width="1.4"/>'
                 f'<text x="{x + 90}" y="100" text-anchor="end" font-size="11" font-weight="700" fill="{TEXTO_2}">{pct * 100:.0f}%</text>'
                 f'{pocao(i, x + 50, 92, cor, nivel)}'
                 f'<text x="{x + 50}" y="202" text-anchor="middle" font-size="13" font-weight="700" fill="{TEXTO}">{esc(nome)}</text></g>')
    if not top:
        c.append(f'<text x="28" y="150" font-size="13" fill="{TEXTO_2}">A bolsa ainda está vazia.</text>')

    # recursos
    recursos = [
        (icone_moeda, "Peças de ouro (commits)", d["commits"]),
        (icone_grimorio, "Páginas do grimório (repositórios)", d["repos"]),
        (icone_beacon, "Fragmentos de dunamis (PRs e issues)", d["prs_issues"]),
        (icone_estrela, "Renome (estrelas e seguidores)", fama),
    ]
    c.append(f'<g class="surge" style="animation-delay: .55s"><rect x="480" y="82" width="332" height="134" rx="12" fill="{CARTAO}" stroke="{BORDA}" stroke-width="1.4"/>')
    for k, (icone, rotulo, valor) in enumerate(recursos):
        y = 100 + k * 32
        c.append(icone(504, y + 2))
        c.append(f'<text x="526" y="{y + 7}" font-size="13" fill="{TEXTO_2}">{esc(rotulo)}</text>'
                 f'<text x="796" y="{y + 8}" text-anchor="end" font-size="17" font-weight="800" fill="{TEXTO}">{valor}</text>')
        if k < len(recursos) - 1:
            c.append(f'<rect x="496" y="{y + 17}" width="300" height="1" fill="{BORDA}"/>')
    c.append("</g>")

    # a Jester empoleirada em cima da bolsa, acenando com o pirulito
    c.append(f'<g class="surge" style="animation-delay: .9s">{personagem(mini_jester(), 744, 42, 0.6, 0.6, None)}</g>')
    for k, (fx, fy) in enumerate([(690, 34), (800, 30), (700, 68)]):
        c.append(faisca(fx, fy, 3.5 + k % 2 * 1.5, ROSA, k * 0.8))

    # conquistas (desbloqueiam com os números reais)
    conquistas = [
        ("Sessão zero", "1 repositório", d["repos"], 1),
        ("Linguista", "5 linguagens", n_ling, 5),
        ("Cobalt Soul", "10 repositórios", d["repos"], 10),
        ("Já é quinta?", "7 dias seguidos", seq, 7),
        ("Mighty Nein", "10 PRs ou issues", d["prs_issues"], 10),
        ("Dunamancia", "100 contribuições", total, 100),
    ]
    feitas = sum(1 for *_, v, meta in conquistas if v >= meta)
    c.append(f'<text x="28" y="246" font-size="11" font-weight="700" letter-spacing="3.4" fill="{DOURADO}">CONQUISTAS</text>'
             f'<text x="150" y="246" font-size="12" fill="{TEXTO_2}">{feitas} de {len(conquistas)} desbloqueadas</text>')
    c.append(f'<defs><linearGradient id="ouro" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff1b8"/>'
             f'<stop offset=".5" stop-color="{OURO}"/><stop offset="1" stop-color="#c98a1c"/></linearGradient></defs>')
    for i, (titulo, requisito, valor, meta) in enumerate(conquistas):
        x, y = 28 + i * 131, 258
        ok = valor >= meta
        atraso = 0.9 + i * 0.1
        if ok:
            medalha = (f'<circle cx="{x + 22}" cy="{y + 32}" r="14" fill="url(#ouro)" stroke="#c98a1c" stroke-width="1.5"/>'
                       f'<polygon points="{estrela_pontos(x + 22, y + 32, 7, 3)}" fill="#7a4d0b"/>')
            rodape = f'<text x="{x + 44}" y="{y + 54}" font-size="10" font-weight="700" fill="{OURO}">✓ desbloqueada</text>'
            reflexo = (f'<defs><clipPath id="cq{i}"><rect x="{x}" y="{y}" width="123" height="66" rx="10"/></clipPath></defs>'
                       f'<g clip-path="url(#cq{i})"><g class="reflexo" style="animation-delay: {i * 0.7:.1f}s">'
                       f'<rect x="{x}" y="{y - 10}" width="26" height="90" fill="#fff" fill-opacity=".09" transform="skewX(-20)"/></g></g>')
            borda = DOURADO
        else:
            medalha = (f'<circle cx="{x + 22}" cy="{y + 32}" r="14" fill="{BORDA}"/>'
                       f'<rect x="{x + 16}" y="{y + 31}" width="12" height="9" rx="2" fill="{TEXTO_2}"/>'
                       f'<path d="M{x + 18.5} {y + 31} v-3 a3.5 3.5 0 0 1 7 0 v3" fill="none" stroke="{TEXTO_2}" stroke-width="2"/>')
            frac = min(1, valor / meta)
            rodape = (f'<rect x="{x + 44}" y="{y + 48}" width="40" height="5" rx="2.5" fill="{BORDA}"/>'
                      f'<rect class="progresso" x="{x + 44}" y="{y + 48}" width="{max(3, 40 * frac):.0f}" height="5" rx="2.5" fill="url(#arcano)"/>'
                      f'<text x="{x + 116}" y="{y + 54}" text-anchor="end" font-size="9.5" fill="{TEXTO_2}">{valor}/{meta}</text>')
            reflexo = ""
            borda = BORDA
        c.append(f'<g class="surge" style="animation-delay: {atraso:.2f}s">'
                 f'<rect x="{x}" y="{y}" width="123" height="66" rx="10" fill="{CARTAO}" stroke="{borda}" stroke-opacity="{1 if ok else .9}" stroke-width="{1.4 if ok else 1.4}"/>'
                 f'{reflexo}{medalha}'
                 f'<text x="{x + 44}" y="{y + 25}" font-size="12" font-weight="800" fill="{TEXTO if ok else TEXTO_2}">{esc(titulo)}</text>'
                 f'<text x="{x + 44}" y="{y + 39}" font-size="9.5" fill="{TEXTO_2}">{esc(requisito)}</text>'
                 f'{rodape}</g>')

    hoje = datetime.now(timezone.utc).strftime("%d/%m/%Y")
    c.append(f'<text x="{w - 28}" y="{h - 12}" text-anchor="end" font-size="10.5" fill="{TEXTO_2}">atualizada em {hoje}</text>')
    return moldura(w, h, "\n".join(c), "\n  ".join(estilo))


# ------------------------------------------------------------------ jornada
def gerar_jornada(d):
    semanas = d["semanas"]
    n = len(semanas)
    cel, gap = 11, 3
    passo = cel + gap
    x0, y0 = 49, 160  # espaço acima da grade para os dois voarem sem cobrir o texto
    w = 840
    h = y0 + 7 * passo + 34
    T = 18  # segundos de uma travessia
    viagem = 0.9  # fração do ciclo em que eles voam

    # cada dia acende: do roxo apagado à luz da dunamancia, ao fogo e ao dourado
    claro = {"NONE": "#261f42", "FIRST_QUARTILE": "#4d2f8f", "SECOND_QUARTILE": "#8b5cf6",
             "THIRD_QUARTILE": "#f08a4b", "FOURTH_QUARTILE": OURO}
    apagado = "#1b1634"
    estilo = []
    for nivel, cor in claro.items():
        estilo.append(
            f"@keyframes acende_{nivel} {{ 0% {{ fill: {apagado}; transform: scale(1) }} "
            f"1% {{ fill: {cor}; transform: scale(1.45) }} 4% {{ fill: {cor}; transform: scale(1) }} "
            f"88% {{ fill: {cor} }} 94%,100% {{ fill: {apagado} }} }}"
        )
        estilo.append(f".n_{nivel} {{ animation: acende_{nivel} {T}s linear infinite backwards; "
                      f"transform-box: fill-box; transform-origin: center; fill: {cor}; }}")

    # o Caleb vai na frente; a faísca sai da mão dele e cai em cima da coluna que vai acender
    esc_c, esc_e = 0.58, 0.5
    mao_x, mao_y = 36 * esc_c, 22 * esc_c
    cy_c = y0 - 10 - 92 * esc_c
    queda_x = 10
    queda_y = y0 - (cy_c + mao_y) + 2
    cx_c = x0 + cel / 2 - mao_x - queda_x
    cx_e, cy_e = cx_c - 66, cy_c - 14
    distancia = (n - 1) * passo

    estilo += [
        f"@keyframes anda {{ 0% {{ transform: translateX(0) }} {viagem * 100:.0f}% {{ transform: translateX({distancia}px) }} 100% {{ transform: translateX({distancia}px) }} }}",
        f"@keyframes aparece {{ 0% {{ opacity: 0 }} 2% {{ opacity: 1 }} {viagem * 100 - 1:.0f}% {{ opacity: 1 }} {viagem * 100 + 3:.0f}%,100% {{ opacity: 0 }} }}",
        # sem animação, a dupla aparece parada no meio do caminho (e não cortada na borda)
        f".bando {{ transform: translateX({distancia * .45:.0f}px); animation: anda {T}s linear infinite, aparece {T}s linear infinite; }}",
        f"@keyframes cai {{ 0% {{ transform: translate(0,0) scale(1); opacity: 0 }} 10% {{ opacity: 1 }} "
        f"100% {{ transform: translate({queda_x}px,{queda_y:.0f}px) scale(.35); opacity: 0 }} }}",
        ".brasa { transform-box: fill-box; transform-origin: center; opacity: 0; animation: cai .7s ease-in infinite; }",
        "@keyframes rastro { 0% { transform: translate(0,0) scale(1); opacity: 0 } 15% { opacity: 1 } 100% { transform: translate(-26px,12px) scale(.2); opacity: 0 } }",
        ".rastro { transform-box: fill-box; transform-origin: center; opacity: 0; animation: rastro 1.4s ease-out infinite; }",
        "@keyframes facho { 0%,100% { opacity: .10 } 50% { opacity: .22 } }",
        ".facho { animation: facho 3s ease-in-out infinite; }",
    ]

    c = [estrelinhas(w, h, 12, 17)]
    total = d["total"]
    c.append(f'<text x="28" y="36" font-size="11" font-weight="700" letter-spacing="3.4" fill="{DOURADO}">ENTRE O IMPÉRIO E A DINASTIA</text>')
    c.append(f'<text x="28" y="58" font-size="14" fill="{TEXTO_2}"><tspan fill="{TEXTO}" font-weight="700">{plural(total, "contribuição", "contribuições")}</tspan> '
             f'no último ano · cada dia de código acende com uma faísca de magia</text>')

    # o Beacon no fim do caminho, iluminando a grade
    bx, by = 806, 44
    c.append(f'<defs><linearGradient id="luz" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{LAVANDA}" stop-opacity=".9"/>'
             f'<stop offset="1" stop-color="{LAVANDA}" stop-opacity="0"/></linearGradient></defs>'
             f'<polygon class="facho" points="{bx - 6},{by + 10} {bx + 6},{by + 10} {bx + 22},{y0 + 7 * passo} {x0 + (n - 9) * passo},{y0 + 7 * passo}" fill="url(#luz)"/>')
    c.append(beacon(bx, by, 13))
    # a minha gata espera sentada no fim do caminho, olhando o Beacon
    c.append(f'<ellipse cx="764" cy="{y0 - 3}" rx="16" ry="2.6" fill="#000" opacity=".35"/>'
             f'<g transform="translate(764,{y0 - 29}) scale(.62)">{gata("jornada")}</g>')

    for i, semana in enumerate(semanas):
        atraso = viagem * T * i / max(1, n - 1)
        for dia in semana:
            wd = datetime.strptime(dia["date"], "%Y-%m-%d").weekday()  # seg=0
            linha = (wd + 1) % 7  # domingo no topo, como no GitHub
            c.append(f'<rect class="n_{dia["contributionLevel"]}" style="animation-delay: {atraso:.2f}s" '
                     f'x="{x0 + i * passo}" y="{y0 + linha * passo}" width="{cel}" height="{cel}" rx="2.5"/>')

    brasas = "".join(
        f'<rect class="brasa" x="{cx_c + mao_x - 2:.1f}" y="{cy_c + mao_y - 2:.1f}" width="{5 - k % 2}" height="{5 - k % 2}" rx="1.2" fill="{cor}" '
        f'style="animation-delay: {k * 0.14:.2f}s"/>'
        for k, cor in enumerate([OURO, FOGO, "#fff1b8", ROSA, OURO])
    )
    rastro = "".join(
        f'<rect class="rastro" x="{cx_e - 10 + (k % 2) * 6:.1f}" y="{cy_e + 30 + (k % 3) * 5:.1f}" width="3" height="3" rx="1" fill="{cor}" '
        f'style="animation-delay: {k * 0.35:.2f}s"/>'
        for k, cor in enumerate([LAVANDA, "#ffffff", TEAL, LAVANDA])
    )
    c.append(
        f'<g class="bando">{rastro}'
        f'{personagem(mini_essek(), cx_e, cy_e, esc_e, 0.9, None)}'
        f'{personagem(mini_caleb(), cx_c, cy_c, esc_c, 0, None)}'
        f'{brasas}</g>'
    )

    legenda_y = y0 + 7 * passo + 20
    c.append(f'<text x="{x0}" y="{legenda_y}" font-size="11" fill="{TEXTO_2}">menos</text>')
    for k, nivel in enumerate(["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]):
        c.append(f'<rect x="{x0 + 40 + k * 15}" y="{legenda_y - 10}" width="11" height="11" rx="2.5" fill="{claro[nivel]}"/>')
    c.append(f'<text x="{x0 + 40 + 5 * 15 + 4}" y="{legenda_y}" font-size="11" fill="{TEXTO_2}">mais</text>')
    c.append(f'<text x="{w - 28}" y="{legenda_y}" text-anchor="end" font-size="11" fill="{TEXTO_2}">'
             f'maior sequência: <tspan fill="{TEXTO}" font-weight="700">{plural(maior_sequencia(d["dias"]), "dia", "dias")}</tspan></text>')
    return moldura(w, h, "\n".join(c), "\n  ".join(estilo))


# ------------------------------------------------------------------ main
def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    (SAIDA / "banner.svg").write_text(gerar_banner(), encoding="utf-8")
    dados = buscar_dados()
    (SAIDA / "mochila.svg").write_text(gerar_mochila(dados), encoding="utf-8")
    (SAIDA / "jornada.svg").write_text(gerar_jornada(dados), encoding="utf-8")
    print(f"ok: {dados['total']} contribuições, {dados['repos']} repos, linguagens: "
          f"{[n for n, _ in dados['linguagens'][:5]]}")


if __name__ == "__main__":
    main()
