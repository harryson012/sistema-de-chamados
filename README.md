# Sistema de Chamados

API REST para abrir, atender e fechar chamados de suporte de TI, com relatório de tempo médio de resolução.

Feita com **FastAPI** e **SQLite**, com testes automatizados e documentação interativa gerada pela própria API.

![Testes](https://github.com/harryson012/sistema-de-chamados/actions/workflows/testes.yml/badge.svg)

## Por que este projeto

Trabalhei cerca de 10 anos em suporte de TI usando sistemas de chamados todos os dias. Aqui eu construo um do lado de quem desenvolve: regras de negócio, banco de dados, validação e testes.

## Fluxo de um chamado

```
aberto  ──atender──▶  em_atendimento  ──fechar──▶  fechado
   └──────────────────fechar─────────────────────────▲
```

## Endpoints

| Método | Caminho | O que faz |
|---|---|---|
| POST | `/chamados` | Abre um chamado |
| GET | `/chamados?status=aberto` | Lista chamados, com filtro opcional por status |
| GET | `/chamados/{id}` | Mostra um chamado |
| POST | `/chamados/{id}/atender` | Coloca em atendimento com o nome do técnico |
| POST | `/chamados/{id}/fechar` | Fecha com a solução aplicada |
| GET | `/relatorio` | Total, quantidade por status e prioridade, tempo médio de resolução |

Regras: título com pelo menos 3 letras, prioridade `baixa`, `media` ou `alta`, só chamado aberto pode ir para atendimento, chamado fechado não fecha de novo.

## Baixar o programa (Windows)

Baixe o **SistemaDeChamados.exe** na [última versão](https://github.com/harryson012/sistema-de-chamados/releases/latest) e dê dois cliques. A API sobe em http://127.0.0.1:8000 e a documentação abre no navegador, onde dá para abrir, atender e fechar chamados. O banco `chamados.db` fica na mesma pasta do programa. Para parar, feche a janela preta.

Se o Windows mostrar "O Windows protegeu o computador", clique em **Mais informações** > **Executar assim mesmo**. Se o firewall perguntar, pode negar o acesso à rede: o programa só atende o próprio computador.

## Como rodar pelo código

Precisa do Python 3.10 ou mais novo.

```bash
git clone https://github.com/harryson012/sistema-de-chamados.git
cd sistema-de-chamados
python -m venv .venv
.venv\Scripts\activate        # no Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Abra http://127.0.0.1:8000/docs para testar todos os endpoints pelo navegador.

Exemplo pelo terminal:

```bash
curl -X POST http://127.0.0.1:8000/chamados -H "Content-Type: application/json" -d "{\"titulo\": \"Sem internet\", \"descricao\": \"Cabo solto na mesa 4\", \"solicitante\": \"Ana\", \"prioridade\": \"alta\"}"
```

## Testes

```bash
pip install -r requirements-dev.txt
python -m pytest -v
```

## Como o código está organizado

```
app/
  main.py        rotas da API e validação dos dados (FastAPI + Pydantic)
  banco.py       comandos SQL no SQLite
  relatorio.py   cálculo dos números do relatório
tests/           testes com pytest; cada teste usa um banco temporário
executavel.py    ponto de entrada do .exe (PyInstaller): sobe a API e abre o navegador
```

## Próximos passos

- [ ] Página web simples para abrir chamados sem usar o /docs
- [ ] Login de técnico
- [ ] Rodar com Docker
- [ ] Publicar na nuvem (Azure App Service)
- [ ] Receber o inventário do [Inventário de Máquinas](https://github.com/harryson012/inventario-de-maquinas) junto com o chamado

## Tecnologias

Python · FastAPI · Pydantic · SQLite · pytest · PyInstaller · GitHub Actions

## Licença

MIT
