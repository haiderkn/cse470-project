import { Navigate, Route, Routes } from 'react-router-dom';
import Footer from './components/Footer.jsx';
import NavBar from './components/NavBar.jsx';
import ProtectedRoute from './components/ProtectedRoute.jsx';
// ---- Shared / Lead ----
import HomePage from './pages/HomePage.jsx';
import LoginPage from './pages/LoginPage.jsx';
<<<<<<< HEAD
import NotificationsPage from './pages/NotificationsPage.jsx';
=======
import ProfilePage from './pages/ProfilePage.jsx';
>>>>>>> origin/main
import RegisterPage from './pages/RegisterPage.jsx';

<<<<<<< HEAD
const PROVIDERS = ['VET', 'GROOMER'];

// Login required unless `roles` restricts it further.
const p = (element, roles) => <ProtectedRoute roles={roles}>{element}</ProtectedRoute>;

// Defines the page routes. Login and register are public; everything else needs login.
=======
>>>>>>> origin/main
export default function App() {
  return (
    <>
      <NavBar />
      <main className="container">
        <Routes>
<<<<<<< HEAD
          {/* Shared / Lead */}
          <Route path="/" element={p(<HomePage />)} />
=======
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <ProfilePage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/profile"
            element={
              <ProtectedRoute>
                <ProfilePage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/tasks"
            element={
              <ProtectedRoute>
                <TasksPage />
              </ProtectedRoute>
            }
          />
>>>>>>> origin/main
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
