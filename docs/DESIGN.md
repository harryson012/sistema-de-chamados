# Sistema visual: a mesa de despacho

O Sistema de Chamados trata de **tempo e fila**. Toda decisão visual parte daí.

## Ideias que não mudam

- **A ficha.** O chamado aberto é uma ficha de papel com canhoto picotado. No canhoto só entra tempo: espera, prazo usado e número.
- **A linha do dia.** Cada chamado é um bilhete parado na hora em que vence. Atrasados ficam antes da régua, os de outro dia depois.
- **Fila e ficha lado a lado.** Escolher um chamado não tira a fila da tela. As duas rolam separadas.
- **Um azul só.** A cor escolhida pela pessoa marca a ação principal, a tela atual e o prazo. Vermelho é só atraso e prioridade alta.

## Uma organização por tela

| Tela | O que organiza |
|---|---|
| Quadro | a hora em que cada chamado vence |
| Fechados | o dia em que fechou, com o resultado ao lado: tempo, prazo, nota, categorias |
| Máquinas | o que falta fazer em cada uma: na fila, com chamado, sem pendência |
| Tarefas | os doze meses à frente, uma marca por data |
| Busca | o tipo do que foi achado, com o termo marcado |
| Ajustes | um índice que acompanha a rolagem |

O chamado parado sai da linha do dia, porque não tem hora para vencer, e a barra do prazo fica listrada.

## A porta

De um lado, a hora grande e o dia inteiro numa linha, com o bilhete na hora de agora. Do outro, a ficha para entrar, separada pelo picotado do canhoto. Nenhum dado dos chamados aparece antes do login.

## Sinais (`app/programa/estilo.py`, bloco SINAIS)

| Grupo | Valores |
|---|---|
| Superfícies | `--mesa` (fundo), `--papel`, `--papel-2`, `--destaque` (canhoto e seleção), `--trilho` (menu) |
| Texto | `--texto`, `--suave`, `--alta`, `--perto`, `--certo` |
| Espaço | `--e1` 4, `--e2` 8, `--e3` 12, `--e4` 16, `--e5` 24, `--e6` 32, `--e7` 48 |
| Letra | Public Sans: título 28/34, seção 17/24, corpo 15/22, apoio 14/20, relógio 46/52 |
| Cantos | 12 na ficha e janelas, 7 a 8 em botões e campos, 4 nos bilhetes |
| Sombra | `--sombra-papel` no que está na mesa, `--sombra-alta` no que está por cima |

## Vidro

Só o trilho usa, e só quando abre por cima da tela (compacto com o mouse, ou no celular): a fila continua visível atrás. Preso aberto, fica opaco. `prefers-reduced-transparency` desliga.

## Movimento

Tudo corre **na horizontal** e para sem balançar.

| Onde | Tempo |
|---|---|
| Toque em botão | 110 ms |
| Menu | 200 ms |
| Troca de tela | 240 ms, com View Transitions entre páginas |
| Gaveta e janelas | 240 ms |
| Linhas e bilhetes | 360 ms, 40 a 60 ms entre um e outro |
| Régua, prazo e colunas | 700 ms |
| Anel do prazo | 900 ms |
| Avisos | 300 ms, pela direita |

A sequência de entrada só acontece na primeira vez que a tela aparece. Quando a fila se atualiza sozinha, nada se mexe. `prefers-reduced-motion` desliga tudo.

## Larguras

Acima de 1000: fila e ficha rolam separadas. Até 1000: a ficha sobe e o canhoto vai para o topo dela. Até 760: o trilho vira barra embaixo.
