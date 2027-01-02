import pytest
from fastapi.testclient import TestClient

import utils.autenticacao as autenticacao
from api import app
from models.permissao import Permissao
from models.usuario import Usuario
from routers import permissoes as rota_permissoes
from utils.autenticacao import obter_usuario_atual

client = TestClient(app)


@pytest.fixture
def admin(monkeypatch):
    usuario = Usuario(7, "Admin", "M7", "TI", "Cargo", True, None)
    gerenciar = Permissao(1, "GERENCIAR_PERMISSOES", "descricao", True)

    app.dependency_overrides[obter_usuario_atual] = lambda: usuario
    monkeypatch.setattr(autenticacao, "consultar_permissoes", lambda: [gerenciar])

    usuario.pode_acessar = lambda permissao: True

    yield usuario

    app.dependency_overrides.clear()


def criar_permissao_existente(status=True):
    return Permissao(50, "VISUALIZAR_CRM", "Descricao antiga", status)


def test_criar_permissao_gera_evento(admin, monkeypatch, eventos_auditoria):
    def cadastrar_falso(permissao):
        permissao.id = 50

    monkeypatch.setattr(rota_permissoes, "cadastrar_permissao", cadastrar_falso)

    resposta = client.post(
        "/permissoes",
        json={"nome": "VISUALIZAR_CRM", "descricao": "Consulta o CRM", "status": True},
    )

    assert resposta.status_code == 201

    evento = eventos_auditoria[-1]

    assert evento["acao"] == "PERMISSAO_CRIADA"
    assert evento["ator_id"] == 7
    assert evento["alvo_tipo"] == "permissao"
    assert evento["alvo_id"] == 50


def test_atualizar_permissao_registra_so_os_nomes_dos_campos(
    admin, monkeypatch, eventos_auditoria
):
    monkeypatch.setattr(
        rota_permissoes, "consultar_permissoes", lambda: [criar_permissao_existente()]
    )
    monkeypatch.setattr(rota_permissoes, "atualizar_permissao", lambda permissao: None)

    resposta = client.put(
        "/permissoes/50",
        json={"nome": "VISUALIZAR_CRM", "descricao": "Descricao nova"},
    )

    assert resposta.status_code == 200

    evento = eventos_auditoria[-1]

    assert evento["acao"] == "PERMISSAO_ATUALIZADA"
    assert evento["alvo_id"] == 50
    assert evento["detalhes"] == "Campos=descricao"
    assert "Descricao nova" not in str(evento)


def test_desativar_permissao_gera_evento(admin, monkeypatch, eventos_auditoria):
    monkeypatch.setattr(
        rota_permissoes, "consultar_permissoes", lambda: [criar_permissao_existente()]
    )
    monkeypatch.setattr(rota_permissoes, "desativar_permissao", lambda permissao_id: None)

    resposta = client.delete("/permissoes/50")

    assert resposta.status_code == 200

    evento = eventos_auditoria[-1]

    assert evento["acao"] == "PERMISSAO_DESATIVADA"
    assert evento["alvo_id"] == 50


def test_reativar_permissao_gera_evento(admin, monkeypatch, eventos_auditoria):
    monkeypatch.setattr(rota_permissoes, "reativar_permissao", lambda permissao_id: None)

    resposta = client.patch("/permissoes/50/reativar")

    assert resposta.status_code == 200

    evento = eventos_auditoria[-1]

    assert evento["acao"] == "PERMISSAO_REATIVADA"
    assert evento["alvo_id"] == 50


def test_permissao_protegida_nao_gera_evento_de_sucesso(
    admin, monkeypatch, eventos_auditoria
):
    protegida = Permissao(99, "GERENCIAR_PERMISSOES", "descricao", True)

    monkeypatch.setattr(rota_permissoes, "consultar_permissoes", lambda: [protegida])

    resposta = client.delete("/permissoes/99")

    assert resposta.status_code == 409
    assert eventos_auditoria == []
