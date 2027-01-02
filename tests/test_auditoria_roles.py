import pytest
from fastapi.testclient import TestClient

import regras
import utils.autenticacao as autenticacao
from api import app
from models.permissao import Permissao
from models.role import Role
from models.usuario import Usuario
from routers import roles as rota_roles
from utils.autenticacao import obter_usuario_atual

client = TestClient(app)


@pytest.fixture
def admin(monkeypatch):
    usuario = Usuario(7, "Admin", "M7", "TI", "Cargo", True, None)
    gerenciar = Permissao(1, "GERENCIAR_ROLES", "descricao", True)

    app.dependency_overrides[obter_usuario_atual] = lambda: usuario
    monkeypatch.setattr(autenticacao, "consultar_permissoes", lambda: [gerenciar])

    usuario.pode_acessar = lambda permissao: True

    yield usuario

    app.dependency_overrides.clear()


def criar_role(nome="ROLE_ANALISTA", status=True):
    return Role(5, nome, "Descricao antiga", status)


def test_criar_role_gera_evento(admin, monkeypatch, eventos_auditoria):
    def cadastrar_falso(role):
        role.id = 5

    monkeypatch.setattr(rota_roles, "cadastrar_role", cadastrar_falso)

    resposta = client.post(
        "/roles", json={"nome": "ROLE_ANALISTA", "descricao": "Analista de TI"}
    )

    assert resposta.status_code == 201

    evento = eventos_auditoria[-1]

    assert evento["acao"] == "ROLE_CRIADA"
    assert evento["ator_id"] == 7
    assert evento["alvo_tipo"] == "role"
    assert evento["alvo_id"] == 5


def test_atualizar_role_registra_so_os_nomes_dos_campos(
    admin, monkeypatch, eventos_auditoria
):
    role = criar_role()

    monkeypatch.setattr(regras, "consultar_roles", lambda: [role])
    monkeypatch.setattr(rota_roles, "consultar_roles", lambda: [role])
    monkeypatch.setattr(rota_roles, "atualizar_role", lambda role_atualizada: None)

    resposta = client.put(
        "/roles/5", json={"nome": "ROLE_ANALISTA", "descricao": "Descricao nova"}
    )

    assert resposta.status_code == 200

    evento = eventos_auditoria[-1]

    assert evento["acao"] == "ROLE_ATUALIZADA"
    assert evento["alvo_id"] == 5
    assert evento["detalhes"] == "Campos=descricao"
    assert "Descricao nova" not in str(evento)


def test_desativar_role_gera_evento(admin, monkeypatch, eventos_auditoria):
    monkeypatch.setattr(regras, "consultar_roles", lambda: [criar_role()])
    monkeypatch.setattr(rota_roles, "desativar_role", lambda role_id: None)

    resposta = client.delete("/roles/5")

    assert resposta.status_code == 200

    evento = eventos_auditoria[-1]

    assert evento["acao"] == "ROLE_DESATIVADA"
    assert evento["alvo_id"] == 5


def test_reativar_role_gera_evento(admin, monkeypatch, eventos_auditoria):
    monkeypatch.setattr(
        rota_roles, "consultar_roles", lambda: [criar_role(status=False)]
    )
    monkeypatch.setattr(rota_roles, "reativar_role", lambda role_id: None)

    resposta = client.patch("/roles/5/reativar")

    assert resposta.status_code == 200

    evento = eventos_auditoria[-1]

    assert evento["acao"] == "ROLE_REATIVADA"
    assert evento["alvo_id"] == 5


def test_associar_permissao_gera_evento_sobre_a_role(
    admin, monkeypatch, eventos_auditoria
):
    permissao = Permissao(60, "VISUALIZAR_CRM", "descricao", True)

    monkeypatch.setattr(rota_roles, "consultar_permissoes", lambda: [permissao])
    monkeypatch.setattr(
        rota_roles, "associar_permissao_role", lambda role_id, permissao_id: None
    )

    resposta = client.post("/roles/5/permissoes/60")

    assert resposta.status_code == 200

    evento = eventos_auditoria[-1]

    assert evento["acao"] == "PERMISSAO_ASSOCIADA_ROLE"
    assert evento["ator_id"] == 7
    assert evento["alvo_tipo"] == "role"
    assert evento["alvo_id"] == 5
    assert evento["detalhes"] == "Permissao_ID=60"


def test_remover_permissao_gera_evento_sobre_a_role(
    admin, monkeypatch, eventos_auditoria
):
    monkeypatch.setattr(regras, "consultar_roles", lambda: [criar_role()])
    monkeypatch.setattr(
        rota_roles, "desassociar_permissao_role", lambda role_id, permissao_id: None
    )

    resposta = client.delete("/roles/5/permissoes/60")

    assert resposta.status_code == 200

    evento = eventos_auditoria[-1]

    assert evento["acao"] == "PERMISSAO_REMOVIDA_ROLE"
    assert evento["alvo_id"] == 5
    assert evento["detalhes"] == "Permissao_ID=60"


def test_role_protegida_nao_gera_evento_de_sucesso(
    admin, monkeypatch, eventos_auditoria
):
    monkeypatch.setattr(
        regras, "consultar_roles", lambda: [criar_role(nome="ROLE_ADMINISTRADOR")]
    )

    resposta = client.delete("/roles/5")

    assert resposta.status_code == 409
    assert eventos_auditoria == []
