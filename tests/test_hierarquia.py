import pytest
from fastapi.testclient import TestClient

import utils.autenticacao as autenticacao
from api import app
from models.permissao import Permissao
from models.role import Role
from models.usuario import Usuario
from routers import usuarios as rota_usuarios
from utils.autenticacao import obter_usuario_atual

client = TestClient(app)

PERMISSOES_DO_SOLICITANTE = {"DESATIVAR_USUARIOS", "EDITAR_USUARIOS"}

CORPO_EDICAO = {
    "nome": "Novo Nome",
    "matricula": "M9",
    "departamento": "TI",
    "cargo": "Cargo",
}


@pytest.fixture
def solicitante(monkeypatch):
    usuario = Usuario(7, "Solicitante", "M7", "TI", "Cargo", True, None)

    permissoes = [
        Permissao(indice + 1, nome, "descricao", True)
        for indice, nome in enumerate(sorted(PERMISSOES_DO_SOLICITANTE))
    ]

    app.dependency_overrides[obter_usuario_atual] = lambda: usuario
    monkeypatch.setattr(autenticacao, "consultar_permissoes", lambda: permissoes)

    # O solicitante só possui as duas permissões necessárias para chegar às rotas.
    usuario.pode_acessar = lambda permissao: permissao.nome in PERMISSOES_DO_SOLICITANTE

    yield usuario

    app.dependency_overrides.clear()


def criar_alvo_privilegiado(status=True):
    role = Role(1, "ROLE_PODEROSA", "descricao", True)
    role.permissoes = [Permissao(70, "GERENCIAR_ROLES", "descricao", True)]

    alvo = Usuario(9, "Alvo", "M9", "TI", "Cargo", status, None)
    alvo.roles_diretas.append(role)

    return alvo


def criar_alvo_comum(status=True):
    return Usuario(9, "Alvo", "M9", "TI", "Cargo", status, None)


def test_nao_desativa_conta_mais_privilegiada(solicitante, monkeypatch):
    monkeypatch.setattr(
        rota_usuarios, "consultar_usuarios", lambda: [criar_alvo_privilegiado()]
    )

    resposta = client.delete("/usuarios/9")

    assert resposta.status_code == 403


def test_nao_reativa_conta_mais_privilegiada(solicitante, monkeypatch):
    monkeypatch.setattr(
        rota_usuarios,
        "consultar_usuarios",
        lambda: [criar_alvo_privilegiado(status=False)],
    )

    resposta = client.patch("/usuarios/9/reativar")

    assert resposta.status_code == 403


def test_nao_edita_conta_mais_privilegiada(solicitante, monkeypatch):
    monkeypatch.setattr(
        rota_usuarios, "consultar_usuarios", lambda: [criar_alvo_privilegiado()]
    )

    resposta = client.put("/usuarios/9", json=CORPO_EDICAO)
    
    assert resposta.status_code == 403


def test_desativa_conta_sem_permissoes_especiais(solicitante, monkeypatch):
    monkeypatch.setattr(
        rota_usuarios, "consultar_usuarios", lambda: [criar_alvo_comum()]
    )
    monkeypatch.setattr(rota_usuarios, "desativar_usuario", lambda usuario_id: None)

    resposta = client.delete("/usuarios/9")

    assert resposta.status_code == 200


def test_desativa_conta_quando_possui_as_mesmas_permissoes(
    solicitante, monkeypatch
):
    solicitante.pode_acessar = lambda permissao: True

    monkeypatch.setattr(
        rota_usuarios, "consultar_usuarios", lambda: [criar_alvo_privilegiado()]
    )
    monkeypatch.setattr(rota_usuarios, "desativar_usuario", lambda usuario_id: None)

    resposta = client.delete("/usuarios/9")

    assert resposta.status_code == 200
