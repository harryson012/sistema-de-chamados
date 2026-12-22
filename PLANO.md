# Plano: Sistema de Chamados

Pensado para os seus blocos de 1h30 (15h15 às 16h45). Comece depois de subir o Inventário.
O código inicial já cobre as etapas 1 a 4.

| # | Etapa | O que fazer | Commit sugerido |
|---|---|---|---|
| 1 | Preparar | Criar o repositório, copiar os arquivos, rodar `uvicorn` e abrir o `/docs` | `Primeira versão da API de chamados` |
| 2 | Entender o banco | Ler `banco.py`; abrir o `chamados.db` no DB Browser for SQLite e ver a tabela | `Comenta o esquema do banco` |
| 3 | Entender as rotas | Ler `main.py`; abrir, atender e fechar um chamado pelo `/docs` | `Ajusta mensagens da API` |
| 4 | Testes | Rodar `pytest` e ler cada teste; ver o Actions ficar verde | `Confere testes no Actions` |
| 5 | Nova regra | Adicionar "reabrir chamado" com rota, regra e teste | `Permite reabrir chamado` |
| 6 | Página web | Criar uma página HTML simples que chama a API para listar e abrir chamados | `Página para abrir chamados` |
| 7 | Docker | Escrever um `Dockerfile` e rodar a API num container | `Roda com Docker` |
| 8 | Nuvem | Publicar no Azure App Service (conversa direto com o AZ-900) | `Publica no Azure` |

Dica para entrevista: as etapas 5 e 6 são as que mais rendem conversa, porque mostram você mudando o sistema sozinho.
