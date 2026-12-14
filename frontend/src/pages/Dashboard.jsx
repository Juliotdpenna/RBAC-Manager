import { useEffect, useState } from 'react'
import { fazerRequisicao } from '../services/api'
import './Dashboard.css'
import PainelGraficos from '../components/PainelGraficos'
import BarraLateral from '../components/BarraLateral'

function Dashboard({ usuario, onLogout, onNavigate }) {
  const [indicadores, setIndicadores] = useState({
    usuarios: null,
    roles: null,
    permissoes: null,
    grupos: null,
  })

  const [carregando, setCarregando] = useState(true)
  const [listas, setListas] = useState({})

  useEffect(() => {
    let componenteAtivo = true

    async function carregarIndicadores() {
      const consultas = [
        { chave: 'usuarios', endpoint: '/usuarios' },
        { chave: 'roles', endpoint: '/roles' },
        { chave: 'permissoes', endpoint: '/permissoes' },
        { chave: 'grupos', endpoint: '/grupos' },
      ]

      const resultados = await Promise.allSettled(
        consultas.map(({ endpoint }) => fazerRequisicao(endpoint))
      )

      if (!componenteAtivo) {
        return
      }

      const novosIndicadores = {}
      const novasListas = {}

      resultados.forEach((resultado, indice) => {
        const chave = consultas[indice].chave

        if (resultado.status === 'fulfilled') {
          novasListas[chave] = resultado.value
          novosIndicadores[chave] = {
            valor: resultado.value.length,
            erro: null,
          }
        } else {
          novosIndicadores[chave] = {
            valor: null,
            erro: resultado.reason.message,
          }
        }
      })

      setIndicadores(novosIndicadores)
      setListas(novasListas)
      setCarregando(false)
    }

    carregarIndicadores()

    return () => {
      componenteAtivo = false
    }
  }, [])

  const cards = [
    { chave: 'usuarios', titulo: 'Usuários' },
    { chave: 'roles', titulo: 'Roles' },
    { chave: 'permissoes', titulo: 'Permissões' },
    { chave: 'grupos', titulo: 'Grupos' },
  ]

  return (
    <main className="dashboard-container">
            <BarraLateral
        usuario={usuario}
        paginaAtual="dashboard"
        onNavigate={onNavigate}
        onLogout={onLogout}
      />

      <section className="dashboard-content">
        <header className="dashboard-header">
          <div>
            <span className="page-overline">VISÃO GERAL</span>
            <h2>Dashboard</h2>
          </div>

          <div className="user-identification">
            <span>{usuario.nome}</span>
            <span className="user-avatar">
              {usuario.nome.charAt(0).toUpperCase()}
            </span>
          </div>
        </header>

        <section className="welcome-section">
          <span className="welcome-label">AMBIENTE DE GERENCIAMENTO</span>
          <h3>Bem-vindo, {usuario.nome}!</h3>
          <p>
            Gerencie identidades, funções e permissões em um único ambiente.
          </p>
        </section>

        <section className="dashboard-section">
          <div className="section-heading">
            <h3>Visão geral do sistema</h3>
            <p>Total de registros cadastrados na plataforma</p>
          </div>

          <div className="dashboard-cards">
            {cards.map((card) => {
              const indicador = indicadores[card.chave]

              return (
                <article
                  className="dashboard-stat-card"
                  key={card.chave}
                >
                  <span>{card.titulo}</span>

                  <strong>
                    {carregando
                      ? '...'
                      : indicador?.valor ?? '—'}
                  </strong>

                  <p>
                    {carregando
                      ? 'Carregando dados...'
                      : indicador?.erro
                        ? 'Não foi possível consultar'
                        : 'Registros cadastrados'}
                  </p>
                </article>
              )
            })}
          </div>
        </section>

        <section className="dashboard-section">
          <div className="section-heading">
            <h3>Análise do ambiente</h3>
            <p>Passe o mouse nos gráficos para ver os detalhes</p>
          </div>

          <PainelGraficos
            listas={listas}
            carregando={carregando}
            onNavigate={onNavigate}
          />
        </section>
      </section>
    </main>
  )
}

export default Dashboard
