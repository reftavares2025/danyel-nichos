"""Perfil do negócio, salvo só neste computador (data/perfil.yaml)."""
from __future__ import annotations

import secrets
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
DADOS = RAIZ / "data"
LIMITE_DIA, DIAS_GUARDA, DIAS_RETORNO, PORTA = 10, 90, 3, 5557
PADRAO = {"negocio": "", "responsavel": "", "nicho": "", "nicho_texto": "", "oferta": "", "diferenciais": "", "preco": "",
          "cidades": [], "frases": [], "hashtags": [], "desqualifica": [], "tom": "próximo, educado e sem insistência",
          "ia": False, "aceite_em": "", "situacao": "livre"}


def carregar(dados: Path | None = None) -> dict:
    arq = (dados or DADOS) / "perfil.yaml"
    p = {k: (list(v) if isinstance(v, list) else v) for k, v in PADRAO.items()}
    if arq.exists():
        p.update({k: v for k, v in (yaml.safe_load(arq.read_text(encoding="utf-8")) or {}).items() if k in PADRAO})
    return p


def salvar(p: dict, dados: Path | None = None) -> None:
    d = dados or DADOS
    d.mkdir(parents=True, exist_ok=True)
    (d / "perfil.yaml").write_text(yaml.safe_dump({k: p[k] for k in PADRAO}, allow_unicode=True, sort_keys=False),
                                   encoding="utf-8")


def segredo(dados: Path | None = None) -> str:
    d = dados or DADOS
    d.mkdir(parents=True, exist_ok=True)
    arq = d / "segredo.txt"
    if not arq.exists():
        arq.write_text(secrets.token_hex(32), encoding="utf-8")
    return arq.read_text(encoding="utf-8").strip()
