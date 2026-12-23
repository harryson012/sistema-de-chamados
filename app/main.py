"""API do sistema de chamados.

Rodar:  uvicorn app.main:app --reload
Tela do sistema:     http://127.0.0.1:8000/
Documentação da API: http://127.0.0.1:8000/docs
"""

from enum import Enum

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field

from . import __version__, acesso, banco, interface, relatorio
from .maquinas import LoteDeMaquinas
from .programa import servidor

app = FastAPI(
    title="Sistema de Chamados",
    description="Abrir, atender e fechar chamados de suporte de TI.",
    version=__version__,
)


class Prioridade(str, Enum):
    baixa = "baixa"
    media = "media"
    alta = "alta"


class Status(str, Enum):
    aberto = "aberto"
    em_atendimento = "em_atendimento"
    fechado = "fechado"


class NovoChamado(BaseModel):
    titulo: str = Field(min_length=3, max_length=120, examples=["Impressora não imprime"])
    descricao: str = Field(min_length=3, examples=["A impressora do 2º andar mostra erro de papel."])
    solicitante: str = Field(min_length=2, examples=["Maria, Financeiro"])
    prioridade: Prioridade = Prioridade.media
    maquina: str | None = Field(default=None, description="Código de identidade de uma máquina cadastrada")
    categoria: str | None = Field(default=None, description="Vazia, é escolhida pelo título e pela descrição")


class Atendimento(BaseModel):
    tecnico: str = Field(min_length=2, examples=["Harry"])


class Fechamento(BaseModel):
    solucao: str = Field(min_length=3, examples=["Papel atolado removido e bandeja ajustada."])


_conexao = None


def conexao():
    """Abre o banco uma vez e reaproveita. Os testes trocam isso por um banco temporário."""
    global _conexao
    if _conexao is None:
        _conexao = banco.conectar()
    return _conexao


# Confere a conta de quem pede. Pela rede, só com a opção ligada em Ajustes.
app.add_middleware(servidor.Porteiro, conexao=conexao)


def _chamado_ou_404(con, chamado_id):
    chamado = banco.buscar(con, chamado_id)
    if chamado is None:
        raise HTTPException(status_code=404, detail="Chamado não encontrado")
    return chamado


@app.post("/chamados", status_code=201)
def abrir_chamado(novo: NovoChamado, con=Depends(conexao)):
    if novo.maquina and not banco.buscar_maquina(con, novo.maquina):
        raise HTTPException(status_code=404, detail="Máquina não encontrada")
    return banco.criar(con, novo.titulo, novo.descricao, novo.solicitante, novo.prioridade.value, novo.maquina, categoria=novo.categoria)


@app.get("/chamados")
def listar_chamados(status: Status | None = None, con=Depends(conexao)):
    return banco.listar(con, status.value if status else None)


@app.get("/chamados/{chamado_id}")
def ver_chamado(chamado_id: int, con=Depends(conexao)):
    return _chamado_ou_404(con, chamado_id)


@app.post("/chamados/{chamado_id}/atender")
def atender_chamado(chamado_id: int, dados: Atendimento, con=Depends(conexao)):
    chamado = _chamado_ou_404(con, chamado_id)
    if chamado["status"] != "aberto":
        raise HTTPException(status_code=409, detail="Só dá para atender chamado aberto")
    return banco.atender(con, chamado_id, dados.tecnico)


@app.post("/chamados/{chamado_id}/fechar")
def fechar_chamado(chamado_id: int, dados: Fechamento, con=Depends(conexao)):
    chamado = _chamado_ou_404(con, chamado_id)
    if chamado["status"] == "fechado":
        raise HTTPException(status_code=409, detail="Chamado já está fechado")
    return banco.fechar(con, chamado_id, dados.solucao)


@app.put("/maquinas")
def receber_maquinas(lote: LoteDeMaquinas, con=Depends(conexao)):
    """Recebe as máquinas do inventário. Enviar de novo atualiza, não duplica."""
    banco.salvar_maquinas(con, [m.model_dump() for m in lote.maquinas])
    return {"recebidas": len(lote.maquinas), "total": len(banco.listar_maquinas(con))}


@app.get("/maquinas")
def listar_maquinas(con=Depends(conexao)):
    return banco.listar_maquinas(con)


@app.get("/relatorio")
def ver_relatorio(con=Depends(conexao)):
    return relatorio.gerar(banco.listar(con))


# A tela web usa a mesma conexão (e os testes conseguem trocá-la do mesmo jeito).
app.include_router(interface.criar_rotas(conexao))
app.include_router(acesso.criar_rotas(conexao))
app.include_router(servidor.criar_rotas(conexao))
