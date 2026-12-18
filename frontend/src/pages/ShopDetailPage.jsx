import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { shopApi } from '../api/shop.js';
import ProductCard from '../components/ProductCard.jsx';
import ReviewsSection from '../components/ReviewsSection.jsx';

// Nazmus: one shop's page with its products and reviews (F5 shared component, F16, F19).
export default function ShopDetailPage() {
  const { id } = useParams();
  const [shop, setShop] = useState(null);
  const [products, setProducts] = useState([]);
  const [error, setError] = useState('');

  useEffect(() => {
    shopApi.shop(id).then(setShop).catch((err) => setError(err.message));
    shopApi.products({ shopId: id }).then(setProducts).catch((err) => setError(err.message));
  }, [id]);

  if (!shop) return error ? <p className="error">{error}</p> : <p>Loading…</p>;

  return (
    <div>
      <Link to="/shop">← Back to shop</Link>
      <div className="card" style={{ marginTop: 12 }}>
        <div className="row-between">
          <h1 style={{ margin: 0 }}>{shop.name}</h1>
          {shop.verificationStatus === 'VERIFIED' && <span className="tag tag-ok">Verified shop</span>}
        </div>
        <div className="muted">{shop.address}, {shop.area} · <a href={`tel:${shop.phone}`}>{shop.phone}</a></div>
        <div>{shop.rating != null ? `★ ${shop.rating.toFixed(1)}` : 'No ratings yet'} ({shop.reviewCount} reviews)</div>
        {shop.description && <p>{shop.description}</p>}
      </div>
      {error && <p className="error">{error}</p>}
      <h2>Products</h2>
      {products.length === 0 && <p className="empty">This shop has no products listed.</p>}
      <div className="grid-3">
        {products.map((p) => <ProductCard key={p.id} product={p} showShop={false} />)}
      </div>
      <ReviewsSection targetType="SHOP" targetId={id} />
    </div>
  );
}
