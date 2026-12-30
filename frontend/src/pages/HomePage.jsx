import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api/client.js';
import { useAuth } from '../auth/AuthContext.jsx';
import { formatDateTime, label, statusClass } from '../utils/format.js';

const MODULES = [
  { title: 'Vets & groomers', text: 'Compare providers and book a visit or video consultation.', to: '/providers' },
  { title: 'My pets', text: 'Profiles, health records, prescriptions and care reminders.', to: '/pets' },
  { title: 'AI symptom check', text: 'Upload a photo of a visible problem for a quick screening.', to: '/screening' },
  { title: 'Emergency map', text: 'Find the nearest open emergency clinic now.', to: '/map' },
  { title: 'Lost & found', text: 'Report a lost or found pet and see possible matches.', to: '/lost-found' },
  { title: 'Adopt a pet', text: 'Give a shelter pet a home.', to: '/adoption' },
  { title: 'Pet shop', text: 'Food, litter, toys and accessories from local shops.', to: '/shop' },
  { title: 'Community Q&A', text: 'Ask other pet owners and share what you know.', to: '/community' },
];

const MANAGE = {
  VET: { to: '/provider/schedule', text: 'Manage your practice, hours and bookings' },
  GROOMER: { to: '/provider/schedule', text: 'Manage your salon, hours and bookings' },
  SHELTER: { to: '/shelter', text: 'Manage your shelter, pets and applications' },
  SHOP_OWNER: { to: '/shop/dashboard', text: 'Manage your shop, products and orders' },
  ADMIN: { to: '/admin/vet', text: 'Verify providers, shelters and shops' },
};

// The landing page after login: what's due today plus shortcuts to every module.
export default function HomePage() {
  const { user } = useAuth();
  const [tasks, setTasks] = useState([]);
  const [appointments, setAppointments] = useState([]);

  useEffect(() => {
    api('/api/care-tasks/due').then(setTasks).catch(() => {});
    api('/api/appointments/me')
      .then((list) => setAppointments(list.filter((a) => a.status === 'BOOKED' && new Date(a.end) > new Date()).slice(0, 3)))
      .catch(() => {});
  }, []);

  const manage = MANAGE[user.role];

  return (
    <div>
      <h1>Hello, {user.name}</h1>
      {manage && (
        <div className="card row-between">
          <span>{manage.text}</span>
          <Link className="btn" to={manage.to}>Open</Link>
        </div>
      )}

      <div className="grid-2">
        <section className="card">
          <div className="row-between"><h2>Care due now</h2><Link to="/pets">All pets</Link></div>
          {tasks.length === 0 ? (
            <p className="muted">Nothing overdue or due in the next 24 hours.</p>
          ) : (
            tasks.map((t) => (
              <div key={t.id} className="row-between" style={{ padding: '6px 0', borderBottom: '1px solid var(--border)' }}>
                <span><strong>{t.petName}</strong>: {t.title}<br /><span className="muted small">{formatDateTime(t.dueAt)}</span></span>
                <span className={statusClass(t.state)}>{label(t.state)}</span>
              </div>
            ))
          )}
        </section>
        <section className="card">
          <div className="row-between"><h2>Upcoming appointments</h2><Link to="/appointments">All</Link></div>
          {appointments.length === 0 ? (
            <p className="muted">No upcoming appointments. <Link to="/providers">Book one</Link>.</p>
          ) : (
            appointments.map((a) => (
              <div key={a.id} className="row-between" style={{ padding: '6px 0', borderBottom: '1px solid var(--border)' }}>
                <span><strong>{formatDateTime(a.start)}</strong><br /><span className="muted small">{a.package.name} with {a.provider.name}</span></span>
                {a.isOnline && <Link className="btn btn-sm" to={`/consultations/${a.id}`}>Join call</Link>}
              </div>
            ))
          )}
        </section>
      </div>

      <div className="grid-3">
        {MODULES.map((m) => (
          <Link key={m.to} to={m.to} className="card" style={{ textDecoration: 'none', color: 'inherit', marginBottom: 0 }}>
            <h3>{m.title}</h3>
            <p className="muted small" style={{ margin: 0 }}>{m.text}</p>
          </Link>
        ))}
      </div>
    </div>
  );
}
