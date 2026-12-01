"""Regras sem IA: rede, telefone, sinais de interesse e proteção de dados sensíveis (LGPD, art. 5º, II, e art. 14)."""
from __future__ import annotations

import re
import unicodedata
from urllib.parse import urlparse


def norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode()
    return " ".join(t.lower().split())


REDES = {"facebook.com": "Facebook", "instagram.com": "Instagram", "tiktok.com": "TikTok", "olx.com.br": "OLX",
         "youtube.com": "YouTube", "x.com": "X", "twitter.com": "X", "kwai.com": "Kwai", "linkedin.com": "LinkedIn",
         "threads.net": "Threads", "threads.com": "Threads", "reddit.com": "Reddit", "google.com": "Google"}


def url_segura(u: str) -> str:
    u = (u or "").strip()[:500]
    try:
        p = urlparse(u)
        return u if p.scheme in ("http", "https") and p.hostname else ""
    except ValueError:
        return ""


def rede_da_url(url: str) -> str:
    host = (urlparse(url).hostname or "").lower() if url_segura(url) else ""
    for dom, nome in REDES.items():
        if host == dom or host.endswith("." + dom):
            return nome
    return "Outro" if host else "Manual"


_FONE = re.compile(r"(?<!\d)(?:\+?55[\s.-]*)?\(?([1-9][1-9])\)?[\s.-]*(9[\s.]?\d{4})[\s.-]?(\d{4})(?!\d)")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_DOC = re.compile(r"(?<!\d)\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?!\d)")


def telefone(texto: str) -> str | None:
    m = _FONE.search(texto or "")
    return "55" + re.sub(r"\D", "", "".join(m.groups())) if m else None


def anonimizar(texto: str, autor: str = "") -> str:
    """Tira telefone, e-mail, CPF, @perfil, links e o nome antes de mandar o texto para a IA (minimização)."""
    t = re.sub(r"https?://\S+", "[link]", texto or "")
    t = _EMAIL.sub("[e-mail]", t)
    t = _FONE.sub("[telefone]", t)
    t = _DOC.sub("[documento]", t)
    t = re.sub(r"@\w[\w.]+", "[perfil]", t)
    for p in (autor or "").replace("@", " ").split():
        if len(p) > 2:
            t = re.sub(rf"(?i)\b{re.escape(p)}\b", "[nome]", t)
    return t


_SENSIVEL = {
    "saúde": r"\b(cancer|depress\w+|hiv|aids|autis\w+|tdah|diabet\w+|gravida|gestante|internad[oa]|quimioterapia"
             r"|laudo medico|ansiedade|suicid\w+)\b",
    "orientação sexual ou identidade de gênero": r"\b(sou gay|sou lesbica|sou bi|bissexual|sou trans|transexual|travesti"
                                                 r"|lgbt\w*|homossexual)\b",
    "religião": r"\bsou (evangelic[oa]|catolic[oa]|espirita|umband\w+|mucluman[oa]|judeu|judia)\b",
    "política ou sindicato": r"\b(sou (petista|bolsonarista)|filiad[oa] ao|meu sindicato)\b",
    "origem racial": r"\bsou (negr[oa]|pret[oa]|pard[oa]|indigena|quilombola)\b",
    "luto, dívida ou violência": r"\b(faleceu|luto|enterro|nome sujo|endividad[oa]|agiota|violencia domestica"
                                 r"|medida protetiva)\b",
}
_MENOR = re.compile(r"\b(?:tenho|fiz|faco) (?:[6-9]|1[0-7]) an(?:os|inhos)\b(?! de)|\bsou menor\b")


def alerta_lgpd(texto: str) -> str:
    """Motivo para NÃO guardar este post, ou vazio. Erra para o lado de proteger; não pega tudo."""
    t = norm(texto)
    if _MENOR.search(t):
        return "parece ser criança ou adolescente"
    for nome, exp in _SENSIVEL.items():
        if re.search(exp, t):
            return f"dado sensível ou situação delicada ({nome})"
    return ""


GENERICAS = ["alguem indica", "alguem recomenda", "indicacao de", "indicam", "recomendam", "preciso de", "procuro",
             "procurando", "quero comprar", "quero contratar", "onde encontro", "onde compro", "quanto custa",
             "qual o valor", "orcamento"]
OFERTANTE = ["vendo ", "vende-se", "faco orcamento", "agende seu horario", "chama no direct", "peca ja o seu"]


def sinais(texto: str, perfil: dict) -> dict:
    t = norm(texto)
    frases = [f for f in perfil.get("frases", []) if norm(f) and norm(f) in t]
    gen = [g for g in GENERICAS if g in t]
    cid = [c for c in perfil.get("cidades", []) if norm(c) and norm(c) in t]
    nao = [d for d in perfil.get("desqualifica", []) if norm(d) and norm(d) in t]
    oferta = [o for o in OFERTANTE if o in t]
    nota = min(60, 40 * len(frases)) + (25 if gen else 0) + (15 if cid else 0)
    nota -= (50 if nao else 0) + (40 if oferta and not frases else 0)
    return {"frases": frases, "genericas": gen, "cidades": cid, "nao": nao, "oferta": oferta,
            "nota": max(0, min(100, nota))}
