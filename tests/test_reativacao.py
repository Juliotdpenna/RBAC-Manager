import pytest
from fastapi.testclient import TestClient

import utils.autenticacao as autenticacao
from api import app
from models.grupo import Grupo
from models.permissao import Permissao
from models.role import Role
from models.usuario import Usuario
from routers import grupos as rota_grupos
from routers import roles as rota_roles
from utils.autenticacao import obter_usuario_atual

client = TestClient(app)

PERMISSOES_DO_GESTOR = {"GERENCIAR_ROLES", "GERENCIAR_GRUPOS"}


@pytest.fixture
def gestor(monkeypatch):
    usuario = Usuario(7, "Gestor", "M7", "TI", "Cargo", True, None)

    permissoes = [
        Permissao(indice + 1, nome, "descricao", True)
        for indice, nome in enumerate(sorted(PERMISSOES_DO_GESTOR))
    ]

    app.dependency_overrides[obter_usuario_atual] = lambda: usuario
    monkeypatch.setattr(autenticacao, "consultar_permissoes", lambda: permissoes)

    # O gestor só possui as permissões necessárias para chegar às rotas.
    usuario.pode_acessar = lambda permissao: permissao.nome in PERMISSOES_DO_GESTOR

    yield usuario

    app.dependency_overrides.clear()


def criar_role_poderosa(status=True):
    role = Role(5, "ROLE_PODEROSA", "descricao", status)
    role.permissoes = [Permissao(60, "VISUALIZAR_CRM", "descricao", True)]

    return role


def criar_grupo_com_role_poderosa():
    grupo = Grupo(3, "Grupo", "descricao", False)
    grupo.roles.append(criar_role_poderosa())

    return grupo


def test_nao_reativa_role_com_permissoes_que_nao_possui(gestor, monkeypatch):
    monkeypatch.setattr(
        rota_roles, "consultar_roles", lambda: [criar_role_poderosa(status=False)]
    )

    resposta = client.patch("/roles/5/reativar")

    assert resposta.status_code == 403


def test_reativa_role_quando_possui_as_permissoes(gestor, monkeypatch):
    gestor.pode_acessar = lambda permissao: True

    monkeypatch.setattr(
        rota_roles, "consultar_roles", lambda: [criar_role_poderosa(status=False)]
    )
    monkeypatch.setattr(rota_roles, "reativar_role", lambda role_id: None)

    resposta = client.patch("/roles/5/reativar")

    assert resposta.status_code == 200


def test_nao_reativa_grupo_com_roles_que_nao_possui(gestor, monkeypatch):
    monkeypatch.setattr(
        rota_grupos, "consultar_grupos", lambda: [criar_grupo_com_role_poderosa()]
    )

    resposta = client.patch("/grupos/3/reativar")

    assert resposta.status_code == 403


def test_reativa_grupo_quando_possui_as_permissoes(gestor, monkeypatch):
    gestor.pode_acessar = lambda permissao: True

    monkeypatch.setattr(
        rota_grupos, "consultar_grupos", lambda: [criar_grupo_com_role_poderosa()]
    )
    monkeypatch.setattr(rota_grupos, "reativar_grupo", lambda grupo_id: None)

    resposta = client.patch("/grupos/3/reativar")

    assert resposta.status_code == 200
