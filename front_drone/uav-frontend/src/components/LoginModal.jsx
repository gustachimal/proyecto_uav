import React, { useState } from 'react';

export default function LoginModal({ setToken }) {
    const [user, setUser] = useState('');
    const [pass, setPass] = useState('');
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(false);

    const handleLogin = async (e) => {
        e.preventDefault(); // Evita que la página se recargue al enviar el formulario
        if (!user || !pass) return setError('Usuario y contraseña requeridos');
        
        setLoading(true);
        setError('');
        
        try {
            const res = await fetch('http://localhost:5000/api/auth/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username: user, password: pass })
            });
            const data = await res.json();
            
            if (data.ok && data.token) {
                localStorage.setItem('uav_token', data.token);
                setToken(data.token);
            } else {
                setError(data.error || 'Credenciales inválidas');
            }
        } catch (err) {
            setError('Error de red al iniciar sesión');
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="login-screen-container">
            <header className="top-bar">
                <div className="logo-container">
                    <div className="water-drop"></div>
                    <h1>AXOMETRIC</h1>
                </div>
            </header>

            <main className="login-wrapper">
                <div className="login-card-outer">
                    <div className="login-card-inner">
                        <div className="badge-title">
                            <h2>Inicio de Sesión</h2>
                        </div>

                        <form className="login-form" onSubmit={handleLogin}>
                            <div className="input-group">
                                <label htmlFor="username">USUARIO</label>
                                <input 
                                    type="text" 
                                    id="username" 
                                    value={user}
                                    onChange={e => setUser(e.target.value)}
                                    disabled={loading}
                                />
                            </div>
                            
                            <div className="input-group">
                                <label htmlFor="password">CONTRASEÑA</label>
                                <input 
                                    type="password" 
                                    id="password" 
                                    value={pass}
                                    onChange={e => setPass(e.target.value)}
                                    disabled={loading}
                                />
                            </div>
                            
                            {error && <div style={{ color: '#ff4d4f', fontSize: '13px', textAlign: 'center', fontWeight: 'bold' }}>{error}</div>}

                            <button type="submit" className="btn-submit" disabled={loading}>
                                {loading ? 'INICIANDO...' : 'INICIAR SESIÓN'}
                            </button>
                            
                            <div className="checkbox-group">
                                <input type="checkbox" id="remember" defaultChecked />
                                <label htmlFor="remember">Recordarme</label>
                            </div>
                        </form>
                    </div>
                </div>
            </main>
        </div>
    );
}