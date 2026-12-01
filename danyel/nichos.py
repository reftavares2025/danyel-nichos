"""Nichos: modelos prontos, nichos com regra de conselho e nichos proibidos."""
from __future__ import annotations

from .regras import norm

# nicho: (frases de quem procura, hashtags)
MODELOS = {
    "Imóveis": (["procuro casa", "quero comprar casa", "procuro terreno", "indicação de corretor"], ["imoveis", "casaavenda"]),
    "Restaurante e delivery": (["onde comer", "indicação de restaurante", "melhor pizza", "quem entrega"], ["ondecomer", "delivery"]),
    "Salão e beleza": (["indicação de salão", "procuro manicure", "indicação de cabeleireira"], ["salaodebeleza", "unhas"]),
    "Barbearia": (["indicação de barbeiro", "procuro barbearia"], ["barbearia"]),
    "Pet shop": (["indicação de banho e tosa", "procuro pet shop", "hotel para cachorro"], ["petshop", "banhoetosa"]),
    "Oficina automotiva": (["indicação de mecânico", "procuro oficina", "mecânico de confiança"], ["oficinamecanica"]),
    "Energia solar": (["energia solar vale a pena", "orçamento energia solar", "conta de luz cara"], ["energiasolar"]),
    "Marcenaria e móveis": (["procuro marceneiro", "móveis planejados", "indicação de marcenaria"], ["moveisplanejados"]),
    "Construção e reforma": (["procuro pedreiro", "indicação de pintor", "orçamento de reforma"], ["reforma"]),
    "Fotografia e eventos": (["procuro fotógrafo", "indicação de buffet", "decoração de festa"], ["fotografia", "festainfantil"]),
    "Academia e esportes": (["indicação de academia", "procuro personal"], ["academia"]),
    "Escola e cursos": (["indicação de curso", "procuro escola", "aula de inglês"], ["curso"]),
    "Pousada e turismo": (["onde ficar em", "indicação de pousada"], ["pousada", "turismo"]),
    "Contabilidade": (["procuro contador", "como abrir mei", "indicação de contador"], ["contabilidade", "mei"]),
    "Sites e automação": (["preciso de um site", "quem faz site", "automatizar whatsapp"], ["marketingdigital"]),
    "Outro": ([], []),
}

# Profissões com regra própria de publicidade/captação: o Danyel só organiza quem procurou a pessoa.
RESTRITOS = ["advog", "advocacia", "juridic", "medic", "odonto", "dentista", "dentari", "psicolog", "psiquiatr",
             "terapeut", "fisioterap", "nutricion", "fonoaudiolog", "enfermag", "clinica", "hospital", "farmac",
             "veterinari", "biomedic", "harmonizacao", "plano de saude", "funerari"]
PROIBIDOS = ["aposta", "cassino", "casino", "jogo do bicho", "tigrinho", "arma de fogo", "venda de armas", "municao",
             "maconha", "cocaina", "vape", "cigarro", "conteudo adulto", "acompanhante", "piramide financeira",
             "seguidores comprados", "documento falso"]


def situacao(*textos: str) -> str:
    """'proibido', 'restrito' ou 'livre'."""
    t = norm(" ".join(x or "" for x in textos))
    if any(p in t for p in PROIBIDOS):
        return "proibido"
    return "restrito" if any(p in t for p in RESTRITOS) else "livre"
