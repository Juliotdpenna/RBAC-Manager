import sqlite3

import pytest

import utils.auditoria as auditoria
from database.conexao import conectar
from database.criar_tabelas import criar_tabelas
from database.repositorio import consultar_auditoria, registrar_auditoria


@pytest.fixture
def conexao(tmp_path):
    caminho = tmp_path / "teste.db"
    criar_tabelas(caminho)

    conexao = conectar(caminho)

    yield conexao

    conexao.close()


def test_registra_e_consulta_um_evento(conexao):
    registrar_auditoria(
        acao="USUARIO_CRIADO",
        ator_id=1,
        alvo_tipo="usuario",
        alvo_id=9,
        ip="127.0.0.1",
        detalhes="cadastro de teste",
        conexao=conexao,
    )

    eventos = consultar_auditoria(conexao=conexao)

    assert len(eventos) == 1
    assert eventos[0]["acao"] == "USUARIO_CRIADO"
    assert eventos[0]["ator_id"] == 1
    assert eventos[0]["alvo_tipo"] == "usuario"
    assert eventos[0]["alvo_id"] == 9
    assert eventos[0]["resultado"] == "SUCESSO"
    assert eventos[0]["ip"] == "127.0.0.1"
    assert eventos[0]["data_hora"]


def test_consulta_traz_os_eventos_mais_recentes_primeiro(conexao):
    registrar_auditoria("PRIMEIRO", conexao=conexao)
    registrar_auditoria("SEGUNDO", conexao=conexao)

    eventos = consultar_auditoria(conexao=conexao)

    assert [evento["acao"] for evento in eventos] == ["SEGUNDO", "PRIMEIRO"]


def test_nao_permite_alterar_um_evento(conexao):
    registrar_auditoria("LOGIN_SUCESSO", ator_id=1, conexao=conexao)

    with pytest.raises(sqlite3.DatabaseError):
        conexao.execute("UPDATE auditoria SET acao = 'ADULTERADO'")


def test_nao_permite_apagar_um_evento(conexao):
    registrar_auditoria("LOGIN_SUCESSO", ator_id=1, conexao=conexao)

    with pytest.raises(sqlite3.DatabaseError):
        conexao.execute("DELETE FROM auditoria")


def test_rejeita_resultado_invalido(conexao):
    with pytest.raises(sqlite3.IntegrityError):
        registrar_auditoria("LOGIN_SUCESSO", resultado="TALVEZ", conexao=conexao)


def test_registrar_evento_grava_com_o_ip_da_requisicao(monkeypatch):
    gravados = []

    monkeypatch.setattr(
        auditoria, "registrar_auditoria", lambda **dados: gravados.append(dados)
    )

    marcador = auditoria.ip_da_requisicao.set("10.0.0.5")

    try:
        auditoria.registrar_evento(
            "ROLE_CRIADA", ator_id=2, alvo_tipo="role", alvo_id=4
        )
    finally:
        auditoria.ip_da_requisicao.reset(marcador)

    assert gravados[0]["acao"] == "ROLE_CRIADA"
    assert gravados[0]["ip"] == "10.0.0.5"
    assert gravados[0]["resultado"] == "SUCESSO"


def test_registrar_evento_limpa_quebras_de_linha_nos_detalhes(monkeypatch):
    gravados = []

    monkeypatch.setattr(
        auditoria, "registrar_auditoria", lambda **dados: gravados.append(dados)
    )

    auditoria.registrar_evento("LOGIN_FALHA", detalhes="linha1\nlinha2")

    assert "\n" not in gravados[0]["detalhes"]


def test_falha_na_auditoria_nao_interrompe_a_operacao(monkeypatch, caplog):
    def falhar(**dados):
        raise RuntimeError("banco indisponível")

    monkeypatch.setattr(auditoria, "registrar_auditoria", falhar)

    with caplog.at_level("ERROR", logger="rbac.autenticacao"):
        auditoria.registrar_evento("USUARIO_CRIADO", ator_id=1)

    assert "AUDITORIA_FALHA" in caplog.text
