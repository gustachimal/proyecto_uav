import { useState, useEffect, useRef } from "react";
import io from "socket.io-client";

export default function useTelemetry() {
    const [data, setData] = useState(null);
    const [connected, setConnected] = useState(false);
    const [sensorEvent, setSensorEvent] = useState(null); // Nuestro nuevo estado
    const socketRef = useRef(null);

    useEffect(() => {
        const s = io('/telemetry', { transports: ['polling'] });
        socketRef.current = s;

        s.on('connect', () => setConnected(true));
        s.on('disconnect', () => setConnected(false));
        s.on('telemetry.update', (incomingData) => setData(incomingData));
        
        // ESCUCHAR LECTURAS DE AGUA DEL BACKEND
        s.on('sensor.reading', (reading) => setSensorEvent(reading));

        return () => s.disconnect();
    }, []);

    // Exportamos todo para que App.jsx lo reciba
    return { data, connected, sensorEvent }; 
}