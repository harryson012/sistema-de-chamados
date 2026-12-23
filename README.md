# Sistema de Chamados

Sistema para abrir, atender e fechar chamados de suporte de TI, com tela web própria, API REST e relatório de tempo médio de resolução.

Feito com **FastAPI** e **SQLite**, com testes automatizados e documentação interativa gerada pela própria API.

![Testes](https://github.com/harryson012/sistema-de-chamados/actions/workflows/testes.yml/badge.svg)

![Tela de entrada](docs/entrar.png)

![Tela do sistema de chamados](docs/tela.png)

![Chamados fechados](docs/fechados.png)

![Máquinas recebidas do inventário](docs/maquinas.png)

## A tela

- **Quadro:** no alto, a linha do dia mostra cada chamado na hora em que vence. Abaixo, a fila de um lado e a ficha do chamado do outro, com o tempo de espera, o prazo, o que fazer e os botões **Atender** e **Fechar chamado**. Com mais de um técnico, dá para ver todos, só os seus ou os sem responsável.
- **Andamento:** anote o que está acontecendo e anexe um print (Ctrl+V funciona), corrija um chamado aberto errado e reabra um que foi fechado. A solução anterior fica nas anotações.
- **Fechados:** quantos fecharam por dia, quanto ficou no prazo, a nota média e, dia a dia, o que foi feito, por quem e em quanto tempo. **Exportar** gera um resumo do mês em PDF, de uma página, para a chefia, ou a lista completa em Excel.
- **Máquinas:** computadores, tablets e celulares do inventário, com os problemas de cada um, separados em na fila, com chamado aberto e sem pendência.
- **Tarefas:** o que se repete, com as datas dos próximos doze meses.
- **Busca:** o campo do topo filtra a tela enquanto você digita. Enter procura em chamados abertos e fechados, pessoas e máquinas de uma vez, sem se importar com acento, e marca onde achou. **Ctrl+K** leva ao campo.
- **Ajustes:** contas da equipe, tarefas que se repetem, categorias, prazos, cor e modo claro ou escuro, início com o Windows, ícone e avisos ao lado do relógio, atualização sozinha e pasta da cópia de segurança.

## Chamado pronto a partir do inventário

O [Inventário de Máquinas](https://github.com/harryson012/inventario-de-maquinas) (1.7.0 ou mais novo) deixa no computador a lista das máquinas da equipe, e este sistema lê sozinho. Não precisa configurar nada quando os dois estão no mesmo computador.

No quadro ou em **Máquinas**, um clique em **Abrir chamado** registra o chamado com título, descrição, prioridade e o que fazer:

| Problema | Quando aparece | Prioridade |
|---|---|---|
| Disco com sinal de falha | o Windows informa que o disco está falhando | alta |
| Antivírus desligado | nenhum antivírus está ligado | alta |
| Windows sem atualizar | há mais de 60 dias sem atualização instalada | média |
| Disco cheio | o inventário avisa que o disco está quase cheio | média, ou alta a partir de 95% de uso |
| Pouca memória | menos memória que o mínimo do inventário | média |
| Driver com problema | dispositivo sem driver ou com erro | média |
| Driver desatualizado | há versão nova no Windows Update | baixa |
| Sem contato | a máquina não roda o inventário há mais de 30 dias (muda em Ajustes) | média |

Máquina com chamado aberto sai da fila. Se surgir outro problema nela, ele aparece no chamado e pode ser incluído no mesmo chamado. Depois de fechado o chamado, o problema só volta a aparecer se uma leitura nova da máquina ainda mostrar o defeito. No formulário comum, ao escolher a máquina, os problemas dela aparecem marcados e dá para desmarcar.

## Login e outros técnicos

Na primeira vez, o programa pede para criar a conta do **administrador**, que cadastra as outras em **Ajustes > Contas da equipe**. O **técnico** abre, atende e fecha chamados; só o administrador muda ajustes, contas e tarefas. O programa pede o login toda vez que a janela abre; quem marca **Continuar conectado por 30 dias** entra direto. O administrador também pode desativar ou **excluir** uma conta; o nome da pessoa continua nos chamados que ela atendeu.

A senha muda com um **código de seis números enviado por e-mail**, que vale por 15 minutos. Para isso, cada pessoa cadastra o seu e-mail, e o administrador escolhe em **Ajustes > E-mail dos códigos** o endereço que envia. No Gmail, use uma [senha de app](https://myaccount.google.com/apppasswords). No Microsoft 365, a caixa precisa permitir SMTP autenticado, que a Microsoft está aposentando. Também serve o servidor da empresa. A senha desse e-mail é protegida pelo Windows e fica só neste computador. Se o Inventário de Máquinas deste computador já tem um e-mail configurado, ele vale para os dois.

Enquanto não há e-mail configurado, a pessoa troca a senha digitando a atual, e um administrador pode definir uma senha provisória para quem esqueceu.

Para outros técnicos usarem os mesmos chamados, ligue **Ajustes > Outros técnicos na rede** no computador que guarda os chamados. Os outros abrem o endereço mostrado ali pelo navegador e entram com a própria conta. Vem desligado. Antes de ligar, saiba que:

- esse computador precisa ficar ligado, e o Windows pergunta se libera o acesso no firewall (escolha só redes privadas);
- o endereço é `https://NOME-DO-COMPUTADOR:8443/`. As senhas e os chamados passam criptografados, com um certificado criado no próprio computador;
- como nenhuma empresa assina esse certificado, o navegador avisa na primeira vez. Para o aviso sumir, baixe o arquivo em Ajustes e instale nos outros computadores;
- é para a rede interna, nunca para abrir na internet;
- o login protege as telas e a API. Quem usa a mesma conta do Windows nesse computador ainda alcança o arquivo dos chamados.

As senhas são guardadas embaralhadas (scrypt), cinco erros seguidos fazem esperar, e as cópias de segurança não levam as contas.

## Chamados cuidados pelo Inventário

Com o Inventário de Máquinas 2.3.0 ou mais novo na mesma pasta da equipe, os técnicos veem todos os chamados na aba **Chamados** de qualquer computador, e podem fechar, editar e reabrir dali. O programa deixa a lista em `pedidos/chamados-COMPUTADOR.json` (os que esperam e os fechados nos últimos 90 dias) e lê os pedidos de mudança na pasta `recados`:

```json
{"tipo": "chamado", "para": "COMPUTADOR", "chamado": 12, "acao": "fechar", "por": "Bia", "campos": {"solucao": "Cabo trocado"}}
```

`acao` pode ser `fechar`, `editar` ou `reabrir`. O arquivo termina em `.recado`, e a resposta, em `.feito`. **Quem consegue gravar na pasta da equipe consegue ler os chamados e criar esses recados sem passar pelo login**, então dê acesso à pasta só a quem precisa.

## Tarefas que se repetem e categorias

Em **Tarefas**, marque o que precisa ser feito a cada tantos dias, semanas ou meses. No dia, o chamado abre sozinho; se o da vez anterior ainda está aberto, não abre outro.

Cada chamado tem uma categoria, escolhida por quem abre ou adivinhada pelo título e pela descrição. **Fechados** mostra quantos chamados cada uma teve, e o Excel também.

## Prazo e soluções prontas

Cada prioridade tem um prazo em horas: 4 para alta, 10 para média e 30 para baixa. Só conta o horário de trabalho, das 8h às 18h de segunda a sexta, e dá para mudar tudo em **Ajustes**. Os feriados nacionais não contam, e os da cidade ou da empresa podem ser escritos em Ajustes. O programa avisa ao lado do relógio uma hora antes de vencer e quando atrasa. Chamado reaberto recomeça o prazo.

Se o chamado depende de uma peça, de um fornecedor ou de uma resposta, use **Aguardar peça ou resposta**: o prazo para, a pessoa que pediu fica sabendo o motivo e, se houver previsão, o programa avisa no dia. O tempo parado não conta como atraso.

**Passar para outro técnico** muda o responsável e guarda o recado nas anotações.

Ao fechar um chamado, aparecem até três soluções que já resolveram chamados parecidos, pelas palavras e pelos problemas da máquina. Um clique preenche o texto.

## Peças usadas e resumo do mês

Se há peças no **Estoque** do Inventário de Máquinas 2.1.0 ou mais novo, na mesma pasta da equipe, o fechamento do chamado pergunta quais foram usadas. Elas saem do estoque, e o custo entra no histórico da máquina. O programa avisa quando uma peça chega ao mínimo e quando uma licença está para vencer.

O resumo do mês em PDF traz os números comparados com o mês anterior, os fechamentos por dia, as categorias, quem fechou, as máquinas que deram mais trabalho, as críticas e o que precisa ser comprado. Precisa do Microsoft Edge, que já vem no Windows.

## Cópia de segurança

Uma vez por dia o programa copia todos os chamados, com anotações e prints, e guarda as últimas 30 cópias. Elas começam na pasta de dados do próprio computador: em **Ajustes**, escolha uma pasta da rede, do OneDrive ou de um pendrive. Para restaurar em outro computador, instale o programa e use **Ajustes > Escolher o arquivo .db** antes de abrir o primeiro chamado.

## Pedidos de ajuda da equipe

O programa lê a cada 20 segundos a pasta `pedidos`, dentro da pasta da equipe escolhida no Inventário de Máquinas. Cada pedido é um arquivo `.json` com nome de 32 letras e números, e um print opcional com o mesmo nome (`.png` ou `.jpg`, gravado antes do `.json`):

```json
{"solicitante": "Maria", "setor": "RH", "descricao": "A impressora não imprime", "urgente": false, "identidade": "código da máquina", "maquina": "PC-RH-01"}
```

O pedido vira chamado, e o programa escreve no mesmo arquivo o campo `resposta`, com o número, a situação, quem atende e a solução. Quem cria esses pedidos é o Inventário de Máquinas 1.8.0 ou mais novo. A partir da 2.3.0, o campo `conta` diz de qual conta é o pedido, para a pessoa achá-lo em outro computador. O print sai da pasta 30 dias depois de o chamado fechar, e o pedido, um ano depois.

Depois de fechado, quem pediu diz se resolveu e dá uma nota de 1 a 5 (Inventário 1.10.0 ou mais novo). Isso fica num arquivo ao lado, com o mesmo nome e final `.avaliacao`:

```json
{"resolvido": false, "nota": 2, "comentario": "Parou de novo", "quando": "2026-12-22T10:00:00"}
```

Se não resolveu, o chamado reabre com o comentário nas anotações. O programa também deixa nessa pasta quantos chamados cada máquina teve em 12 meses, para o Inventário dizer quais vale a pena trocar.

## Por que este projeto

Trabalhei cerca de 10 anos em suporte de TI usando sistemas de chamados todos os dias. Aqui eu construo um do lado de quem desenvolve: regras de negócio, banco de dados, validação e testes.

## Fluxo de um chamado

```
aberto  ──atender──▶  em_atendimento  ──fechar──▶  fechado
   ├──────────────────fechar─────────────────────────▲ │
   ▲─────────────────────reabrir───────────────────────┘
```

## Endpoints

| Método | Caminho | O que faz |
|---|---|---|
| POST | `/chamados` | Abre um chamado |
| GET | `/chamados?status=aberto` | Lista chamados, com filtro opcional por status |
| GET | `/chamados/{id}` | Mostra um chamado |
| POST | `/chamados/{id}/atender` | Coloca em atendimento com o nome do técnico |
| POST | `/chamados/{id}/fechar` | Fecha com a solução aplicada |
| PUT | `/maquinas` | Recebe as máquinas do inventário (enviar de novo atualiza) |
| GET | `/maquinas` | Lista as máquinas, com alertas e chamados pendentes |
| GET | `/relatorio` | Total, quantidade por status e prioridade, tempo médio de resolução |

A API pede usuário e senha (HTTP Basic), com a mesma conta da tela. Só `PUT /maquinas` funciona sem conta, e apenas no próprio computador, porque é por ali que o inventário envia as máquinas.

Regras: título com pelo menos 3 letras, prioridade `baixa`, `media` ou `alta`, só chamado aberto pode ir para atendimento, chamado fechado não fecha de novo.

## Instalar (Windows)

Baixe o **SistemaDeChamados.exe** na [última versão](https://github.com/harryson012/sistema-de-chamados/releases/latest), abra e clique em **Instalar**. Ele fica no Menu Iniciar, não precisa de administrador nem do Python, e pode ser removido em Configurações > Aplicativos.

Ao fechar a janela, o programa continua ao lado do relógio, e um aviso do Windows lembra disso toda vez. Clique no ícone para abrir de novo. Para sair de vez, clique com o botão direito no ícone e em **Sair**.

Os chamados ficam em `%LOCALAPPDATA%\SistemaDeChamados\chamados.db`. Até a versão 1.2.0 esse arquivo ficava na pasta do .exe: se o programa novo for aberto nessa mesma pasta, ele copia os chamados sozinho. Se não, use **Ajustes > Escolher o arquivo .db**.

Se o Windows mostrar "O Windows protegeu o computador", clique em **Mais informações** > **Executar assim mesmo**. Se o firewall perguntar e você não ligou o acesso de outros técnicos, pode negar.

Cada versão é publicada pelo GitHub Actions: na aba **Actions**, o fluxo **Publicar versão** roda os testes, gera o .exe com PyInstaller e cria a versão com o .exe anexado (veja `.github/workflows/release.yml`).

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

Abra http://127.0.0.1:8000/ para usar a tela, ou http://127.0.0.1:8000/docs para testar os endpoints da API.

Exemplo pelo terminal:

```bash
curl -u harry -X POST http://127.0.0.1:8000/chamados -H "Content-Type: application/json" -d "{\"titulo\": \"Sem internet\", \"descricao\": \"Cabo solto na mesa 4\", \"solicitante\": \"Ana\", \"prioridade\": \"alta\"}"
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
  contas.py      senhas, sessões e papéis
  correio.py     envio do código de senha por e-mail
  remoto.py      chamados cuidados pelo Inventário, na pasta da equipe
  acesso.py      telas de login, contas, Ajustes e tarefas
  prazos.py      quando cada chamado vence, sem folgas, feriados e tempo parado
  feriados.py    feriados nacionais e os escritos em Ajustes
  estoque.py     peças usadas, na pasta da equipe
  mensal.py      resumo do mês em PDF
  tarefas.py     chamados que abrem sozinhos no dia marcado
  categorias.py  lista de categorias e como adivinhar
  interface.py   telas (HTML gerado no servidor) e formulários
  maquinas.py    lê a lista deixada pelo Inventário de Máquinas
  problemas.py   transforma os alertas em chamados: título, prioridade e o que fazer
  banco.py       comandos SQL no SQLite
  relatorio.py   cálculo dos números do relatório
  programa/      instalação, atualização, janela, ícone ao lado do relógio, ajustes e visual (guia em docs/DESIGN.md)
tests/           testes com pytest; cada teste usa um banco temporário
executavel.py    ponto de entrada do .exe (PyInstaller)
```

## Próximos passos

- [x] Tela web para abrir, atender e fechar chamados
- [x] Login de técnico
- [ ] Rodar com Docker
- [ ] Publicar na nuvem (Azure App Service)
- [x] Receber o inventário do [Inventário de Máquinas](https://github.com/harryson012/inventario-de-maquinas) junto com o chamado

## Tecnologias

Python · FastAPI · Pydantic · SQLite · cryptography · HTML e CSS · pytest · PyInstaller · GitHub Actions

## Licença

MIT. A letra Public Sans, que vai junto com o programa, usa a licença SIL Open Font License (`docs/LICENCA-Public-Sans.txt`).
