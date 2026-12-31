import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { socketUrl } from '../api/client.js';
import { vetApi } from '../api/vet.js';
import { formatDateTime } from '../utils/format.js';

// Haider: 1-to-1 video consultation over WebRTC (F2).
// The server only relays signaling messages and only lets the booked owner and
// vet in. Whoever was already waiting receives "peer-joined" and sends the offer.

const STATUS_TEXT = {
  idle: 'Not connected',
  waiting: 'Waiting for the other person to join…',
  connecting: 'Connecting…',
  connected: 'Connected',
  ended: 'The other person left the call.',
};

const videoStyle = { width: '100%', background: '#111', borderRadius: 8, aspectRatio: '4 / 3', objectFit: 'cover' };

export default function ConsultationPage() {
  const { id } = useParams();
  const [room, setRoom] = useState(null);
  const [status, setStatus] = useState('idle');
  const [inCall, setInCall] = useState(false);
  const [micOn, setMicOn] = useState(true);
  const [camOn, setCamOn] = useState(true);
  const [notes, setNotes] = useState('');
  const [notesSaved, setNotesSaved] = useState('');
  const [error, setError] = useState('');

  const localVideo = useRef(null);
  const remoteVideo = useRef(null);
  const pcRef = useRef(null);
  const wsRef = useRef(null);
  const streamRef = useRef(null);
  const iceRef = useRef([]);

  useEffect(() => {
    vetApi
      .room(id)
      .then((data) => {
        setRoom(data);
        setNotes(data.consultationNotes || '');
      })
      .catch((err) => setError(err.message));
  }, [id]);

  const send = (message) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) wsRef.current.send(JSON.stringify(message));
  };

  const closePeer = () => {
    pcRef.current?.close();
    pcRef.current = null;
    if (remoteVideo.current) remoteVideo.current.srcObject = null;
  };

  const createPeer = useCallback(() => {
    closePeer();
    const pc = new RTCPeerConnection({ iceServers: iceRef.current });
    streamRef.current.getTracks().forEach((track) => pc.addTrack(track, streamRef.current));
    pc.onicecandidate = (e) => e.candidate && send({ type: 'ice-candidate', candidate: e.candidate });
    pc.ontrack = (e) => {
      if (remoteVideo.current) remoteVideo.current.srcObject = e.streams[0];
    };
    pc.onconnectionstatechange = () => {
      if (pc.connectionState === 'connected') setStatus('connected');
      if (pc.connectionState === 'failed') setError('Could not connect. If you are on different networks, the server needs a TURN relay configured.');
    };
    pcRef.current = pc;
    return pc;
  }, []);

  const hangUp = useCallback(() => {
    wsRef.current?.close();
    wsRef.current = null;
    closePeer();
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    if (localVideo.current) localVideo.current.srcObject = null;
    setInCall(false);
    setStatus('idle');
  }, []);

  useEffect(() => hangUp, [hangUp]); // leave cleanly when navigating away

  async function join() {
    setError('');
    try {
      iceRef.current = await vetApi.iceServers();
      streamRef.current = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
    } catch (err) {
      setError(err.name === 'NotAllowedError'
        ? 'Camera or microphone access was blocked. Allow it in the browser and try again.'
        : err.message || 'Could not start your camera. Video calls need https or localhost.');
      return;
    }
    localVideo.current.srcObject = streamRef.current;
    setMicOn(true);
    setCamOn(true);
    setInCall(true);
    setStatus('waiting');

    const ws = new WebSocket(socketUrl(`/api/consultations/${id}/ws`));
    wsRef.current = ws;
    ws.onmessage = async (event) => {
      const msg = JSON.parse(event.data);
      try {
        if (msg.type === 'not-allowed') {
          setError(msg.message);
          hangUp();
        } else if (msg.type === 'peer-joined') {
          setStatus('connecting');
          const pc = createPeer();
          await pc.setLocalDescription(await pc.createOffer());
          send({ type: 'offer', sdp: pc.localDescription });
        } else if (msg.type === 'offer') {
          setStatus('connecting');
          const pc = createPeer();
          await pc.setRemoteDescription(msg.sdp);
          await pc.setLocalDescription(await pc.createAnswer());
          send({ type: 'answer', sdp: pc.localDescription });
        } else if (msg.type === 'answer') {
          await pcRef.current?.setRemoteDescription(msg.sdp);
        } else if (msg.type === 'ice-candidate') {
          await pcRef.current?.addIceCandidate(msg.candidate);
        } else if (msg.type === 'peer-left') {
          closePeer();
          setStatus('ended');
        }
      } catch (err) {
        setError(`Call error: ${err.message}`);
      }
    };
    ws.onclose = (event) => {
      if (event.code === 4401) setError('Your session expired. Please log in again.');
    };
  }

  function toggle(kind) {
    const tracks = kind === 'audio' ? streamRef.current?.getAudioTracks() : streamRef.current?.getVideoTracks();
    tracks?.forEach((t) => { t.enabled = !t.enabled; });
    if (kind === 'audio') setMicOn((v) => !v);
    else setCamOn((v) => !v);
  }

  async function saveNotes(e) {
    e.preventDefault();
    setNotesSaved('');
    setError('');
    try {
      const updated = await vetApi.saveNotes(id, notes);
      setRoom(updated);
      setNotesSaved("Notes saved to the pet's health record and the appointment is marked completed.");
    } catch (err) {
      setError(err.message);
    }
  }

  if (!room) return error ? <p className="error">{error}</p> : <p>Loading…</p>;

  const isVet = room.myRole === 'PROVIDER';
  const other = isVet ? room.ownerName : room.providerName;

  return (
    <div>
      <Link to={isVet ? '/provider/schedule' : '/appointments'}>← Back</Link>
      <div className="page-header">
        <h1>Consultation with {other}</h1>
        <span className="muted">{room.petName} · {formatDateTime(room.start)}</span>
      </div>

      {!room.canJoin && !inCall && <p className="notice strong">{room.reason}</p>}
      {room.canJoin && !inCall && (
        <p className="muted">The room is open from {formatDateTime(room.joinOpensAt)} until {formatDateTime(room.joinClosesAt)}.</p>
      )}
      {error && <p className="error" role="alert">{error}</p>}

      <div className="grid-2">
        <div>
          <video ref={remoteVideo} autoPlay playsInline style={videoStyle} aria-label={`${other}'s video`} />
          <p className="muted small" role="status">{other}: {STATUS_TEXT[status]}</p>
        </div>
        <div>
          <video ref={localVideo} autoPlay playsInline muted style={{ ...videoStyle, transform: 'scaleX(-1)' }} aria-label="Your video" />
          <p className="muted small">You {inCall && !camOn && '(camera off)'}</p>
        </div>
      </div>

      <div className="row" style={{ margin: '12px 0 24px' }}>
        {!inCall ? (
          <button className="btn btn-success" type="button" onClick={join} disabled={!room.canJoin}>Join call</button>
        ) : (
          <>
            <button className="btn btn-ghost" type="button" onClick={() => toggle('audio')}>{micOn ? 'Mute' : 'Unmute'}</button>
            <button className="btn btn-ghost" type="button" onClick={() => toggle('video')}>{camOn ? 'Camera off' : 'Camera on'}</button>
            <button className="btn btn-danger" type="button" onClick={hangUp}>Leave</button>
          </>
        )}
      </div>

      {isVet ? (
        <form className="card" onSubmit={saveNotes}>
          <h2>Consultation notes</h2>
          <p className="muted small">Saved into {room.petName}'s health record. Saving again updates the same entry.</p>
          <textarea rows={6} value={notes} onChange={(e) => setNotes(e.target.value)} minLength={3} required
            placeholder="Findings, diagnosis, advice, follow-up…" />
          {notesSaved && <p className="success" role="status">{notesSaved}</p>}
          <div className="row">
            <button className="btn" type="submit">Save notes</button>
            {room.petId && (
              <Link className="btn btn-ghost" to={`/prescriptions/new?appointmentId=${room.appointmentId}&petId=${room.petId}`}>Write prescription</Link>
            )}
          </div>
        </form>
      ) : (
        room.consultationNotes && (
          <div className="card">
            <h2>Vet's notes</h2>
            <p style={{ whiteSpace: 'pre-wrap' }}>{room.consultationNotes}</p>
          </div>
        )
      )}
    </div>
  );
}
