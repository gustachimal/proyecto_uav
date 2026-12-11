import React, { useEffect, useState } from 'react';
import { Line } from 'react-chartjs-2';
import 'chart.js/auto';

export default function MetricsPanel({ telemetryData }) {
    const [chartData, setChartData] = useState({
        labels: [],
        datasets: [
            { label: 'Voltaje', data: [], borderColor: '#00d4ff', borderWidth: 2 },
            { label: 'Corriente', data: [], borderColor: '#ff4d4f', borderWidth: 2 }
        ]
    });

    useEffect(() => {
        if (!telemetryData) return;

        const time = new Date().toLocaleTimeString();
        setChartData(prev => {
            const newLabels = [...prev.labels, time].slice(-40); 
            
            // Aquí está la corrección aplicada: usamos [0] y [1] para acceder a cada línea
            const newVolt = [...prev.datasets[0].data, telemetryData.voltage || 0].slice(-40);
            const newCurr = [...prev.datasets[1].data, telemetryData.current || 0].slice(-40);

            return {
                labels: newLabels,
                datasets: [
                    { ...prev.datasets[0], data: newVolt },
                    { ...prev.datasets[1], data: newCurr }
                ]
            };
        });
    }, [telemetryData]);

    return (
        <section className="card">
            <h3>Métricas</h3>
            <div className="data-grid">
                <div>Altitud<br/><span className="data">{Number(telemetryData?.alt || 0).toFixed(2)}</span></div>
                <div>Modo<br/><span className="data">{telemetryData?.mode || '---'}</span></div>
                
            </div>
            
        </section>
    );
}