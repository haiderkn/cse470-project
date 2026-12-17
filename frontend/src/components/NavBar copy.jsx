import { useEffect, useRef } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../auth/AuthContext.jsx';
import NotificationBell from './NotificationBell.jsx';

// Dropdown menu that closes when a link is chosen or the page changes.
function Menu({ title, children }) {
  const ref = useRef(null);
  const location = useLocation();
  useEffect(() => {
    if (ref.current) ref.current.open = false;
  }, [location.pathname]);
  return (
    <details className="nav-menu" ref={ref}>
      <summary>{title}</summary>
      <div className="nav-menu-items">{children}</div>
    </details>
  );
}

export default function NavBar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate('/login');
  }

  const role = user?.role;

  return (
    <nav className="navbar" aria-label="Main">
      <Link to="/" className="brand">🐾 PetCare BD</Link>
      <div className="nav-links">
        {user ? (
          <>
            {/* Haider: Vet Consultation */}
            <Menu title="Vets">
              <Link to="/providers">Find a vet or groomer</Link>
              <Link to="/clinics">Clinic directory</Link>
              <Link to="/appointments">My appointments</Link>
              <Link to="/chats">Chats</Link>
            </Menu>
            {/* Maruf: Pet Health */}
            <Menu title="Pet health">
              <Link to="/pets">My pets</Link>
              <Link to="/screening">AI symptom check</Link>
            </Menu>
            {/* Hasan: Community & Rescue */}
            <Menu title="Community">
              <Link to="/map">Vet map &amp; emergency</Link>
              <Link to="/lost-found">Lost &amp; found</Link>
              <Link to="/adoption">Adopt a pet</Link>
              <Link to="/videos">Training videos</Link>
              <Link to="/community">Q&amp;A</Link>
            </Menu>
            {/* Nazmus: Pet Shop */}
            <Menu title="Shop">
              <Link to="/shop">Browse products</Link>
              <Link to="/cart">Cart</Link>
              <Link to="/orders">My orders</Link>
              <Link to="/support">Help &amp; complaints</Link>
            </Menu>
            {['VET', 'GROOMER', 'SHELTER', 'SHOP_OWNER', 'ADMIN'].includes(role) && (
              <Menu title="Manage">
                {(role === 'VET' || role === 'GROOMER') && <Link to="/provider/schedule">My practice</Link>}
                {role === 'SHELTER' && <Link to="/shelter">My shelter</Link>}
                {role === 'SHOP_OWNER' && <Link to="/shop/dashboard">My shop</Link>}
                {role === 'ADMIN' && (
                  <>
                    <Link to="/admin/vet">Admin: vets &amp; clinics</Link>
                    <Link to="/admin/community">Admin: community</Link>
                    <Link to="/admin/shop">Admin: shops &amp; support</Link>
                  </>
                )}
              </Menu>
            )}
            <NotificationBell />
            <Link to="/profile" className="muted">{user.name}</Link>
            <button className="btn btn-ghost btn-sm" onClick={handleLogout}>Logout</button>
          </>
        ) : (
          <>
            <Link to="/login">Login</Link>
            <Link to="/register">Register</Link>
          </>
        )}
      </div>
    </nav>
  );
}
