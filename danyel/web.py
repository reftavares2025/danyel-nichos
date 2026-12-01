"""Painel do Danyel: só neste computador (127.0.0.1)."""
from __future__ import annotations

import csv
import hmac
import io
import json
import secrets
import threading
from datetime import date
from pathlib import Path
from urllib.parse import quote

from flask import Flask, Response, abort, flash, redirect, render_template, request, session, url_for

from . import caca, cerebro, config, db, nichos
from . import regras as R

AUTORIZACAO = ("li e concordo: uso só posts públicos, envio eu mesmo cada mensagem, respeito a LGPD e as regras das redes, "
               "e apago os dados de quem pedir")


def _lista(txt: str) -> list[str]:
    return [x.strip()[:80] for x in (txt or "").replace("\n", ",").split(",") if x.strip()][:30]


def criar_app(dados: Path | None = None, em_segundo_plano: bool = True) -> Flask:
    app = Flask(__name__)
    segredo = config.segredo(dados)
    banco = db.DB((dados or config.DADOS) / "danyel.db", segredo)
    banco.limpar_antigos(config.DIAS_GUARDA)
    app.secret_key = segredo
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_NAME="danyel", DB=banco,
                      MAX_CONTENT_LENGTH=1_000_000)

    def perfil() -> dict:
        return config.carregar(dados)

    @app.before_request
    def proteger():
        if request.host.split(":")[0] not in ("127.0.0.1", "localhost"):
            abort(403)  # impede que um site de fora finja ser este endereço
        if request.method == "POST":
            tok = session.get("csrf", "")
            if not tok or not hmac.compare_digest(tok, request.form.get("csrf", "")):
                abort(403)
        if request.endpoint not in ("configurar", "privacidade", "static", None) and not perfil()["aceite_em"]:
            return redirect(url_for("configurar"))

    @app.after_request
    def cabecalhos(r):
        r.headers["X-Frame-Options"], r.headers["X-Content-Type-Options"] = "DENY", "nosniff"
        r.headers["Referrer-Policy"], r.headers["Cache-Control"] = "no-referrer", "no-store"
        return r

    @app.context_processor
    def contexto():
        session.setdefault("csrf", secrets.token_hex(16))
        return {"csrf": session["csrf"], "P": perfil(), "ETAPAS": db.ETAPAS, "C": config}

    def analisar(lid: int):
        def tarefa():
            l = banco.lead(lid)
            if l:
                banco.salvar_analise(lid, cerebro.analisar(perfil(), l))
        if em_segundo_plano and perfil()["ia"]:
            threading.Thread(target=tarefa, daemon=True).start()
        else:
            tarefa()

    @app.get("/")
    def inicio():
        etapa = request.args.get("etapa", "")
        onde, args = ("etapa = ?", (etapa,)) if etapa in db.ETAPAS else ("etapa <> 'descartado'", ())
        leads = banco.todos(f"SELECT * FROM leads WHERE {onde} ORDER BY nota DESC, id DESC LIMIT 300", args)
        cont = {r["etapa"]: r["n"] for r in banco.todos("SELECT etapa, COUNT(*) n FROM leads GROUP BY etapa")}
        return render_template("inicio.html", leads=leads, cont=cont, etapa=etapa, hoje=banco.enviados_hoje())

    @app.route("/configurar", methods=["GET", "POST"])
    def configurar():
        p, erro = perfil(), None
        if request.method == "POST":
            f = request.form
            for k in ("negocio", "responsavel", "nicho", "nicho_texto", "oferta", "diferenciais", "preco", "tom"):
                p[k] = f.get(k, "").strip()[:500]
            for k in ("cidades", "frases", "hashtags", "desqualifica"):
                p[k] = _lista(f.get(k, ""))
            p["nicho"] = p["nicho"] if p["nicho"] in nichos.MODELOS else "Outro"
            p["frases"] = p["frases"] or list(nichos.MODELOS[p["nicho"]][0])
            p["hashtags"] = p["hashtags"] or list(nichos.MODELOS[p["nicho"]][1])
            p["tom"] = p["tom"] or config.PADRAO["tom"]
            p["ia"] = f.get("ia") == "1"
            p["situacao"] = nichos.situacao(p["negocio"], p["nicho"], p["nicho_texto"], p["oferta"])
            if not (p["negocio"] and p["responsavel"] and p["oferta"]):
                erro = "Preencha o negócio, seu nome e o que você oferece."
            elif p["situacao"] == "proibido":
                erro = "O Danyel não atende esse tipo de produto ou serviço."
            elif p["situacao"] == "livre" and not p["frases"]:
                erro = "Escreva ao menos uma frase que seu cliente usaria para procurar você."
            elif f.get("aceite") != "1" and not p["aceite_em"]:
                erro = "Marque o compromisso de uso para continuar."
            else:
                p["aceite_em"] = p["aceite_em"] or db.agora()
                config.salvar(p, dados)
                return redirect(url_for("cacar"))
        return render_template("configurar.html", p=p, erro=erro, modelos=nichos.MODELOS, autorizacao=AUTORIZACAO,
                               tem_claude=bool(cerebro.achar_claude())), 400 if erro else 200

    @app.get("/cacar")
    def cacar():
        botao = ("javascript:(()=>{let s=String(getSelection()).trim();if(!s){alert('Selecione o texto do post primeiro.');return}"
                 f"window.open('http://127.0.0.1:{config.PORTA}/capturar?'+new URLSearchParams({{texto:s.slice(0,4000),url:location.href}}),"
                 "'danyel','width=560,height=760')})()")
        return render_template("cacar.html", itens=caca.rota(perfil(), date.today()), botao=botao)

    @app.route("/capturar", methods=["GET", "POST"])
    def capturar():
        erro = None
        if request.method == "POST":
            procurou = request.form.get("me_procurou") == "1"
            try:
                if perfil()["situacao"] != "livre" and not procurou:
                    raise db.Regra("No seu ramo há regras do conselho profissional: só registre quem procurou você.")
                lid, novo = banco.inserir(texto=request.form.get("texto"), url=request.form.get("url", ""),
                                          autor=request.form.get("autor", ""), me_procurou=procurou)
                if novo:
                    analisar(lid)
                return redirect(url_for("lead", lid=lid))
            except db.Regra as e:
                erro = str(e)
        return render_template("capturar.html", v=request.values, erro=erro), 400 if erro else 200

    def achar(lid):
        return banco.lead(lid) or abort(404)

    @app.get("/lead/<int:lid>")
    def lead(lid):
        l = achar(lid)
        hist = banco.todos("SELECT * FROM historico WHERE lead_id = ? ORDER BY id DESC", (lid,))
        pode = perfil()["situacao"] == "livre" or l["me_procurou"]
        wa = f"https://wa.me/{l['telefone']}?text={quote(l['mensagem'] or '')}" if l["telefone"] and pode else ""
        return render_template("lead.html", l=l, a=json.loads(l["analise"]) if l["analise"] else {}, hist=hist, pode=pode, wa=wa)

    @app.post("/lead/<int:lid>")
    def lead_acao(lid):
        achar(lid)
        acao = request.form.get("acao")
        try:
            if acao == "salvar":
                banco.editar(lid, cerebro.com_saida(request.form.get("mensagem", "")), request.form.get("notas", ""))
            elif acao == "enviei":
                banco.registrar_contato(lid, config.LIMITE_DIA, config.DIAS_RETORNO, perfil()["situacao"] == "livre")
            elif acao == "etapa":
                banco.mudar_etapa(lid, request.form.get("etapa", ""))
            elif acao == "reanalisar":
                analisar(lid)
            elif acao in ("apagar", "bloquear"):
                banco.apagar(lid, acao == "bloquear")
                flash("Dados apagados." + (" Esta pessoa não será mais sugerida." if acao == "bloquear" else ""))
                return redirect(url_for("inicio"))
        except db.Regra as e:
            flash(str(e))
        return redirect(url_for("lead", lid=lid))

    @app.get("/lead/<int:lid>/dados.json")
    def lead_dados(lid):
        """Cópia dos dados para entregar à própria pessoa, se ela pedir (LGPD, art. 18)."""
        l = achar(lid)
        l.pop("impressao")
        l["historico"] = banco.todos("SELECT quando, evento FROM historico WHERE lead_id = ?", (lid,))
        return Response(json.dumps(l, ensure_ascii=False, indent=2), mimetype="application/json",
                        headers={"Content-Disposition": f"attachment; filename=dados-{lid}.json"})

    @app.get("/exportar.csv")
    def exportar():
        def celula(v):  # célula que começa com = + - @ viraria fórmula no Excel
            v = "" if v is None else str(v)
            return "'" + v if v[:1] in "=+-@\t\r" and v else v
        buf = io.StringIO()
        w = csv.writer(buf, delimiter=";")
        cols = ["id", "criado", "rede", "url", "autor", "telefone", "etapa", "nota", "texto", "mensagem", "notas"]
        w.writerow(cols)
        for l in banco.todos("SELECT * FROM leads ORDER BY id"):
            w.writerow([celula(l[c]) for c in cols])
        return Response("﻿" + buf.getvalue(), mimetype="text/csv",
                        headers={"Content-Disposition": "attachment; filename=meus-contatos.csv"})

    @app.get("/privacidade")
    def privacidade():
        return render_template("privacidade.html")

    @app.template_filter("dh")
    def dh(v):
        return f"{v[8:10]}/{v[5:7]}/{v[:4]} {v[11:16]}" if v else ""

    app.jinja_env.filters["url_ok"] = R.url_segura
    return app
