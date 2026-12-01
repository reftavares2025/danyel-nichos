"""Rota do dia: buscas prontas para abrir com a PRÓPRIA conta. O Danyel não entra nas redes nem copia nada sozinho."""
from __future__ import annotations

from datetime import date
from urllib.parse import quote


def _q(t: str) -> str:
    return quote(t.strip(), safe="")


def rota(p: dict, dia: date | None = None) -> list[dict]:
    frases = [f for f in p["frases"] if f.strip()]
    cidades = [c for c in p["cidades"] if c.strip()] or [""]
    if p["situacao"] != "livre" or not frases:
        return []
    n = (dia or date.today()).toordinal()
    hoje_f = list(dict.fromkeys(frases[(n + i) % len(frases)] for i in range(min(3, len(frases)))))
    hoje_c = list(dict.fromkeys([cidades[0], cidades[n % len(cidades)]]))
    itens = []
    for c in hoje_c:
        for f in hoje_f:
            b = f"{f} {c}".strip()
            itens.append(("Facebook", b, f"https://www.facebook.com/search/posts/?q={_q(b)}", "Filtre por posts recentes."))
            itens.append(("X", b, f"https://x.com/search?q={_q(b)}&f=live", ""))
        b = f"{hoje_f[0]} {c}".strip()
        grupo = f"{p['nicho_texto'] or p['nicho']} {c}".strip()
        itens += [
            ("Instagram", b, f"https://www.instagram.com/explore/search/keyword/?q={_q(b)}", "Veja quem pergunta nos comentários."),
            ("TikTok", b, f"https://www.tiktok.com/search?q={_q(b)}", "Veja quem pergunta nos comentários."),
            ("Reddit", b, f"https://www.reddit.com/search/?q={_q(b)}&sort=new", ""),
            ("Google", b, f"https://www.google.com/search?q={_q(b)}&tbs=qdr:m", "Último mês."),
            ("Facebook", f"Grupos: {grupo}", f"https://www.facebook.com/search/groups/?q={_q(grupo)}", "Leia as regras do grupo antes de responder."),
        ]
    for t in p["hashtags"][:4]:
        t = t.lstrip("#").strip()
        if t:
            itens.append(("Instagram", f"#{t}", f"https://www.instagram.com/explore/tags/{_q(t)}/", ""))
    return [dict(zip(("rede", "rotulo", "url", "dica"), i)) for i in itens]
