import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api/client.js';

// Site footer with policy links and the admin-managed helpline (F18).
export default function Footer() {
  const [helpline, setHelpline] = useState(null);

  useEffect(() => {
    api('/api/policies/helpline', { auth: false }).then(setHelpline).catch(() => {});
  }, []);

  return (
    <footer className="footer">
      <div className="row">
        <span>© PetCare BD</span>
        <span className="row">
          <Link to="/policies">Policies</Link>
          <Link to="/support">Help &amp; complaints</Link>
          {helpline?.phone && <span>Helpline: <a href={`tel:${helpline.phone}`}>{helpline.phone}</a></span>}
          {helpline?.hours && <span>({helpline.hours})</span>}
        </span>
      </div>
    </footer>
  );
}
