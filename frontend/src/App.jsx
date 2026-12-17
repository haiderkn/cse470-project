import { Navigate, Route, Routes } from 'react-router-dom';
import Footer from './components/Footer.jsx';
import NavBar from './components/NavBar.jsx';
import ProtectedRoute from './components/ProtectedRoute.jsx';
// ---- Shared / Lead ----
import HomePage from './pages/HomePage.jsx';
import LoginPage from './pages/LoginPage.jsx';
import NotificationsPage from './pages/NotificationsPage.jsx';
import RegisterPage from './pages/RegisterPage.jsx';

const PROVIDERS = ['VET', 'GROOMER'];

// Login required unless `roles` restricts it further.
const p = (element, roles) => <ProtectedRoute roles={roles}>{element}</ProtectedRoute>;

// Defines the page routes. Login and register are public; everything else needs login.
export default function App() {
  return (
    <>
      <NavBar />
      <main className="container">
        <Routes>
          {/* Shared / Lead */}
          <Route path="/" element={p(<HomePage />)} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/notifications" element={p(<NotificationsPage />)} />
          {/* Unknown URLs go home. */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
      <Footer />
    </>
  );
}
