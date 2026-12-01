# Danyel

**Ajuda você a achar, nas redes sociais, quem já está procurando o que você vende. Serve para quase qualquer nicho.**

Feito por RC Systens. Roda no seu computador (Windows) e os contatos ficam só com você.

## O que ele faz

1. **Aprende o seu negócio:** nicho, oferta, cidades e as frases que seu cliente usa.
2. **Monta as buscas do dia** para Facebook, Instagram, TikTok, X, Reddit e Google. Você abre com a sua conta.
3. **Recebe o post com um clique:** selecione o texto de quem está procurando e use o botão **Enviar ao Danyel**.
4. **Dá nota de 0 a 100** e mostra o motivo.
5. **Escreve a mensagem** de abordagem, para você revisar e enviar.
6. **Organiza o funil:** novo, qualificado, abordado, respondeu, proposta, fechado.
7. **Cuida da LGPD:** limita contatos, apaga dados e respeita quem pediu para sair.

## Exemplos por nicho

| Nicho | Alguém publica... | O Danyel ajuda você a... |
|---|---|---|
| Confeitaria | "Alguém indica bolo de aniversário no Crato?" | responder com a sua oferta |
| Oficina | "Procuro mecânico de confiança" | se apresentar e perguntar qual é o problema |
| Imóveis | "Quero comprar casa até 300 mil" | qualificar e oferecer o imóvel certo |
| Energia solar | "Conta de luz cara, solar vale a pena?" | iniciar uma conversa sobre orçamento |
| Fotografia | "Indicação de fotógrafo para casamento" | mostrar disponibilidade |
| Pet shop | "Quem faz banho e tosa?" | convidar para agendar |

Há 15 nichos prontos e a opção **Outro**, para descrever o seu. Os exemplos são ilustrativos.

## O que ele NÃO faz

- Não entra nas redes, não copia perfis, não comenta e **não envia mensagem sozinho**.
- Não garante clientes nem vendas.
- Não aborda desconhecidos em áreas como saúde e advocacia: nelas, só organiza quem procurou o profissional.
- Não atende apostas, armas, cigarro e similares.

## Como instalar

1. Instale o [Python 3.11 ou mais novo](https://www.python.org/downloads/), marcando **Add to PATH**.
2. Nesta página, clique em **Code > Download ZIP** e descompacte.
3. Dê dois cliques em **INICIAR DANYEL.bat**. O painel abre em `http://127.0.0.1:5557`.
4. Preencha **Meu negócio** e clique em **Buscar hoje**.

A IA é opcional e usa a **sua** conta do [Claude Code](https://claude.com/claude-code). Sem ela, o Danyel funciona com regras simples.

## Privacidade e LGPD

- Os contatos ficam na pasta `data`, no seu computador. **Nunca compartilhe essa pasta.**
- Registra até 10 contatos por dia e um único retorno por pessoa.
- Quem pede para sair tem os dados apagados e não volta a ser capturado.
- Contatos parados há 90 dias são apagados quando o programa abre.
- Recusa textos com sinais de menor de idade, saúde, religião, política, raça ou orientação sexual. O filtro não pega tudo: confira também.
- Você decide quem contatar e responde por isso. Siga a LGPD e as regras de cada rede. Isto não substitui um advogado.

## Testes

```
pip install -r requirements.txt pytest
python -m pytest -q tests
```

Versão inicial, em teste. Licença de uso em [LICENSE](LICENSE).
