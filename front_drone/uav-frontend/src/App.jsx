import React, { useState, useEffect } from 'react';
import useTelemetry from './hooks/useTelemetry';
import MapPanel from './components/MapPanel';
import MetricsPanel from './components/MetricsPanel';
import ControlPanel from './components/ControlPanel';
import VideoPanel from './components/VideoPanel';
import LoginModal from './components/LoginModal';
import DatosPanel from './components/DatosPanel';
import './dashboard.css'; 

export default function App() {
    const { data, connected, sensorEvent } = useTelemetry();
    const [token, setToken] = useState(localStorage.getItem('uav_token') || '');
    
    // Estados para navegación y datos
    const [currentTab, setCurrentTab] = useState('mapa');
    const [waypoints, setWaypoints] = useState([]);

    // ¡EL EFECTO CRÍTICO QUE HABÍA OMITIDO! 
    useEffect(() => {
        if (sensorEvent) {
            setWaypoints(prev => prev.map((wp, idx) => 
                idx === sensorEvent.wp_index 
                    ? { ...wp, color: sensorEvent.color, sensorData: sensorEvent.sensorData }
                    : wp
            ));
        }
    }, [sensorEvent]);

    // --- BLOQUEO DE PANTALLA ---
    // Si no hay token, el dashboard NO se carga. Solo mostramos el modal de login.
    if (!token) {
        return <LoginModal setToken={setToken} />;
    }

    // --- RENDERIZADO DEL DASHBOARD AXOMETRIC ---
    return (
        <div id="container">
            <aside id="sidebar">
                <header className="sidebar-header">
                    <h1>AXOMETRIC</h1>
                    <div id="status-badges">
                        <span className={`status-badge ${connected ? 'online' : 'waiting'}`}>
                            {connected ? 'Conectado' : 'Desconectado'}
                        </span>
                        <span className={`status-badge ${data?.mission === 'ACTIVA' ? 'active' : 'waiting'}`}>
                            Misión: {data?.mission === 'ACTIVA' ? 'Activa' : 'Inactiva'}
                        </span>
                    </div>
                </header>

                <VideoPanel token={token} />
                <MetricsPanel telemetryData={data} />
                <ControlPanel token={token} />

                {/* Botón para cerrar sesión */}
                <div style={{ marginTop: 'auto', padding: '20px' }}>
                    <button 
                        className="btn danger" 
                        style={{ width: '100%', backgroundColor: '#ef4444', color: 'white', border: 'none', padding: '10px', borderRadius: '5px', cursor: 'pointer', fontWeight: 'bold' }}
                        onClick={() => {
                            localStorage.removeItem('uav_token');
                            setToken('');
                        }}
                    >
                        🚪 Cerrar Sesión
                    </button>
                </div>
            </aside>

            <main id="main" style={{ display: 'flex', flexDirection: 'column' }}>
                
                {/* BARRA DE PESTAÑAS SUPERIOR (Adaptada a la paleta AXOMETRIC) */}
                <nav style={{ 
                    display: 'flex', gap: '15px', padding: '15px 20px', 
                    backgroundColor: 'var(--dark-purple)', borderBottom: '1px solid var(--medium-purple)' 
                }}>
                    <button 
                        onClick={() => setCurrentTab('mapa')}
                        style={{
                            padding: '8px 16px', borderRadius: '6px', border: 'none', cursor: 'pointer', fontWeight: 'bold',
                            backgroundColor: currentTab === 'mapa' ? 'var(--pastel-pink)' : 'transparent',
                            color: currentTab === 'mapa' ? 'var(--dark-purple)' : '#e5e7eb',
                            transition: 'all 0.3s'
                        }}
                    >
                        📍 Mapa de Misión
                    </button>
                    
                    <button 
                        onClick={() => setCurrentTab('datos')}
                        style={{
                            padding: '8px 16px', borderRadius: '6px', border: 'none', cursor: 'pointer', fontWeight: 'bold',
                            backgroundColor: currentTab === 'datos' ? 'var(--pastel-pink)' : 'transparent',
                            color: currentTab === 'datos' ? 'var(--dark-purple)' : '#e5e7eb',
                            transition: 'all 0.3s'
                        }}
                    >
                        📊 Muestreo de Calidad
                    </button>
                </nav>

                {/* CONTENEDOR DE LA VISTA ACTIVA */}
                <div style={{ flex: 1, position: 'relative', overflow: 'hidden' }}>
                    {currentTab === 'mapa' && (
                        <MapPanel 
                            telemetryData={data} 
                            waypoints={waypoints} 
                            setWaypoints={setWaypoints} 
                            token={token}
                        />
                    )}
                    
                    {currentTab === 'datos' && (
                        <DatosPanel waypoints={waypoints} />
                    )}
                </div>
            </main>
        </div>
    );
}