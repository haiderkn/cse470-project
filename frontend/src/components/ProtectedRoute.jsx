import { Navigate } from 'react-router-dom';
import { useAuth } from '../auth/AuthContext.jsx';

// Wrap any route that requires login. If there's no user, redirect to /login.
// Pass roles={['VET', 'GROOMER']} to also restrict by role.
export default function ProtectedRoute({ children, roles }) {
  const { user, loading } = useAuth();

  if (loading) return <p className="container">Loading…</p>;
  if (!user) return <Navigate to="/login" replace />;
  if (roles && !roles.includes(user.role)) {
    return (
      <div className="card">
        <h1>Not available</h1>
        <p className="muted">This page is for {roles.map((r) => r.toLowerCase().replace('_', ' ')).join(' / ')} accounts.</p>
      </div>
    );
  }

  return children;
}
