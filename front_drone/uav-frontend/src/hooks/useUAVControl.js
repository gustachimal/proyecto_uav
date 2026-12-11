import { useEffect, useRef, useState } from "react";
import io from "socket.io-client";

export default function useUAVControl() {
    const socketRef = useRef(null);
    const [ack, setAck] = useState(null);

    useEffect(() => {
        const token = localStorage.getItem("uav_token"); 

        // 1. EL SECRETO ESTÁ AQUÍ: Agregar '/control' directamente al final de la URL
        const controlSocket = io('http://localhost:5000/control', { 
            path: '/socket.io',
            transports: ['polling'],
            auth: { token: token } 
        });
        
        socketRef.current = controlSocket;

        controlSocket.on('control.ack', (response) => {
            setAck(response);
            console.log("Respuesta del dron:", response);
        });

        // 2. Si el token es inválido o expiró, te avisará aquí
        controlSocket.on('connect_error', (err) => {
            console.error("Fallo de autorización en el backend:", err.message);
        });

        // 3. Limpiamos el socket correcto al cerrar
        return () => controlSocket.disconnect();
    }, []);

    const sendCommand = (action, params = {}) => {
        if (socketRef.current) {
            console.log(`Enviando a /control -> Acción: ${action}`, params); 
            socketRef.current.emit("control.command", { action, params });
        } else {
            console.error("Fallo: El socket no se ha conectado.");
        }
    };

    return { sendCommand, ack };
}