import React, { useEffect, useState } from 'react';

export default function VideoPanel({ token }) {
    const [videoAvailable, setVideoAvailable] = useState(false);
    const [placeholderText, setPlaceholderText] = useState('Inicia sesión para ver la cámara');

    useEffect(() => {
        if (!token) {
            setVideoAvailable(false);
            setPlaceholderText('Inicia sesión para ver la cámara');
            return;
        }

        const checkVideoStatus = async () => {
            try {
                const res = await fetch('/api/video/status');
                const data = await res.json();
                if (data.ok && data.video?.opened) {
                    setVideoAvailable(true);
                } else {
                    setVideoAvailable(false);
                    setPlaceholderText('Cámara no disponible');
                }
            } catch (err) {
                setVideoAvailable(false);
                setPlaceholderText('Error al consultar video');
            }
        };

        checkVideoStatus();
    }, [token]);

    return (
        <section className="card">
            <h3>Video</h3>
            <div id="video-panel" style={{ position: 'relative', height: '180px', background: '#000', borderRadius: '8px', overflow: 'hidden' }}>
                {videoAvailable ? (
                    <img 
                        src={`/video_feed?access_token=${encodeURIComponent(token)}&t=${Date.now()}`} 
                        alt="Video Feed" 
                        style={{ width: '100%', height: '100%', objectFit: 'cover' }}
                        onError={() => setVideoAvailable(false)}
                    />
                ) : (
                    <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#cbd5e1' }}>
                        {placeholderText}
                    </div>
                )}
            </div>
        </section>
    );
}