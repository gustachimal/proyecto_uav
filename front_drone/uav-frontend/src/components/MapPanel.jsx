import React, { useState, useEffect } from 'react';
import { MapContainer, TileLayer, Marker, Polyline, CircleMarker, useMap, useMapEvents } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import useUAVControl from '../hooks/useUAVControl'; 
import droneImg from './drone.webp';
function MapClickHandler({ isDrawing, isSettingHome, onAddWaypoint, onSetHome }) {
    useMapEvents({
        click(e) {
            if (isDrawing) {
                // Mantenemos tu lógica original: el punto nace sin color
                onAddWaypoint({ lat: e.latlng.lat, lon: e.latlng.lng, alt: 10.0, color: null });
            } else if (isSettingHome) {
                // Nueva lógica: envía la coordenada para fijar el Home
                onSetHome({ lat: e.latlng.lat, lon: e.latlng.lng });
            }
        },
    });
    return null;
}

function MapUpdater({ center, follow }) {
    const map = useMap();
    useEffect(() => {
        if (follow && center) {
            map.panTo(center);
        }
    }, [center, follow, map]);
    return null;
}
const droneIcon = new L.Icon({
    iconUrl: droneImg,
    iconSize: [40, 40],     // Tamaño del icono en píxeles
    iconAnchor: [20, 20],   // El centro del icono apunta exactamente a la coordenada
});
// 1. AHORA RECIBE waypoints Y setWaypoints DESDE APP.JSX
export default function MapPanel({ telemetryData, waypoints, setWaypoints }) {
    const [path, setPath] = useState([]);
    const [follow, setFollow] = useState(true);
    const [isDrawing, setIsDrawing] = useState(false);
    const [isSettingHome, setIsSettingHome] = useState(false);
    const [homePos, setHomePos] = useState(null);
    const { sendCommand, ack } = useUAVControl(); 
    const [message, setMessage] = useState('');

    useEffect(() => {
        if (ack) {
            setMessage(ack.message || "Respuesta recibida");
            if (ack.ok) {
                setIsDrawing(false);
            }
        }
    }, [ack]);

    const defaultPosition = [19.8221, -99.2473];
    const currentPosition = telemetryData?.lat && telemetryData?.lon 
        ? [telemetryData.lat, telemetryData.lon] 
        : defaultPosition;

    useEffect(() => {
        if (telemetryData?.lat && telemetryData?.lon) {
            setPath(prev => [...prev, [telemetryData.lat, telemetryData.lon]]);
        }
    }, [telemetryData]);

    const handleAddWaypoint = (newWp) => {
        setWaypoints((prev) => [...prev, newWp]);
    };

    const handleClearMission = () => {
        setWaypoints([]);
        setIsDrawing(false);
    };
    
    const handleSetHomeClick = async (coords) => {
        setHomePos(coords);
        setIsSettingHome(false);

        const token = localStorage.getItem('uav_token'); 
        try {
            const response = await fetch('/api/uav/set_home', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}`
                },
                body: JSON.stringify({ lat: coords.lat, lon: coords.lon, alt: 0 })
            });
            const data = await response.json();
            if (data.ok) alert("Punto HOME actualizado con éxito.");
            else alert("Error al fijar Home: " + data.message);
        } catch (err) {
            alert("Error de conexión con el servidor.");
        }
    };
    
    const handleSendMission = () => {
        if (waypoints.length === 0) return alert("Selecciona puntos en el mapa primero.");
        setMessage("Enviando misión...");
        sendCommand('mission_start', { waypoints: waypoints });
    };

    return (
        <div style={{ position: 'relative', height: '100%', width: '100%' }}>
            <div style={{ position: 'absolute', top: 10, right: 10, zIndex: 1000, background: '#111827', padding: '15px', borderRadius: '8px', border: '1px solid #374151' }}>
                <h4 style={{ margin: '0 0 10px 0', color: '#fff' }}>Planificador de Ruta</h4>
                <div style={{ display: 'flex', gap: '8px', marginBottom: '8px' }}>
    
                    {/* 1. Botón de Trazar Misión (Modificado para apagar el Home si se activa) */}
                    <button 
                    onClick={() => { setIsDrawing(!isDrawing); setIsSettingHome(false); }}
                    className="btn"
                     style={{ backgroundColor: isDrawing ? '#ff9800' : '#374151', color: 'white' }}
                    >
                    {isDrawing ? '⏸ Detener clics' : '📍 Trazar Misión'}
                    </button>

                    {/* 2. Botón de Fijar Home (NUEVO) */}
                     <button 
                     onClick={() => { setIsSettingHome(!isSettingHome); setIsDrawing(false); }}
                        className="btn"
                        style={{ backgroundColor: isSettingHome ? '#4f46e5' : '#374151', color: 'white' }}
                         >
                        {isSettingHome ? '⏸ Cancelar' : '🏠 Fijar Home'}
                        </button>

                        {/* 3. Botón de Cámara (El original que ya tenías) */}
                     <button 
                        onClick={() => setFollow(!follow)}
                        className="btn"
                         style={{ backgroundColor: follow ? '#22c55e' : '#374151', color: 'white' }}
                        >
                         {follow ? '🎯 Centrado' : 'Libre'}
                         </button>

                </div>
                
                {waypoints.length > 0 && (
                    <div style={{ display: 'flex', gap: '8px' }}>
                        <button onClick={handleSendMission} className="btn accent" style={{ flex: 1 }}>
                            🚀 Enviar ({waypoints.length})
                        </button>
                        <button onClick={handleClearMission} className="btn danger">
                            🗑
                        </button>
                    </div>
                )}
            </div>

            <MapContainer 
                center={currentPosition} 
                zoom={16} 
                className="map" 
                style={{ height: '100%', width: '100%' }}
                onDragStart={() => setFollow(false)}
            >
                <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" maxZoom={19} />
                
                <Marker position={currentPosition} icon={droneIcon} />
                <Polyline positions={path} color="#00d4ff" weight={4} />

                <MapClickHandler 
                  isDrawing={isDrawing} 
                  isSettingHome={isSettingHome} 
                  onAddWaypoint={handleAddWaypoint} 
                  onSetHome={handleSetHomeClick} 
                 />

{/* Muestra un pin azul básico donde fijaste el Home */}
{homePos && <Marker position={[homePos.lat, homePos.lon]} />}
                
                {waypoints.map((wp, idx) => (
                    <React.Fragment key={idx}>
                        {/* 2. DIBUJA EL PIN O EL CÍRCULO SEGÚN EL BACKEND */}
                        {!wp.color && <Marker position={[wp.lat, wp.lon]} />}
                        
                        {wp.color && (
                            <CircleMarker 
                                center={[wp.lat, wp.lon]} 
                                radius={10} 
                                pathOptions={{ 
                                    color: '#ffffff', 
                                    weight: 2,
                                    fillColor: wp.color, 
                                    fillOpacity: 1 
                                }} 
                            />
                        )}
                    </React.Fragment>
                ))}
                
                {waypoints.length > 0 && (
                    <Polyline 
                        positions={waypoints.map(w => [w.lat, w.lon])} 
                        color="#ff4d4f" 
                        dashArray="5, 5" 
                        weight={3} 
                    />
                )}

                <MapUpdater center={currentPosition} follow={follow} />
            </MapContainer>
        </div>
    );
}