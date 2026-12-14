const ITENS_MENU = [
  { id: 'dashboard', rotulo: 'Dashboard' },
  { id: 'usuarios', rotulo: 'Usuários' },
  { id: 'roles', rotulo: 'Roles' },
  { id: 'permissoes', rotulo: 'Permissões' },
  { id: 'grupos', rotulo: 'Grupos' },
]

function BarraLateral({ usuario, paginaAtual, onNavigate, onLogout }) {
  return (
    <aside className="dashboard-sidebar">
      <div className="dashboard-brand">
        <div className="brand-icon">
          <span>R</span>
        </div>

        <div>
          <h1>RBAC Manager</h1>
          <p>IDENTITY & ACCESS MANAGEMENT</p>
        </div>
      </div>

      <nav className="dashboard-navigation" aria-label="Menu principal">
        <span className="navigation-label">MENU PRINCIPAL</span>

        {ITENS_MENU.map((item) => (
          <button
            key={item.id}
            className={`navigation-item ${
              item.id === paginaAtual ? 'active' : ''
            }`}
            type="button"
            aria-current={item.id === paginaAtual ? 'page' : undefined}
            onClick={() => onNavigate(item.id)}
          >
            {item.rotulo}
          </button>
        ))}
      </nav>

      <div className="sidebar-footer">
        <span>Conectado como</span>
        <strong>{usuario.nome}</strong>

        <button className="logout-button" type="button" onClick={onLogout}>
          Sair da conta
        </button>
      </div>
    </aside>
  )
}

export default BarraLateral
