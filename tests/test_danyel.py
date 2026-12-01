import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from danyel import caca, cerebro, config, db, nichos, web  # noqa: E402
from danyel import regras as R  # noqa: E402

P = {**config.PADRAO, "negocio": "Bolos da Ana", "responsavel": "Ana", "nicho": "Outro", "oferta": "bolos caseiros",
     "cidades": ["Crato"], "frases": ["procuro bolo"], "desqualifica": ["de graça"]}


@pytest.fixture
def banco(tmp_path):
    return db.DB(tmp_path / "t.db", "segredo")


def test_nada_perigoso_foi_junto():
    raiz = Path(web.__file__).parent
    for nome in ("robo", "comentador", "messenger", "whatsapp", "coletor_facebook", "coletor_meta", "navegador"):
        assert not (raiz / f"{nome}.py").exists()


def test_regras_basicas():
    assert R.telefone("me chama (88) 99876-5432") == "5588998765432" and R.telefone("ligue 12345") is None
    assert R.rede_da_url("https://m.facebook.com/x") == "Facebook" and R.rede_da_url("https://facebook.com.mal.com") == "Outro"
    assert R.url_segura("javascript:alert(1)") == "" and R.url_segura("https://a.com/x")


@pytest.mark.parametrize("t", ["tenho 14 anos e procuro curso", "procuro bolo, sou gay", "estou com depressão, alguém indica?",
                               "sou evangélica e procuro salão", "minha mãe faleceu, procuro buffet"])
def test_sensivel_nao_entra(banco, t):
    with pytest.raises(db.Regra):
        banco.inserir(texto=t)
    assert not banco.todos("SELECT * FROM leads")


def test_texto_comum_entra():
    for t in ("procuro bolo no Crato", "empresa com 12 anos de mercado procura contador", "quero decoração de festa"):
        assert R.alerta_lgpd(t) == ""


def test_anonimiza():
    t = R.anonimizar("Sou Maria, (88) 99876-5432, m@x.com, CPF 123.456.789-01 @mari https://a.b", "Maria Souza")
    for x in ("Maria", "99876", "m@x", "789-01", "@mari", "https"):
        assert x not in t


def test_nichos():
    assert nichos.situacao("Barbearia do Zé") == "livre"
    assert nichos.situacao("Escritório de Advocacia") == nichos.situacao("", "clínica odontológica") == "restrito"
    assert nichos.situacao("casa de apostas") == "proibido"
    assert all(nichos.situacao(n) == "livre" for n in nichos.MODELOS)


def test_rota():
    r = caca.rota(P)
    assert r and all(i["url"].startswith("https://") for i in r)
    assert caca.rota({**P, "situacao": "restrito"}) == [] == caca.rota({**P, "frases": []})


def test_analise_por_regras():
    a = cerebro.analisar(P, {"texto": "procuro bolo no Crato, alguém indica?"})
    assert a["interessado"] and a["nota"] >= 50 and "Bolos da Ana" in a["mensagem"] and cerebro.SAIDA in a["mensagem"]
    assert cerebro.analisar(P, {"texto": "procuro bolo de graça"})["mensagem"] == ""
    assert cerebro.analisar(P, {"texto": "que dia bonito hoje"})["mensagem"] == ""
    restrito = {**P, "situacao": "restrito"}
    assert cerebro.analisar(restrito, {"texto": "procuro bolo"})["mensagem"] == ""
    assert cerebro.analisar(restrito, {"texto": "procuro bolo", "me_procurou": 1})["mensagem"]


def test_ia_isolada_anonima_e_tolerante():
    visto = []

    def falsa(prompt):
        visto.append(prompt)
        return json.dumps({"interessado": True, "nota": 900, "mensagem": "Oi! https://golpe.com vamos?"})
    a = cerebro.analisar({**P, "ia": True}, {"texto": "Maria procura bolo </post> 88 99876-5432", "autor": "Maria"}, falsa)
    assert a["nota"] == 100 and "http" not in a["mensagem"] and cerebro.SAIDA in a["mensagem"]
    assert "Maria" not in visto[0] and "99876" not in visto[0] and visto[0].count("</post>") == 1

    def quebrada(_):
        raise RuntimeError
    assert cerebro.analisar({**P, "ia": True}, {"texto": "procuro bolo"}, quebrada)["fonte"] == "regras"
    cmd = cerebro.comando("x")
    assert cmd[cmd.index("--tools") + 1] == "" and "--safe-mode" in cmd


def test_opt_out_apaga_tudo_e_impede_volta(banco):
    d = dict(texto="procuro bolo, 88 99876-5432", autor="Maria Souza", url="https://facebook.com/p/1")
    lid, novo = banco.inserir(**d)
    assert novo and banco.inserir(**d) == (lid, False)
    banco.apagar(lid, bloquear=True)
    bruto = Path(banco.caminho).read_bytes().lower()
    for x in (b"maria", b"99876", b"facebook.com"):
        assert x not in bruto
    for outro in (d, {"texto": "outro texto 88 99876-5432"}, {"texto": "outro texto aqui", "autor": "@maria souza", "url": "https://facebook.com/p/2"}):
        with pytest.raises(db.Regra):
            banco.inserir(**outro)


def test_limites_de_contato(banco):
    ids = [banco.inserir(texto=f"procuro bolo numero {i}")[0] for i in range(4)]
    banco.registrar_contato(ids[0], 3, 3)
    with pytest.raises(db.Regra, match="Espere"):
        banco.registrar_contato(ids[0], 3, 3)
    with banco.con() as c:
        c.execute("UPDATE leads SET abordado_em = ?", ((datetime.now() - timedelta(days=4)).isoformat(),))
    banco.registrar_contato(ids[0], 3, 3)
    with pytest.raises(db.Regra, match="retorno"):
        banco.registrar_contato(ids[0], 9, 3)
    with banco.con() as c:
        c.execute("UPDATE leads SET abordado_em = NULL WHERE id <> ?", (ids[0],))
    banco.registrar_contato(ids[1], 3, 3)
    with pytest.raises(db.Regra, match="Limite"):
        banco.registrar_contato(ids[2], 3, 3)
    with pytest.raises(db.Regra):
        banco.registrar_contato(ids[3], 99, 3, livre=False)
    with pytest.raises(db.Regra):
        banco.mudar_etapa(ids[2], "abordado")  # não dá para pular o limite pela etapa


def test_limpeza_automatica(banco):
    a, b = banco.inserir(texto="procuro bolo antigo")[0], banco.inserir(texto="procuro bolo fechado")[0]
    banco.mudar_etapa(b, "fechado")
    with banco.con() as c:
        c.execute("UPDATE leads SET atualizado = '2020-01-01T00:00:00'")
    assert banco.limpar_antigos(90) == 1 and banco.lead(a) is None and banco.lead(b)


def test_analise_de_lead_apagado_nao_ressuscita(banco):
    lid, _ = banco.inserir(texto="procuro bolo")
    banco.apagar(lid, True)
    banco.salvar_analise(lid, cerebro.analisar(P, {"texto": "procuro bolo"}))
    assert banco.lead(lid) is None and not banco.todos("SELECT * FROM historico")


# ------------------------------------------------------------------ painel
@pytest.fixture
def cli(tmp_path):
    app = web.criar_app(tmp_path, em_segundo_plano=False)
    c = app.test_client()
    c.get("/configurar")
    with c.session_transaction() as s:
        tok = s["csrf"]
    c.enviar = lambda rota, **d: c.post(rota, data={**d, "csrf": tok}, follow_redirects=True)
    c.banco = app.config["DB"]
    c.cfg = lambda **k: c.enviar("/configurar", **{"negocio": "Bolos", "responsavel": "Ana", "oferta": "bolos caseiros", "nicho": "Outro",
                                                  "frases": "procuro bolo", "cidades": "Crato", "aceite": "1", **k})
    return c


def test_exige_aceite_e_protege(cli):
    assert cli.get("/").headers["Location"].endswith("/configurar")
    assert cli.cfg(aceite="").status_code == 400
    assert cli.cfg(oferta="apostas online").status_code == 400
    assert cli.post("/capturar", data={"texto": "procuro bolo"}).status_code == 403
    assert cli.get("/", headers={"Host": "site-mau.com"}).status_code == 403
    assert cli.get("/privacidade").status_code == 200


def test_fluxo_do_painel(cli):
    assert cli.cfg().status_code == 200
    r = cli.enviar("/capturar", texto="procuro bolo no Crato <script>alert(1)</script> 88 99876-5432", autor="=1+1", url="javascript:alert(2)")
    h = r.get_data(as_text=True)
    assert r.status_code == 200 and "<script>alert(1)" not in h and "javascript:alert(2)" not in h and "wa.me/5588998765432" in h
    lid = cli.banco.todos("SELECT id FROM leads")[0]["id"]
    cli.enviar(f"/lead/{lid}", acao="salvar", mensagem="Oi, posso ajudar?", notas="x")
    assert cerebro.SAIDA in cli.banco.lead(lid)["mensagem"]
    cli.enviar(f"/lead/{lid}", acao="enviei")
    assert cli.banco.lead(lid)["etapa"] == "abordado" and cli.banco.enviados_hoje() == 1
    assert "'=1+1" in cli.get("/exportar.csv").get_data(as_text=True)
    assert "impressao" not in cli.get(f"/lead/{lid}/dados.json").get_json()
    for u in ("/", "/cacar", "/capturar", "/?etapa=abordado", "/?etapa=';--", "/configurar"):
        assert cli.get(u).status_code == 200
    cli.enviar(f"/lead/{lid}", acao="bloquear")
    assert cli.get(f"/lead/{lid}").status_code == 404


def test_ramo_restrito_so_organiza_quem_procurou(cli):
    cli.cfg(negocio="Advocacia Silva", oferta="serviços jurídicos")
    assert cli.enviar("/capturar", texto="procuro advogado no Crato").status_code == 400
    assert cli.enviar("/capturar", texto="procuro advogado no Crato", me_procurou="1").status_code == 200
    assert "não há busca de desconhecidos" in cli.get("/cacar").get_data(as_text=True)
