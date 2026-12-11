import React from 'react';

export default function DatosPanel({ waypoints }) {
    // Solo mostramos los puntos que el dron ya visitó (los que ya tienen color asignado)
    const puntosVisitados = waypoints.filter(wp => wp.color);

    return (
        <div style={{ padding: '20px', color: '#e5e7eb', height: '100%', overflowY: 'auto' }}>
            <h2>Registro de Muestreo (AXOMETRIC)</h2>
            
            {puntosVisitados.length === 0 ? (
                <div style={{ padding: '20px', background: '#1f2937', borderRadius: '8px', textAlign: 'center' }}>
                    <p>No hay datos recolectados aún. El dron debe llegar a los puntos marcados en el mapa.</p>
                </div>
            ) : (
                <table style={{ width: '100%', borderCollapse: 'collapse', marginTop: '20px', backgroundColor: '#1f2937', borderRadius: '8px', overflow: 'hidden' }}>
                    <thead>
                        <tr style={{ backgroundColor: '#374151', textAlign: 'left', borderBottom: '2px solid #4b5563' }}>
                            <th style={{ padding: '15px' }}>Punto</th>
                            <th style={{ padding: '15px' }}>Coordenadas</th>
                            <th style={{ padding: '15px' }}>pH</th>
                            <th style={{ padding: '15px' }}>Turbidez (NTU)</th>
                            <th style={{ padding: '15px' }}>O₂ Disuelto (mg/L)</th>
                            <th style={{ padding: '15px' }}>Conductividad (µS/cm)</th>
                            <th style={{ padding: '15px' }}>Estado</th>
                        </tr>
                    </thead>
                    <tbody>
                        {puntosVisitados.map((wp, i) => (
                            <tr key={i} style={{ borderBottom: '1px solid #374151' }}>
                                <td style={{ padding: '15px', fontWeight: 'bold' }}>#{i + 1}</td>
                                <td style={{ padding: '15px' }}>{wp.lat.toFixed(5)}, {wp.lon.toFixed(5)}</td>
                                <td style={{ padding: '15px' }}>{wp.sensorData?.ph}</td>
                                <td style={{ padding: '15px' }}>{wp.sensorData?.turbidez}</td>
                                <td style={{ padding: '15px' }}>{wp.sensorData?.oxigeno}</td>
                                <td style={{ padding: '15px' }}>{wp.sensorData?.conductividad}</td>
                                <td style={{ padding: '15px' }}>
                                    <span style={{ 
                                        backgroundColor: wp.color, 
                                        padding: '6px 12px', 
                                        borderRadius: '20px',
                                        color: wp.color === '#eab308' ? '#000' : '#fff', // Texto negro si es amarillo
                                        fontWeight: 'bold',
                                        fontSize: '0.85rem'
                                    }}>
                                        {wp.color === '#22c55e' ? 'ÓPTIMO' : wp.color === '#eab308' ? 'PRECAUCIÓN' : 'PELIGRO'}
                                    </span>
                                </td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            )}
        </div>
    );
}