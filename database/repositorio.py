from database.conexao import conectar
from models.role import Role
from models.permissao import Permissao
from models.usuario import Usuario
from models.grupo import Grupo
from datetime import datetime, timezone

def cadastrar_role(role, conexao=None):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        cursor = conexao.execute(
            """
            INSERT INTO roles (nome, descricao, status)
            VALUES (?, ?, ?)
            """,
            (role.nome, role.descricao, int(role.status))
        )

        role.id = cursor.lastrowid

        if fechar_conexao:
            conexao.commit()

        print("Role cadastrada no banco com sucesso.")

    except Exception:
        if fechar_conexao:
            conexao.rollback()
        raise

    finally:
        if fechar_conexao:
            conexao.close()

def consultar_roles(conexao=None):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        registros = conexao.execute(
            """
            SELECT id, nome, descricao, status
            FROM roles
            ORDER BY id
            """
        ).fetchall()

        roles = []

        for registro in registros:
            role = Role(
                registro[0],
                registro[1],
                registro[2],
                bool(registro[3])
            )

            role.permissoes = consultar_permissoes_da_role(
                role.id,
                conexao=conexao
            )

            roles.append(role)

        return roles

    finally:
        if fechar_conexao:
            conexao.close()

def cadastrar_permissao(permissao, conexao=None):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        cursor = conexao.execute(
            """
            INSERT INTO permissoes (nome, descricao, status)
            VALUES (?, ?, ?)
            """,
            (
                permissao.nome,
                permissao.descricao,
                int(permissao.status)
            )
        )

        permissao.id = cursor.lastrowid

        if fechar_conexao:
            conexao.commit()

        print("Permissão cadastrada no banco com sucesso.")

    except Exception:
        if fechar_conexao:
            conexao.rollback()
        raise

    finally:
        if fechar_conexao:
            conexao.close()

def consultar_permissoes(conexao=None):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        registros = conexao.execute(
            """
            SELECT id, nome, descricao, status
            FROM permissoes
            ORDER BY id
            """
        ).fetchall()

        permissoes = []

        for registro in registros:
            permissao = Permissao(
                registro[0],
                registro[1],
                registro[2],
                bool(registro[3])
            )
            permissoes.append(permissao)

        return permissoes

    finally:
        if fechar_conexao:
            conexao.close()


def associar_permissao_role(role_id, permissao_id, conexao=None):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        conexao.execute(
            """
            INSERT INTO role_permissoes (role_id, permissao_id)
            VALUES (?, ?)
            """,
            (role_id, permissao_id)
        )

        if fechar_conexao:
            conexao.commit()

        print("Permissão associada à Role com sucesso.")

    except Exception:
        if fechar_conexao:
            conexao.rollback()
        raise

    finally:
        if fechar_conexao:
            conexao.close()

def consultar_permissoes_da_role(role_id, conexao=None):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        registros = conexao.execute(
            """
            SELECT p.id, p.nome, p.descricao, p.status
            FROM permissoes p
            JOIN role_permissoes rp
                ON rp.permissao_id = p.id
            WHERE rp.role_id = ?
            ORDER BY p.id
            """,
            (role_id,)
        ).fetchall()

        return [
            Permissao(
                registro[0],
                registro[1],
                registro[2],
                bool(registro[3])
            )
            for registro in registros
        ]

    finally:
        if fechar_conexao:
            conexao.close()

def cadastrar_usuario(usuario, conexao=None):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        cursor = conexao.execute(
            """
            INSERT INTO usuarios
                (nome, matricula, departamento, cargo, status, senha_hash)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                usuario.nome,
                usuario.matricula,
                usuario.departamento,
                usuario.cargo,
                int(usuario.status),
                usuario.senha_hash
            )
        )

        usuario.id = cursor.lastrowid

        for role in usuario.roles_diretas:
            conexao.execute(
                """
                INSERT INTO usuario_roles (usuario_id, role_id)
                VALUES (?, ?)
                """,
                (usuario.id, role.id)
            )

        if fechar_conexao:
            conexao.commit()

        print("Usuário cadastrado no banco com sucesso.")

    except Exception:
        if fechar_conexao:
            conexao.rollback()
        raise

    finally:
        if fechar_conexao:
            conexao.close()

def associar_role_usuario(usuario_id, role_id, conexao=None):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        conexao.execute(
            """
            INSERT INTO usuario_roles (usuario_id, role_id)
            VALUES (?, ?)
            """,
            (usuario_id, role_id)
        )

        if fechar_conexao:
            conexao.commit()

    except Exception:
        if fechar_conexao:
            conexao.rollback()
        raise

    finally:
        if fechar_conexao:
            conexao.close()

def consultar_usuarios(conexao=None):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        registros = conexao.execute(
            """
            SELECT id, nome, matricula, departamento, cargo, status, senha_hash
            FROM usuarios
            ORDER BY id
            """
        ).fetchall()

        roles = consultar_roles(conexao=conexao)
        roles_por_id = {role.id: role for role in roles}

        usuarios = []

        for registro in registros:
            usuario = Usuario(
                registro[0],
                registro[1],
                registro[2],
                registro[3],
                registro[4],
                bool(registro[5]),
                None,
                registro[6]  # senha_hash
            )

            # Carrega as Roles atribuídas diretamente
            associacoes = conexao.execute(
                """
                SELECT role_id
                FROM usuario_roles
                WHERE usuario_id = ?
                ORDER BY role_id
                """,
                (usuario.id,)
            ).fetchall()

            for associacao in associacoes:
                role = roles_por_id.get(associacao[0])

                if role is not None:
                    usuario.roles_diretas.append(role)

            # Carrega os grupos aos quais o usuário pertence
            grupos_associados = conexao.execute(
                """
                SELECT g.id, g.nome, g.descricao, g.status
                FROM grupos g
                JOIN grupo_usuarios gu ON gu.grupo_id = g.id
                WHERE gu.usuario_id = ?
                ORDER BY g.id
                """,
                (usuario.id,)
            ).fetchall()

            for registro_grupo in grupos_associados:
                grupo = Grupo(
                    registro_grupo[0],
                    registro_grupo[1],
                    registro_grupo[2],
                    bool(registro_grupo[3])
                )

                # Carrega as Roles associadas ao grupo
                roles_do_grupo = conexao.execute(
                    """
                    SELECT role_id
                    FROM grupo_roles
                    WHERE grupo_id = ?
                    ORDER BY role_id
                    """,
                    (grupo.id,)
                ).fetchall()

                for associacao in roles_do_grupo:
                    role = roles_por_id.get(associacao[0])

                    if role is not None:
                        grupo.roles.append(role)

                grupo.usuarios.append(usuario)
                usuario.grupos.append(grupo)

            usuarios.append(usuario)

        return usuarios

    finally:
        if fechar_conexao:
            conexao.close()

def cadastrar_grupo(grupo, conexao=None):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        cursor = conexao.execute(
            """
            INSERT INTO grupos (nome, descricao, status)
            VALUES (?, ?, ?)
            """,
            (grupo.nome, grupo.descricao, int(grupo.status))
        )

        grupo.id = cursor.lastrowid

        for usuario in grupo.usuarios:
            conexao.execute(
                """
                INSERT INTO grupo_usuarios (grupo_id, usuario_id)
                VALUES (?, ?)
                """,
                (grupo.id, usuario.id)
            )

        for role in grupo.roles:
            conexao.execute(
                """
                INSERT INTO grupo_roles (grupo_id, role_id)
                VALUES (?, ?)
                """,
                (grupo.id, role.id)
            )

        if fechar_conexao:
            conexao.commit()

        print("Grupo cadastrado no banco com sucesso.")

    except Exception:
        if fechar_conexao:
            conexao.rollback()
        raise

    finally:
        if fechar_conexao:
            conexao.close()

def atualizar_grupo(grupo, conexao=None):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        resultado = conexao.execute(
            """
            UPDATE grupos
            SET nome = ?,
                descricao = ?
            WHERE id = ?
            """,
            (
                grupo.nome,
                grupo.descricao,
                grupo.id
            )
        )

        if resultado.rowcount == 0:
            raise ValueError("Grupo não encontrado.")

        if fechar_conexao:
            conexao.commit()

    except Exception:
        if fechar_conexao:
            conexao.rollback()
        raise

    finally:
        if fechar_conexao:
            conexao.close()


def desativar_grupo(grupo_id, conexao=None):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        resultado = conexao.execute(
            """
            UPDATE grupos
            SET status = 0
            WHERE id = ? AND status = 1
            """,
            (grupo_id,)
        )

        if resultado.rowcount == 0:
            raise ValueError(
                "Grupo não encontrado ou já desativado."
            )

        if fechar_conexao:
            conexao.commit()

    except Exception:
        if fechar_conexao:
            conexao.rollback()
        raise

    finally:
        if fechar_conexao:
            conexao.close()


def reativar_grupo(grupo_id, conexao=None):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        resultado = conexao.execute(
            """
            UPDATE grupos
            SET status = 1
            WHERE id = ? AND status = 0
            """,
            (grupo_id,)
        )

        if resultado.rowcount == 0:
            raise ValueError(
                "Grupo não encontrado ou já ativo."
            )

        if fechar_conexao:
            conexao.commit()

    except Exception:
        if fechar_conexao:
            conexao.rollback()
        raise

    finally:
        if fechar_conexao:
            conexao.close()


def desassociar_usuario_grupo(
    grupo_id,
    usuario_id,
    conexao=None
):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        resultado = conexao.execute(
            """
            DELETE FROM grupo_usuarios
            WHERE grupo_id = ? AND usuario_id = ?
            """,
            (grupo_id, usuario_id)
        )

        if resultado.rowcount == 0:
            raise ValueError(
                "Associação entre grupo e usuário não encontrada."
            )

        if fechar_conexao:
            conexao.commit()

    except Exception:
        if fechar_conexao:
            conexao.rollback()
        raise

    finally:
        if fechar_conexao:
            conexao.close()


def desassociar_role_grupo(
    grupo_id,
    role_id,
    conexao=None
):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        resultado = conexao.execute(
            """
            DELETE FROM grupo_roles
            WHERE grupo_id = ? AND role_id = ?
            """,
            (grupo_id, role_id)
        )

        if resultado.rowcount == 0:
            raise ValueError(
                "Associação entre grupo e Role não encontrada."
            )

        if fechar_conexao:
            conexao.commit()

    except Exception:
        if fechar_conexao:
            conexao.rollback()
        raise

    finally:
        if fechar_conexao:
            conexao.close()


def consultar_grupos(conexao=None):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        registros = conexao.execute(
            """
            SELECT id, nome, descricao, status
            FROM grupos
            ORDER BY id
            """
        ).fetchall()

        usuarios_por_id = {
            usuario.id: usuario
            for usuario in consultar_usuarios(conexao=conexao)
        }

        roles_por_id = {
            role.id: role
            for role in consultar_roles(conexao=conexao)
        }

        grupos = []

        for registro in registros:
            grupo = Grupo(
                registro[0],
                registro[1],
                registro[2],
                bool(registro[3])
            )

            usuarios_associados = conexao.execute(
                """
                SELECT usuario_id
                FROM grupo_usuarios
                WHERE grupo_id = ?
                ORDER BY usuario_id
                """,
                (grupo.id,)
            ).fetchall()

            for associacao in usuarios_associados:
                usuario = usuarios_por_id.get(associacao[0])

                if usuario is not None:
                    grupo.usuarios.append(usuario)

                    usuario.grupos = [
                        g for g in usuario.grupos
                        if g.id != grupo.id
                    ]

                    usuario.grupos.append(grupo)

            roles_associadas = conexao.execute(
                """
                SELECT role_id
                FROM grupo_roles
                WHERE grupo_id = ?
                ORDER BY role_id
                """,
                (grupo.id,)
            ).fetchall()

            for associacao in roles_associadas:
                role = roles_por_id.get(associacao[0])

                if role is not None:
                    grupo.roles.append(role)

            grupos.append(grupo)

        return grupos

    finally:
        if fechar_conexao:
            conexao.close()


def consultar_grupos_do_usuario(usuario_id, conexao=None):
    grupos = consultar_grupos(conexao=conexao)

    return [
        grupo
        for grupo in grupos
        if any(usuario.id == usuario_id for usuario in grupo.usuarios)
    ]


def atualizar_usuario(usuario, conexao=None):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        resultado = conexao.execute(
            """
            UPDATE usuarios
            SET nome = ?,
                matricula = ?,
                departamento = ?,
                cargo = ?,
                status = ?
            WHERE id = ?
            """,
            (
                usuario.nome,
                usuario.matricula,
                usuario.departamento,
                usuario.cargo,
                int(usuario.status),
                usuario.id,
            )
        )

        if resultado.rowcount == 0:
            raise ValueError("Usuário não encontrado.")

        if fechar_conexao:
            conexao.commit()

    except Exception:
        if fechar_conexao:
            conexao.rollback()
        raise

    finally:
        if fechar_conexao:
            conexao.close()

def desativar_usuario(usuario_id, conexao=None):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        resultado = conexao.execute(
            """
            UPDATE usuarios
            SET status = 0
            WHERE id = ? AND status = 1
            """,
            (usuario_id,)
        )

        if resultado.rowcount == 0:
            raise ValueError(
                "Usuário não encontrado ou já desativado."
            )

        if fechar_conexao:
            conexao.commit()

    except Exception:
        if fechar_conexao:
            conexao.rollback()
        raise

    finally:
        if fechar_conexao:
            conexao.close()

def reativar_usuario(usuario_id, conexao=None):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        resultado = conexao.execute(
            """
            UPDATE usuarios
            SET status = 1
            WHERE id = ? AND status = 0
            """,
            (usuario_id,)
        )

        if resultado.rowcount == 0:
            raise ValueError(
                "Usuário não encontrado ou já ativo."
            )

        if fechar_conexao:
            conexao.commit()

    except Exception:
        if fechar_conexao:
            conexao.rollback()
        raise

    finally:
        if fechar_conexao:
            conexao.close()

def desativar_permissao(permissao_id, conexao=None):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        resultado = conexao.execute(
            """
            UPDATE permissoes
            SET status = 0
            WHERE id = ? AND status = 1
            """,
            (permissao_id,)
        )

        if resultado.rowcount == 0:
            raise ValueError(
                "Permissão não encontrada ou já desativada."
            )

        if fechar_conexao:
            conexao.commit()

    except Exception:
        if fechar_conexao:
            conexao.rollback()
        raise

    finally:
        if fechar_conexao:
            conexao.close()

def associar_usuario_grupo(grupo_id, usuario_id, conexao=None):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        conexao.execute(
            """
            INSERT INTO grupo_usuarios (grupo_id, usuario_id)
            VALUES (?, ?)
            """,
            (grupo_id, usuario_id)
        )

        if fechar_conexao:
            conexao.commit()

    except Exception:
        if fechar_conexao:
            conexao.rollback()
        raise

    finally:
        if fechar_conexao:
            conexao.close()


def associar_role_grupo(grupo_id, role_id, conexao=None):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        conexao.execute(
            """
            INSERT INTO grupo_roles (grupo_id, role_id)
            VALUES (?, ?)
            """,
            (grupo_id, role_id)
        )

        if fechar_conexao:
            conexao.commit()

    except Exception:
        if fechar_conexao:
            conexao.rollback()
        raise

    finally:
        if fechar_conexao:
            conexao.close()

def consultar_usuario_login(matricula, conexao=None):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        registro = conexao.execute(
            """
            SELECT id, matricula, status, senha_hash
            FROM usuarios
            WHERE matricula = ?
            """,
            (matricula,)
        ).fetchone()

        return registro

    finally:
        if fechar_conexao:
            conexao.close()


def atualizar_role(role, conexao=None):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        resultado = conexao.execute(
            """
            UPDATE roles
            SET nome = ?,
                descricao = ?
            WHERE id = ?
            """,
            (
                role.nome,
                role.descricao,
                role.id
            )
        )

        if resultado.rowcount == 0:
            raise ValueError("Role não encontrada.")

        if fechar_conexao:
            conexao.commit()

    except Exception:
        if fechar_conexao:
            conexao.rollback()
        raise

    finally:
        if fechar_conexao:
            conexao.close()


def desativar_role(role_id, conexao=None):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        resultado = conexao.execute(
            """
            UPDATE roles
            SET status = 0
            WHERE id = ? AND status = 1
            """,
            (role_id,)
        )

        if resultado.rowcount == 0:
            raise ValueError(
                "Role não encontrada ou já desativada."
            )

        if fechar_conexao:
            conexao.commit()

    except Exception:
        if fechar_conexao:
            conexao.rollback()
        raise

    finally:
        if fechar_conexao:
            conexao.close()


def reativar_role(role_id, conexao=None):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        resultado = conexao.execute(
            """
            UPDATE roles
            SET status = 1
            WHERE id = ? AND status = 0
            """,
            (role_id,)
        )

        if resultado.rowcount == 0:
            raise ValueError(
                "Role não encontrada ou já ativa."
            )

        if fechar_conexao:
            conexao.commit()

    except Exception:
        if fechar_conexao:
            conexao.rollback()
        raise

    finally:
        if fechar_conexao:
            conexao.close()


def desassociar_permissao_role(
    role_id,
    permissao_id,
    conexao=None
):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        resultado = conexao.execute(
            """
            DELETE FROM role_permissoes
            WHERE role_id = ? AND permissao_id = ?
            """,
            (role_id, permissao_id)
        )

        if resultado.rowcount == 0:
            raise ValueError(
                "Associação entre Role e permissão não encontrada."
            )

        if fechar_conexao:
            conexao.commit()

    except Exception:
        if fechar_conexao:
            conexao.rollback()
        raise

    finally:
        if fechar_conexao:
            conexao.close()


def atualizar_permissao(permissao, conexao=None):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        resultado = conexao.execute(
            """
            UPDATE permissoes
            SET nome = ?,
                descricao = ?
            WHERE id = ?
            """,
            (
                permissao.nome,
                permissao.descricao,
                permissao.id,
            )
        )

        if resultado.rowcount == 0:
            raise ValueError("Permissão não encontrada.")

        if fechar_conexao:
            conexao.commit()

    except Exception:
        if fechar_conexao:
            conexao.rollback()
        raise

    finally:
        if fechar_conexao:
            conexao.close()


def reativar_permissao(permissao_id, conexao=None):
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        resultado = conexao.execute(
            """
            UPDATE permissoes
            SET status = 1
            WHERE id = ? AND status = 0
            """,
            (permissao_id,)
        )

        if resultado.rowcount == 0:
            raise ValueError(
                "Permissão não encontrada ou já ativa."
            )

        if fechar_conexao:
            conexao.commit()

    except Exception:
        if fechar_conexao:
            conexao.rollback()
        raise

    finally:
        if fechar_conexao:
            conexao.close()


def consultar_usuario_por_id(usuario_id, conexao=None):
    """Carrega um único usuário com Roles diretas, grupos e permissões.

    Faz um número fixo de consultas (5), qualquer que seja o tamanho do
    banco, e não lê o hash da senha.
    """
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        registro = conexao.execute(
            """
            SELECT id, nome, matricula, departamento, cargo, status
            FROM usuarios
            WHERE id = ?
            """,
            (usuario_id,)
        ).fetchone()

        if registro is None:
            return None

        usuario = Usuario(
            registro[0],
            registro[1],
            registro[2],
            registro[3],
            registro[4],
            bool(registro[5]),
            None
        )

        # Permissões de todas as Roles do usuário (diretas e via grupos)
        registros_permissoes = conexao.execute(
            """
            SELECT rp.role_id, p.id, p.nome, p.descricao, p.status
            FROM role_permissoes rp
            JOIN permissoes p ON p.id = rp.permissao_id
            WHERE rp.role_id IN (
                SELECT role_id
                FROM usuario_roles
                WHERE usuario_id = ?
                UNION
                SELECT gr.role_id
                FROM grupo_roles gr
                JOIN grupo_usuarios gu ON gu.grupo_id = gr.grupo_id
                WHERE gu.usuario_id = ?
            )
            ORDER BY rp.role_id, p.id
            """,
            (usuario_id, usuario_id)
        ).fetchall()

        permissoes_por_role = {}

        for registro_permissao in registros_permissoes:
            permissoes_por_role.setdefault(registro_permissao[0], []).append(
                Permissao(
                    registro_permissao[1],
                    registro_permissao[2],
                    registro_permissao[3],
                    bool(registro_permissao[4])
                )
            )

        roles_por_id = {}

        def montar_role(registro_role):
            role = roles_por_id.get(registro_role[0])

            if role is None:
                role = Role(
                    registro_role[0],
                    registro_role[1],
                    registro_role[2],
                    bool(registro_role[3])
                )
                role.permissoes = permissoes_por_role.get(role.id, [])
                roles_por_id[role.id] = role

            return role

        # Roles atribuídas diretamente
        roles_diretas = conexao.execute(
            """
            SELECT r.id, r.nome, r.descricao, r.status
            FROM roles r
            JOIN usuario_roles ur ON ur.role_id = r.id
            WHERE ur.usuario_id = ?
            ORDER BY r.id
            """,
            (usuario_id,)
        ).fetchall()

        for registro_role in roles_diretas:
            usuario.roles_diretas.append(montar_role(registro_role))

        # Grupos do usuário
        registros_grupos = conexao.execute(
            """
            SELECT g.id, g.nome, g.descricao, g.status
            FROM grupos g
            JOIN grupo_usuarios gu ON gu.grupo_id = g.id
            WHERE gu.usuario_id = ?
            ORDER BY g.id
            """,
            (usuario_id,)
        ).fetchall()

        grupos_por_id = {}

        for registro_grupo in registros_grupos:
            grupo = Grupo(
                registro_grupo[0],
                registro_grupo[1],
                registro_grupo[2],
                bool(registro_grupo[3])
            )
            grupo.usuarios.append(usuario)
            usuario.grupos.append(grupo)
            grupos_por_id[grupo.id] = grupo

        # Roles de cada grupo do usuário
        roles_dos_grupos = conexao.execute(
            """
            SELECT gr.grupo_id, r.id, r.nome, r.descricao, r.status
            FROM grupo_roles gr
            JOIN roles r ON r.id = gr.role_id
            JOIN grupo_usuarios gu ON gu.grupo_id = gr.grupo_id
            WHERE gu.usuario_id = ?
            ORDER BY gr.grupo_id, r.id
            """,
            (usuario_id,)
        ).fetchall()

        for registro_role_grupo in roles_dos_grupos:
            grupo = grupos_por_id[registro_role_grupo[0]]
            grupo.roles.append(montar_role(registro_role_grupo[1:]))

        return usuario

    finally:
        if fechar_conexao:
            conexao.close()


def registrar_auditoria(
    acao,
    ator_id=None,
    alvo_tipo=None,
    alvo_id=None,
    resultado="SUCESSO",
    ip=None,
    detalhes=None,
    conexao=None,
):
    """Insere um evento na trilha de auditoria (tabela só de inserção)."""
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        conexao.execute(
            """
            INSERT INTO auditoria (
                data_hora, ator_id, acao, alvo_tipo,
                alvo_id, resultado, ip, detalhes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                ator_id,
                acao,
                alvo_tipo,
                alvo_id,
                resultado,
                ip,
                detalhes,
            )
        )

        if fechar_conexao:
            conexao.commit()

    except Exception:
        if fechar_conexao:
            conexao.rollback()
        raise

    finally:
        if fechar_conexao:
            conexao.close()


def consultar_auditoria(limite=100, conexao=None):
    """Devolve os eventos mais recentes primeiro, como lista de dicionários."""
    fechar_conexao = conexao is None

    if fechar_conexao:
        conexao = conectar()

    try:
        registros = conexao.execute(
            """
            SELECT id, data_hora, ator_id, acao, alvo_tipo,
                   alvo_id, resultado, ip, detalhes
            FROM auditoria
            ORDER BY id DESC
            LIMIT ?
            """,
            (limite,)
        ).fetchall()

        colunas = (
            "id", "data_hora", "ator_id", "acao", "alvo_tipo",
            "alvo_id", "resultado", "ip", "detalhes",
        )

        return [dict(zip(colunas, registro)) for registro in registros]

    finally:
        if fechar_conexao:
            conexao.close()
