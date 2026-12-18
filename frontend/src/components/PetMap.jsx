import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import markerIcon2x from 'leaflet/dist/images/marker-icon-2x.png';
import markerIcon from 'leaflet/dist/images/marker-icon.png';
import markerShadow from 'leaflet/dist/images/marker-shadow.png';
import { useEffect } from 'react';
import { CircleMarker, MapContainer, Marker, Popup, TileLayer, useMap, useMapEvents } from 'react-leaflet';

// Hasan: shared OpenStreetMap wrapper used by the vet map (F11) and lost & found (F12).
// Bundlers break Leaflet's default marker image paths, so they are set explicitly.
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({ iconRetinaUrl: markerIcon2x, iconUrl: markerIcon, shadowUrl: markerShadow });

function Recenter({ center }) {
  const map = useMap();
  useEffect(() => {
    map.setView([center.lat, center.lng]);
  }, [map, center.lat, center.lng]);
  return null;
}

function ClickHandler({ onPick }) {
  useMapEvents({ click: (e) => onPick({ lat: e.latlng.lat, lng: e.latlng.lng }) });
  return null;
}

/**
 * markers: [{ id, lat, lng, color?, popup }]; color draws a coloured circle instead of a pin.
 * onPick: when given, clicking the map reports the clicked point (used to choose a location).
 */
export default function PetMap({ center, zoom = 13, markers = [], me, picked, onPick, height = 420 }) {
  return (
    <MapContainer center={[center.lat, center.lng]} zoom={zoom} style={{ height, width: '100%', borderRadius: 10 }} scrollWheelZoom>
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <Recenter center={center} />
      {onPick && <ClickHandler onPick={onPick} />}
      {me && (
        <CircleMarker center={[me.lat, me.lng]} radius={8} pathOptions={{ color: '#2563eb', fillOpacity: 0.8 }}>
          <Popup>You are here</Popup>
        </CircleMarker>
      )}
      {picked && <Marker position={[picked.lat, picked.lng]}><Popup>Selected location</Popup></Marker>}
      {markers.map((m) => (m.color ? (
        <CircleMarker key={m.id} center={[m.lat, m.lng]} radius={10} pathOptions={{ color: m.color, fillColor: m.color, fillOpacity: 0.7 }}>
          <Popup>{m.popup}</Popup>
        </CircleMarker>
      ) : (
        <Marker key={m.id} position={[m.lat, m.lng]}><Popup>{m.popup}</Popup></Marker>
      )))}
    </MapContainer>
  );
}
