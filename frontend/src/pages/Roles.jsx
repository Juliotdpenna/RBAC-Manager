import { Fragment, useEffect, useState } from 'react'
import { fazerRequisicao } from '../services/api'
import './Roles.css'
import BarraLateral from '../components/BarraLateral'
import ListaAssociacao from '../components/ListaAssociacao'

function Roles({ usuario, onLogout, onNavigate }) {
  const [roles, setRoles] = useState([])
  const [busca, setBusca] = useState('')
  const [filtroStatus, setFiltroStatus] = useState('todas')
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState('')
  const [mostrarFormulario, setMostrarFormulario] = useState(false)
  const [salvando, setSalvando] = useState(false)
  const [roleEmAlteracao, setRoleEmAlteracao] = useState(null)
  const [mensagemSucesso, setMensagemSucesso] = useState('')
  const [roleEditando, setRoleEditando] = useState(null)

  const [roleSelecionada, setRoleSelecionada] = useState(null)
  const [permissoesRole, setPermissoesRole] = useState([])
  const [permissoesDisponiveis, setPermissoesDisponiveis] = useState([])
  const [carregandoPermissoes, setCarregandoPermissoes] = useState(false)
  const [permissaoEmAlteracao, setPermissaoEmAlteracao] = useState(null)

  const [formulario, setFormulario] = useState({
    nome: '',
    descricao: '',
  })

  async function atualizarTabela() {
    const dados = await fazerRequisicao('/roles')
    setRoles(dados)
  }

  async function carregarPermissoes(role) {
    setRoleSelecionada(role)
    setCarregandoPermissoes(true)
    setErro('')
    setMensagemSucesso('')

    try {
      const [associadas, disponiveis] = await Promise.all([
        fazerRequisicao(`/roles/${role.id}/permissoes`),
        fazerRequisicao('/permissoes'),
      ])

      setPermissoesRole(associadas)
      setPermissoesDisponiveis(disponiveis)
    } catch (erroAPI) {
      setErro(erroAPI.message)
    } finally {
      setCarregandoPermissoes(false)
    }
  }

  function fecharPainel() {
    setRoleSelecionada(null)
    setPermissoesRole([])
    setErro('')
  }

  // Abre o painel da Role; se ele já estiver aberto, fecha
  function alternarPainel(role) {
    if (roleSelecionada?.id === role.id) {
      fecharPainel()
      return
    }

    carregarPermissoes(role)
  }

  useEffect(() => {
    let componenteAtivo = true

    async function carregarRoles() {
      try {
        const dados = await fazerRequisicao('/roles')

        if (componenteAtivo) {
          setRoles(dados)
        }
      } catch (erroAPI) {
        if (componenteAtivo) {
          setErro(erroAPI.message)
        }
      } finally {
        if (componenteAtivo) {
          setCarregando(false)
        }
      }
    }

    carregarRoles()

    return () => {
      componenteAtivo = false
    }
  }, [])

  function handleFormulario(evento) {
    const { name, value } = evento.target

    setFormulario((estadoAnterior) => ({
      ...estadoAnterior,
      [name]: value,
    }))
  }

  function abrirFormulario() {
    setRoleEditando(null)
    setFormulario({ nome: '', descricao: '' })
    setErro('')
    setMensagemSucesso('')
    setMostrarFormulario(true)
    setRoleSelecionada(null)
  }

  function abrirEdicao(role) {
    setRoleEditando(role)
    setFormulario({
      nome: role.nome,
      descricao: role.descricao,
    })
    setErro('')
    setMensagemSucesso('')
    setMostrarFormulario(true)
    setRoleSelecionada(null)
  }

  function cancelarFormulario() {
    setMostrarFormulario(false)
    setRoleEditando(null)
    setFormulario({ nome: '', descricao: '' })
    setErro('')
  }

  async function salvarRole(evento) {
    evento.preventDefault()

    const nome = formulario.nome.trim()
    const descricao = formulario.descricao.trim()

    if (!nome || !descricao) {
      setErro('Preencha todos os campos antes de continuar.')
      return
    }

    setSalvando(true)
    setErro('')
    setMensagemSucesso('')

    const estavaEditando = Boolean(roleEditando)

    try {
      if (estavaEditando) {
        await fazerRequisicao(`/roles/${roleEditando.id}`, {
          method: 'PUT',
          body: JSON.stringify({ nome, descricao }),
        })
      } else {
        await fazerRequisicao('/roles', {
          method: 'POST',
          body: JSON.stringify({ nome, descricao }),
        })
      }

      setMostrarFormulario(false)
      setRoleEditando(null)
      setFormulario({ nome: '', descricao: '' })
      setMensagemSucesso(
        estavaEditando
          ? 'Role atualizada com sucesso!'
          : 'Role cadastrada com sucesso!'
      )

      try {
        await atualizarTabela()
      } catch {
        setErro('Operação realizada, mas não foi possível atualizar a tabela. Recarregue a página.')
      }
    } catch (erroAPI) {
      setErro(erroAPI.message)
    } finally {
      setSalvando(false)
    }
  }

  async function alterarStatusRole(role) {
    const acao = role.status ? 'desativar' : 'reativar'

    if (
      role.status &&
      !window.confirm(
        `Deseja realmente desativar a Role "${role.nome}"?`
      )
    ) {
      return
    }

    setRoleEmAlteracao(role.id)
    setErro('')
    setMensagemSucesso('')

    try {
      if (role.status) {
        await fazerRequisicao(`/roles/${role.id}`, {
          method: 'DELETE',
        })
      } else {
        await fazerRequisicao(`/roles/${role.id}/reativar`, {
          method: 'PATCH',
        })
      }

      setMensagemSucesso(`Role "${role.nome}" ${acao} com sucesso!`)

      if (roleSelecionada?.id === role.id && role.status) {
        fecharPainel()
      }

      await atualizarTabela()
    } catch (erroAPI) {
      setErro(erroAPI.message)
    } finally {
      setRoleEmAlteracao(null)
    }
  }

  async function alterarAssociacaoPermissao(permissao) {
    const jaAssociada = permissoesRole.some(
      (item) => item.id === permissao.id
    )

    setPermissaoEmAlteracao(permissao.id)
    setErro('')
    setMensagemSucesso('')

    try {
      if (jaAssociada) {
        await fazerRequisicao(
          `/roles/${roleSelecionada.id}/permissoes/${permissao.id}`,
          { method: 'DELETE' }
        )
      } else {
        await fazerRequisicao(
          `/roles/${roleSelecionada.id}/permissoes/${permissao.id}`,
          { method: 'POST' }
        )
      }

      await carregarPermissoes(roleSelecionada)

      setMensagemSucesso(
        jaAssociada
          ? `Permissão "${permissao.nome}" removida da Role.`
          : `Permissão "${permissao.nome}" associada à Role.`
      )

      await atualizarTabela()
    } catch (erroAPI) {
      setErro(erroAPI.message)
    } finally {
      setPermissaoEmAlteracao(null)
    }
  }

  const rolesFiltradas = roles.filter((role) => {
    const correspondeBusca = role.nome
      .toLowerCase()
      .includes(busca.toLowerCase())

    const correspondeStatus =
      filtroStatus === 'todas' ||
      (filtroStatus === 'ativas' && role.status) ||
      (filtroStatus === 'inativas' && !role.status)

    return correspondeBusca && correspondeStatus
  })

  const permissoesParaAdicionar = permissoesDisponiveis.filter(
    (permissao) =>
      permissao.status &&
      !permissoesRole.some((associada) => associada.id === permissao.id)
  )

  return (
    <div className="dashboard-container">
      <BarraLateral
        usuario={usuario}
        paginaAtual="roles"
        onNavigate={onNavigate}
        onLogout={onLogout}
      />

      <main className="dashboard-content">
        <header className="dashboard-header">
          <div>
            <span className="page-overline">CONTROLE DE ACESSO</span>
            <h2>Roles</h2>
          </div>

          <div className="user-identification">
            <div className="user-avatar">
              {usuario.nome.charAt(0).toUpperCase()}
            </div>
            <span>{usuario.nome}</span>
          </div>
        </header>

        <section className="users-section">
          <div className="users-heading">
            <div>
              <h3>Gerenciamento de Roles</h3>
              <p>Consulte e gerencie as funções cadastradas na plataforma.</p>
            </div>

            <div className="users-heading-actions">
              <span className="users-total">
                {roles.length} Roles cadastradas
              </span>

              <button
                className="new-user-button"
                type="button"
                onClick={abrirFormulario}
              >
                + Nova Role
              </button>
            </div>
          </div>

          {mostrarFormulario && (
            <form className="user-form" onSubmit={salvarRole}>
              <h3>{roleEditando ? 'Editar Role' : 'Cadastro de Role'}</h3>

              <p>
                {roleEditando
                  ? 'Altere o nome ou a descrição desta Role.'
                  : 'Informe os dados da nova função de acesso.'}
              </p>

              <div className="user-form-grid">
                <label>
                  Nome da Role
                  <input
                    type="text"
                    name="nome"
                    value={formulario.nome}
                    onChange={handleFormulario}
                    placeholder="Ex.: ROLE_ANALISTA_TI"
                    maxLength={100}
                    required
                  />
                </label>

                <label>
                  Descrição
                  <input
                    type="text"
                    name="descricao"
                    value={formulario.descricao}
                    onChange={handleFormulario}
                    placeholder="Descreva a finalidade desta Role"
                    maxLength={255}
                    required
                  />
                </label>
              </div>

              {!roleEditando && (
                <p className="user-form-hint">
                  A nova Role será cadastrada com status ativo.
                </p>
              )}

              {erro && <div className="users-error">{erro}</div>}

              <div className="user-form-actions">
                <button
                  className="cancel-user-button"
                  type="button"
                  onClick={cancelarFormulario}
                  disabled={salvando}
                >
                  Cancelar
                </button>

                <button
                  className="save-user-button"
                  type="submit"
                  disabled={salvando}
                >
                  {salvando
                    ? 'Salvando...'
                    : roleEditando
                      ? 'Salvar alterações'
                      : 'Cadastrar Role'}
                </button>
              </div>
            </form>
          )}

          {mensagemSucesso && (
            <div className="users-success">{mensagemSucesso}</div>
          )}

          {erro && !mostrarFormulario && (
            <div className="users-error">{erro}</div>
          )}

          <div className="users-filters">
            <input
              type="text"
              placeholder="Pesquisar Role pelo nome..."
              value={busca}
              onChange={(evento) => setBusca(evento.target.value)}
            />

            <select
              value={filtroStatus}
              onChange={(evento) => setFiltroStatus(evento.target.value)}
            >
              <option value="todas">Todos os status</option>
              <option value="ativas">Ativas</option>
              <option value="inativas">Inativas</option>
            </select>
          </div>

          {carregando && (
            <div className="users-feedback">Carregando Roles...</div>
          )}

          {!carregando && (
            <div className="users-table-container">
              <table className="users-table">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>NOME</th>
                    <th>DESCRIÇÃO</th>
                    <th>PERMISSÕES</th>
                    <th>STATUS</th>
                    <th>AÇÕES</th>
                  </tr>
                </thead>

                <tbody>
                  {rolesFiltradas.map((role) => {
                    const painelAberto = roleSelecionada?.id === role.id

                    return (
                      <Fragment key={role.id}>
                        <tr className={painelAberto ? 'linha-selecionada' : ''}>
                          <td>{role.id}</td>
                          <td>{role.nome}</td>
                          <td>{role.descricao}</td>
                          <td>{role.permissoes.length}</td>
                          <td>
                            <span
                              className={`user-status ${
                                role.status ? 'active' : 'inactive'
                              }`}
                            >
                              {role.status ? 'Ativa' : 'Inativa'}
                            </span>
                          </td>
                          <td>
                            <div className="user-actions">
                              <button
                                className="edit-user-button"
                                type="button"
                                onClick={() => abrirEdicao(role)}
                              >
                                Editar
                              </button>

                              <button
                                className="edit-user-button"
                                type="button"
                                disabled={!role.status}
                                aria-expanded={painelAberto}
                                onClick={() => alternarPainel(role)}
                              >
                                {painelAberto ? 'Ocultar' : 'Permissões'}
                              </button>

                              <button
                                className={
                                  role.status
                                    ? 'deactivate-user-button'
                                    : 'activate-user-button'
                                }
                                type="button"
                                disabled={roleEmAlteracao === role.id}
                                onClick={() => alterarStatusRole(role)}
                              >
                                {roleEmAlteracao === role.id
                                  ? 'Aguarde...'
                                  : role.status
                                    ? 'Desativar'
                                    : 'Reativar'}
                              </button>
                            </div>
                          </td>
                        </tr>

                        {painelAberto && (
                          <tr className="linha-expandida">
                            <td colSpan="6">
                              <div className="user-form">
                                <div className="users-heading">
                                  <div>
                                    <h3>
                                      Permissões da Role: {roleSelecionada.nome}
                                    </h3>
                                    <p>
                                      Associe ou remova permissões desta função
                                      de acesso.
                                    </p>
                                  </div>

                                  <button
                                    className="cancel-user-button"
                                    type="button"
                                    onClick={fecharPainel}
                                  >
                                    Fechar
                                  </button>
                                </div>

                                {carregandoPermissoes ? (
                                  <div className="users-feedback">
                                    Carregando permissões...
                                  </div>
                                ) : (
                                  <div className="grade-assoc">
                                    <ListaAssociacao
                                      titulo="Permissões associadas"
                                      itens={permissoesRole}
                                      mensagemVazia="Esta Role ainda não possui permissões associadas."
                                      rotuloAcao="Remover"
                                      variante="remover"
                                      estaAlterando={(permissao) =>
                                        permissaoEmAlteracao === permissao.id
                                      }
                                      aoAcionar={alterarAssociacaoPermissao}
                                    />

                                    <ListaAssociacao
                                      titulo="Adicionar permissão"
                                      itens={permissoesParaAdicionar}
                                      mensagemVazia="Não há permissões ativas disponíveis para adicionar."
                                      rotuloAcao="Adicionar"
                                      variante="adicionar"
                                      estaAlterando={(permissao) =>
                                        permissaoEmAlteracao === permissao.id
                                      }
                                      aoAcionar={alterarAssociacaoPermissao}
                                    />
                                  </div>
                                )}
                              </div>
                            </td>
                          </tr>
                        )}
                      </Fragment>
                    )
                  })}

                  {rolesFiltradas.length === 0 && (
                    <tr>
                      <td colSpan="6" className="users-feedback">
                        Nenhuma Role encontrada.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </main>
    </div>
  )
}

export default Roles
