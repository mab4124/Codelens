import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { Sidebar } from './components/Layout/Sidebar';
import { HomePage } from './pages/HomePage';
import { RepositoryPage } from './pages/RepositoryPage';
import { QueryPage } from './pages/QueryPage';

function App() {
  return (
    <Router>
      <div style={{ display: 'flex', minHeight: '100vh', width: '100%' }}>
        <Sidebar />
        <main style={{ flex: 1, padding: '2rem', overflowY: 'auto' }}>
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/repos/:id" element={<RepositoryPage />} />
            <Route path="/repos/:id/query" element={<QueryPage />} />
          </Routes>
        </main>
      </div>
    </Router>
  );
}

export default App;
