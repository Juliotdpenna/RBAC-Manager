import pytest

from database.conexao import conectar
from database.criar_tabelas import criar_tabelas
from database.repositorio import (
    associar_permissao_role,
    associar_role_grupo,
    associar_role_usuario,
    associar_usuario_grupo,
    cadastrar_grupo,
    cadastrar_permissao,
    cadastrar_role,
    cadastrar_usuario,
    consultar_usuario_por_id,
    consultar_usuarios,
)
from models.grupo import Grupo
from models.permissao import Permissao
from models.role import Role
from models.usuario import Usuario


@pytest.fixture
def banco(tmp_path):
    caminho = tmp_path / "teste.db"
    criar_tabelas(caminho)

    conexao = conectar(caminho)

    permissao_direta = Permissao(None, "PERM_DIRETA", "descricao", True)
    permissao_inativa = Permissao(None, "PERM_INATIVA", "descricao", False)
    permissao_grupo = Permissao(None, "PERM_GRUPO", "descricao", True)
    permissao_alheia = Permissao(None, "PERM_ALHEIA", "descricao", True)

    for permissao in (
        permissao_direta,
        permissao_inativa,
        permissao_grupo,
        permissao_alheia,
    ):
        cadastrar_permissao(permissao, conexao)

    role_direta = Role(None, "ROLE_DIRETA", "descricao", True)
    role_grupo = Role(None, "ROLE_GRUPO", "descricao", True)
    role_alheia = Role(None, "ROLE_ALHEIA", "descricao", True)

    for role in (role_direta, role_grupo, role_alheia):
        cadastrar_role(role, conexao)

    associar_permissao_role(role_direta.id, permissao_direta.id, conexao)
    associar_permissao_role(role_direta.id, permissao_inativa.id, conexao)
    associar_permissao_role(role_grupo.id, permissao_grupo.id, conexao)
    associar_permissao_role(role_alheia.id, permissao_alheia.id, conexao)

    ana = Usuario(None, "Ana", "M1", "TI", "Analista", True, None)
    ana.senha_hash = "hash-ficticio"
    cadastrar_usuario(ana, conexao)

    bruno = Usuario(None, "Bruno", "M2", "RH", "Assistente", True, None)
    bruno.senha_hash = "hash-ficticio"
    cadastrar_usuario(bruno, conexao)

    associar_role_usuario(ana.id, role_direta.id, conexao)
    associar_role_usuario(bruno.id, role_alheia.id, conexao)

    grupo = Grupo(None, "GRUPO_TI", "descricao", True)
    cadastrar_grupo(grupo, conexao)
    associar_role_grupo(grupo.id, role_grupo.id, conexao)
    associar_usuario_grupo(grupo.id, ana.id, conexao)

    yield {
        "conexao": conexao,
        "ana": ana,
        "bruno": bruno,
        "permissao_direta": permissao_direta,
        "permissao_inativa": permissao_inativa,
        "permissao_grupo": permissao_grupo,
        "permissao_alheia": permissao_alheia,
    }

    conexao.close()


def resumir(usuario):
    return {
        "id": usuario.id,
        "nome": usuario.nome,
        "matricula": usuario.matricula,
        "departamento": usuario.departamento,
        "cargo": usuario.cargo,
        "status": usuario.status,
        "roles_diretas": sorted(role.id for role in usuario.roles_diretas),
        "grupos": sorted(grupo.id for grupo in usuario.grupos),
        "roles_dos_grupos": sorted(
            role.id for grupo in usuario.grupos for role in grupo.roles
        ),
        "permissoes_efetivas": sorted(
            permissao.id for permissao in usuario.permissoes_efetivas()
        ),
    }


def test_devolve_os_mesmos_dados_que_consultar_usuarios(banco):
    conexao = banco["conexao"]

    completos = consultar_usuarios(conexao=conexao)

    assert len(completos) == 2

    for completo in completos:
        direto = consultar_usuario_por_id(completo.id, conexao=conexao)

        assert resumir(direto) == resumir(completo)


def test_autorizacao_via_role_direta_e_via_grupo(banco):
    ana = consultar_usuario_por_id(banco["ana"].id, conexao=banco["conexao"])

    assert ana.pode_acessar(banco["permissao_direta"]) is True
    assert ana.pode_acessar(banco["permissao_grupo"]) is True


def test_nega_permissao_inativa_e_permissao_de_outra_role(banco):
    ana = consultar_usuario_por_id(banco["ana"].id, conexao=banco["conexao"])

    assert ana.pode_acessar(banco["permissao_inativa"]) is False
    assert ana.pode_acessar(banco["permissao_alheia"]) is False


def test_usuario_nao_enxerga_acessos_de_outro_usuario(banco):
    bruno = consultar_usuario_por_id(banco["bruno"].id, conexao=banco["conexao"])

    assert bruno.pode_acessar(banco["permissao_alheia"]) is True
    assert bruno.pode_acessar(banco["permissao_direta"]) is False
    assert bruno.pode_acessar(banco["permissao_grupo"]) is False


def test_usuario_inexistente_devolve_none(banco):
    assert consultar_usuario_por_id(9999, conexao=banco["conexao"]) is None


def test_nao_carrega_o_hash_da_senha(banco):
    ana = consultar_usuario_por_id(banco["ana"].id, conexao=banco["conexao"])

    assert not getattr(ana, "senha_hash", None)
