import { NavLink } from 'react-router-dom';
import { Code2, Home, Database, Search } from 'lucide-react';
import './Sidebar.css';

export function Sidebar() {
  return (
    <aside className="sidebar glass-card">
      <div className="sidebar-header">
        <Code2 className="logo-icon" size={32} />
        <h1 className="gradient-text">CodeLens</h1>
      </div>
      <nav className="sidebar-nav">
        <NavLink to="/" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`} end>
          <Home size={20} />
          <span>Home</span>
        </NavLink>
        <NavLink to="/repos/1" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <Database size={20} />
          <span>Repositories</span>
        </NavLink>
        <NavLink to="/repos/1/query" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <Search size={20} />
          <span>Query</span>
        </NavLink>
      </nav>
    </aside>
  );
}
