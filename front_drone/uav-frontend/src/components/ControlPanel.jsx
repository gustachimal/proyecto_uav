import React, { useState } from 'react';

export default function ControlPanel({ token }) {
    const [message, setMessage] = useState('Esperando comandos...');
    
    // Función centralizada para llamar a tu API en el puerto 5000
    const sendCommand = async (endpoint, body = null) => {
        if (!token) {
            setMessage('Error: Debes iniciar sesión primero.');
            return;
        }

        try {
            // AQUÍ ESTÁ LA CLAVE: Usamos http://localhost:5000 explícitamente
            const res = await fetch(`http://localhost:5000${endpoint}`, {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${token}`,
                    'Content-Type': 'application/json'
                },
                body: body ? JSON.stringify(body) : null
            });

            const data = await res.json();
            
            if (!res.ok) {
                throw new Error(data.message || 'Error en la solicitud');
            }
            
            setMessage(data.message || 'Comando ejecutado con éxito');
        } catch (error) {
            setMessage(`Error: ${error.message}`);
        }
    };

    return (
        <section className="card">
            <h3>Controles</h3>
            <div className="control-grid">
             <button 
                    className="btn danger" 
                    disabled={!token} 
                    onClick={() => sendCommand('/api/uav/rtl')}style={{ backgroundColor: '#4f46e5', color: 'white' }}
                >
                    GO HOME (RTL)
                </button>   
               
                
            </div>
            <div className="small" style={{ marginTop: '8px', color: '#9ca3af' }}>{message}</div>
        </section>
    );
}