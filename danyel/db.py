"""Banco local. LGPD: guarda pouco, apaga sozinho, e quem pediu para sair vira só um código irreversível."""
from __future__ import annotations

import hashlib
import hmac
import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from . import regras as R

ETAPAS = {"novo": "Novo", "qualificado": "Qualificado", "abordado": "Abordado", "respondeu": "Respondeu",
          "proposta": "Proposta", "fechado": "Fechado", "descartado": "Descartado"}
ESQUEMA = """
CREATE TABLE IF NOT EXISTS leads (id INTEGER PRIMARY KEY AUTOINCREMENT, criado TEXT, atualizado TEXT, impressao TEXT UNIQUE,
  rede TEXT, url TEXT, autor TEXT, texto TEXT, telefone TEXT, me_procurou INTEGER DEFAULT 0, etapa TEXT DEFAULT 'novo',
  nota INTEGER, analise TEXT, mensagem TEXT DEFAULT '', notas TEXT DEFAULT '', abordado_em TEXT, retorno_em TEXT);
CREATE TABLE IF NOT EXISTS historico (id INTEGER PRIMARY KEY, lead_id INTEGER, quando TEXT, evento TEXT);
CREATE TABLE IF NOT EXISTS nao_contatar (chave TEXT PRIMARY KEY, quando TEXT);
CREATE TABLE IF NOT EXISTS envios (id INTEGER PRIMARY KEY, dia TEXT);
"""


class Regra(Exception):
    """Ação impedida por uma regra de proteção."""


class _Con(sqlite3.Connection):
    def __exit__(self, *a):
        try:
            return super().__exit__(*a)
        finally:
            self.close()


def agora() -> str:
    return datetime.now().isoformat(timespec="seconds")


class DB:
    def __init__(self, caminho: Path, segredo: str):
        self.caminho, self.segredo = str(caminho), segredo.encode()
        Path(caminho).parent.mkdir(parents=True, exist_ok=True)
        with self.con() as c:
            c.executescript(ESQUEMA)

    def con(self):
        c = sqlite3.connect(self.caminho, timeout=15, factory=_Con)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA secure_delete = ON")
        return c

    def todos(self, sql, args=()):
        with self.con() as c:
            return [dict(r) for r in c.execute(sql, args)]

    def lead(self, lid):
        r = self.todos("SELECT * FROM leads WHERE id = ?", (lid,))
        return r[0] if r else None

    def _codigo(self, *partes) -> str:
        return hmac.new(self.segredo, "|".join(partes).encode(), hashlib.sha256).hexdigest()

    def _chaves(self, rede, autor, telefone, url):
        ch = []
        if R.norm(autor):
            ch.append(self._codigo("nome", rede or "", R.norm(autor).lstrip("@")))
        if telefone:
            ch.append(self._codigo("fone", telefone))
        if url:
            ch.append(self._codigo("url", url.lower()))
        return ch

    def _tem_bloqueio(self, chaves) -> bool:
        return any(self.todos("SELECT 1 FROM nao_contatar WHERE chave = ?", (k,)) for k in chaves)

    def bloqueado(self, rede="", autor="", telefone="", url="") -> bool:
        return self._tem_bloqueio(self._chaves(rede, autor, telefone, url))

    def inserir(self, *, texto, url="", autor="", me_procurou=False) -> tuple[int, bool]:
        texto, autor, url = (texto or "").strip()[:4000], (autor or "").strip()[:80], R.url_segura(url)
        if len(texto) < 8:
            raise Regra("Texto muito curto.")
        rede, fone = R.rede_da_url(url), R.telefone(texto)
        imp = self._codigo("post", R.norm(texto), url)
        if self.bloqueado(rede, autor, fone or "", url) or self._tem_bloqueio([imp]):
            raise Regra("Esta pessoa pediu para não ser contatada.")
        alerta = R.alerta_lgpd(texto)
        if alerta:
            raise Regra(f"Não guardei: {alerta}.")
        with self.con() as c:
            ja = c.execute("SELECT id FROM leads WHERE impressao = ?", (imp,)).fetchone()
            if ja:
                return ja["id"], False
            t = agora()
            lid = c.execute("INSERT INTO leads (criado, atualizado, impressao, rede, url, autor, texto, telefone, me_procurou) "
                            "VALUES (?,?,?,?,?,?,?,?,?)",
                            (t, t, imp, rede, url, autor, texto, fone, int(me_procurou))).lastrowid
            self._ev(c, lid, "capturado" + (" (a pessoa procurou a empresa)" if me_procurou else ""))
        return lid, True

    @staticmethod
    def _ev(c, lid, txt):
        c.execute("INSERT INTO historico (lead_id, quando, evento) VALUES (?,?,?)", (lid, agora(), txt))

    def salvar_analise(self, lid, a: dict):
        with self.con() as c:
            l = c.execute("SELECT etapa FROM leads WHERE id = ?", (lid,)).fetchone()
            if not l:
                return  # foi apagado enquanto a IA pensava
            etapa = l["etapa"]
            if etapa == "novo":
                etapa = "descartado" if a["descartar"] else ("qualificado" if a["interessado"] and a["nota"] >= 50 else "novo")
            c.execute("UPDATE leads SET nota=?, analise=?, mensagem=?, etapa=?, atualizado=? WHERE id=?",
                      (a["nota"], json.dumps(a, ensure_ascii=False), a["mensagem"], etapa, agora(), lid))
            self._ev(c, lid, f"analisado: nota {a['nota']} ({a['fonte']})")

    def editar(self, lid, mensagem, notas):
        with self.con() as c:
            c.execute("UPDATE leads SET mensagem=?, notas=?, atualizado=? WHERE id=?",
                      (mensagem[:1500], notas[:2000], agora(), lid))

    def enviados_hoje(self) -> int:
        return self.todos("SELECT COUNT(*) n FROM envios WHERE dia = ?", (agora()[:10],))[0]["n"]

    def registrar_contato(self, lid, limite: int, dias_retorno: int, livre: bool = True):
        """1ª abordagem e, no máximo, 1 retorno. Depois disso, só se a pessoa responder."""
        with self.con() as c:
            c.execute("BEGIN IMMEDIATE")
            l = c.execute("SELECT * FROM leads WHERE id = ?", (lid,)).fetchone()
            if not l or l["etapa"] == "descartado" or not (livre or l["me_procurou"]):
                raise Regra("Este contato não pode ser abordado.")
            dia = agora()[:10]
            if c.execute("SELECT COUNT(*) n FROM envios WHERE dia = ?", (dia,)).fetchone()["n"] >= limite:
                raise Regra(f"Limite de {limite} contatos por dia atingido.")
            if l["retorno_em"]:
                raise Regra("Já houve um retorno. Agora só se a pessoa responder.")
            if l["abordado_em"]:
                if l["etapa"] != "abordado":
                    raise Regra("Este contato já avançou: continue a conversa por onde a pessoa falou.")
                if datetime.fromisoformat(l["abordado_em"]) > datetime.now() - timedelta(days=dias_retorno):
                    raise Regra(f"Espere {dias_retorno} dias para o único retorno.")
                c.execute("UPDATE leads SET retorno_em=?, atualizado=? WHERE id=?", (agora(), agora(), lid))
                self._ev(c, lid, "retorno único feito")
            else:
                c.execute("UPDATE leads SET abordado_em=?, etapa='abordado', atualizado=? WHERE id=?", (agora(), agora(), lid))
                self._ev(c, lid, "abordado")
            c.execute("INSERT INTO envios (dia) VALUES (?)", (dia,))

    def mudar_etapa(self, lid, etapa):
        if etapa not in ETAPAS or etapa == "abordado":
            raise Regra("Etapa inválida.")
        with self.con() as c:
            if c.execute("UPDATE leads SET etapa=?, atualizado=? WHERE id=?", (etapa, agora(), lid)).rowcount:
                self._ev(c, lid, f"etapa: {ETAPAS[etapa]}")

    def apagar(self, lid, bloquear: bool):
        """Apaga os dados. Com bloquear, fica só o código irreversível que impede nova captura."""
        with self.con() as c:
            l = c.execute("SELECT * FROM leads WHERE id = ?", (lid,)).fetchone()
            if not l:
                return
            if bloquear:
                for k in self._chaves(l["rede"], l["autor"], l["telefone"], l["url"]) + [l["impressao"]]:
                    c.execute("INSERT OR IGNORE INTO nao_contatar VALUES (?,?)", (k, agora()))
            c.execute("DELETE FROM historico WHERE lead_id = ?", (lid,))
            c.execute("DELETE FROM leads WHERE id = ?", (lid,))

    def limpar_antigos(self, dias: int) -> int:
        limite = (datetime.now() - timedelta(days=dias)).isoformat(timespec="seconds")
        velhos = self.todos("SELECT id FROM leads WHERE atualizado < ? AND etapa <> 'fechado'", (limite,))
        for v in velhos:
            self.apagar(v["id"], bloquear=False)
        return len(velhos)
