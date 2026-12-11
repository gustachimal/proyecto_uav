from __future__ import annotations

import threading
import collections
import collections.abc
collections.MutableMapping = collections.abc.MutableMapping
from typing import Any
import asyncio # <--- NUEVA IMPORTACIÓN

from dronekit import connect, VehicleMode, Command, LocationGlobal
# ... resto de tus importaciones
from pymavlink import mavutil

from app.core.config import settings
from app.repositories import events, missions


class UAVService:

    
    def __init__(self):
        self._lock = threading.Lock()
        self.active_mission_id: int | None = None
        self.vehicle = None
        self.mode = "STANDBY"
        
        # NUEVO: Estado para rastrear la misión actual
        self.current_waypoints = []
        self.visited_waypoints = set()
        # Lógica de conexión a Mission Planner/SITL
        if settings.telemetry_provider == "dronekit":
            print(f"Intentando conectar a Mission Planner en: {settings.connection_string}...")
            self.vehicle = connect(settings.connection_string, wait_ready=True)
            print("¡Conexión MAVLink exitosa!")
        else:
            # Estado simulado de respaldo
            self.armed = False
            self.mode = "STANDBY"
            self.connection_state = "simulated"

    def status(self) -> dict[str, Any]:
        with self._lock:
            active = missions.get_active_mission()
            
            # Si el vehículo físico/SITL está conectado
            if self.vehicle:
                return {
                    "armed": self.vehicle.armed,
                    "mode": self.vehicle.mode.name,
                    "connection_state": "connected",
                    "active_mission_id": self.active_mission_id or (active["id"] if active else None),
                    "mission": "ACTIVA" if active else "INACTIVA",
                }
            
            # Si no hay vehículo, regresamos los datos simulados
            return {
                "armed": getattr(self, 'armed', False),
                "mode": getattr(self, 'mode', 'STANDBY'),
                "connection_state": "simulated",
                "active_mission_id": self.active_mission_id or (active["id"] if active else None),
                "mission": "ACTIVA" if active else "INACTIVA",
            }
    def arm(self) -> dict[str, Any]:
        with self._lock:
            if self.vehicle:
                # 1. Cambiar a modo GUIDED (requerido por ArduPilot para armar por software)
                self.vehicle.mode = VehicleMode("GUIDED")
                # 2. Enviar la orden de armado al dron físico/simulado
                self.vehicle.armed = True
            else:
                # Lógica para el modo simulado sin conexión
                self.armed = True
                self.mode = self.mode if self.mode != "STANDBY" else "GUIDED"
                
        events.log_event("uav.control", "UAV armado", {"action": "arm"})
        return {"ok": True, "message": "UAV armado correctamente", "state": self.status()}

    def disarm(self) -> dict[str, Any]:
        with self._lock:
            if self.vehicle:
                # Enviar orden de desarmado por DroneKit
                self.vehicle.armed = False
            else:
                self.armed = False
                
        events.log_event("uav.control", "UAV desarmado", {"action": "disarm"})
        return {"ok": True, "message": "UAV desarmado correctamente", "state": self.status()}

    def set_mode(self, mode: str) -> dict[str, Any]:
        clean_mode = str(mode).strip().upper()
        if not clean_mode:
            return {"ok": False, "message": "Modo requerido"}
            
        with self._lock:
            if self.vehicle:
                # Cambiar el modo directamente en DroneKit
                self.vehicle.mode = VehicleMode(clean_mode)
            else:
                self.mode = clean_mode
                
        events.log_event("uav.control", f"Modo cambiado a {clean_mode}", {"action": "mode", "mode": clean_mode})
        return {"ok": True, "message": f"Modo cambiado a {clean_mode}", "state": self.status()}

    def mission_start(self, name: str = "Misión automática", waypoints: list = None) -> dict[str, Any]:
        active = missions.get_active_mission()
        mission_id = int(active["id"]) if active else missions.create_mission(name)
        
        with self._lock:
            self.active_mission_id = mission_id
            
            # Si hay un vehículo conectado y hay puntos enviados desde React
            if self.vehicle and waypoints:
                try:
                    import time
                    cmds = self.vehicle.commands
                    print("Sincronizando y limpiando comandos previos en el UAV...")
                    cmds.download()
                    cmds.wait_ready()
                    cmds.clear()


                    self.current_waypoints = waypoints
                    self.visited_waypoints.clear()
                    # --- 1. GENERAR LA RUTINA POR CADA WAYPOINT ---
                    for wp in waypoints:
                        lat = float(wp.lat if hasattr(wp, 'lat') else wp['lat'])
                        lon = float(wp.lon if hasattr(wp, 'lon') else wp['lon'])
                        
                        # A. Moverse al punto manteniéndose a 6 metros de altura
                        cmds.add(Command(0, 0, 0, mavutil.mavlink.MAV_FRAME_GLOBAL_RELATIVE_ALT,
                                         mavutil.mavlink.MAV_CMD_NAV_WAYPOINT, 0, 0, 
                                         0, 0, 0, 0, lat, lon, 6.0))

                        # B. Bajar a 3 metros en ese mismo punto y esperar 3 segundos
                        cmds.add(Command(0, 0, 0, mavutil.mavlink.MAV_FRAME_GLOBAL_RELATIVE_ALT,
                                         mavutil.mavlink.MAV_CMD_NAV_WAYPOINT, 0, 0, 
                                         3.0, 0, 0, 0, lat, lon, 3.0))

                        # C. Subir nuevamente a 6 metros antes de avanzar al siguiente punto
                        cmds.add(Command(0, 0, 0, mavutil.mavlink.MAV_FRAME_GLOBAL_RELATIVE_ALT,
                                         mavutil.mavlink.MAV_CMD_NAV_WAYPOINT, 0, 0, 
                                         0, 0, 0, 0, lat, lon, 6.0))
                    
                    # --- 2. COMANDO FINAL: VOLVER A CASA Y ATERRIZAR ---
                    cmds.add(Command(0, 0, 0, mavutil.mavlink.MAV_FRAME_GLOBAL_RELATIVE_ALT,
                                     mavutil.mavlink.MAV_CMD_NAV_RETURN_TO_LAUNCH, 0, 0, 
                                     0, 0, 0, 0, 0, 0, 0))

                    print("Subiendo comandos de muestreo al UAV...")
                    cmds.upload()
                    time.sleep(1)
                    
                    # --- 3. DESPEGUE FIJO Y SEGURO ---
                    print("Cambiando a modo GUIDED para preparar el despegue...")
                    self.vehicle.mode = VehicleMode("GUIDED")
                    time.sleep(1)
                    
                    if not self.vehicle.is_armable:
                        print("ADVERTENCIA: El dron no es armable (Falta GPS o Pre-Arm falló).")
                    else:
                        print("Armando motores...")
                        self.vehicle.armed = True
                        time.sleep(2)
                        
                        if self.vehicle.armed:
                            print("¡Dron armado! Forzando elevación inicial a 6m...")
                            # Forzamos físicamente al dron a elevarse ANTES de darle la misión
                            self.vehicle.simple_takeoff(6.0)
                            
                            # CRÍTICO: Le damos 6 segundos para que despegue del suelo.
                            # Si pasa a AUTO tocando el piso, se bloquea y se desarma de nuevo.
                            time.sleep(6) 
                            
                            print("Dron en el aire. Cambiando a AUTO para iniciar el recorrido...")
                            self.vehicle.mode = VehicleMode("AUTO")
                        else:
                            print("El dron rechazó el armado de motores.")

                except Exception as e:
                    return {"ok": False, "message": f"Error inyectando misión en DroneKit: {str(e)}"}
            else:
                self.mode = "AUTO"
                self.armed = True
                
        events.log_event("uav.control", f"Misión '{name}' con subrutinas de altura iniciada", {"action": "mission_start", "mission_id": mission_id})
        return {"ok": True, "message": "Secuencia de vuelo cargada y ejecutándose", "mission_id": mission_id, "state": self.status()}

    def mission_stop(self, mission_id: int | None = None) -> dict[str, Any]:
        active = missions.get_active_mission()
        target_id = mission_id or (int(active["id"]) if active else None)
        if not target_id:
            return {"ok": False, "message": "No hay misión activa"}
        ok = missions.stop_mission(target_id)
        if ok:
            with self._lock:
                if self.active_mission_id == target_id:
                    self.active_mission_id = None
                self.mode = "LOITER"
            events.log_event("uav.control", "Misión detenida", {"action": "mission_stop", "mission_id": target_id})
            return {"ok": True, "message": "Misión detenida", "mission_id": target_id, "state": self.status()}
        return {"ok": False, "message": "Misión no encontrada o ya finalizada"}
    
    def simular_lectura_sensores(self):
        import random
        colores = ['#ef4444', '#eab308', '#22c55e']
        color = random.choice(colores)
        
        # Generar valores en base al color simulando la lectura en el agua
        if color == '#22c55e':
            datos = {"ph": round(random.uniform(6.5, 8.5), 2), "turbidez": round(random.uniform(0, 5), 2), "oxigeno": round(random.uniform(7.0, 10.0), 2), "conductividad": round(random.uniform(50, 500), 2)}
        elif color == '#eab308':
            datos = {"ph": round(random.uniform(5.5, 6.4), 2), "turbidez": round(random.uniform(5.1, 50), 2), "oxigeno": round(random.uniform(4.0, 6.9), 2), "conductividad": round(random.uniform(501, 1000), 2)}
        else:
            datos = {"ph": round(random.uniform(2.0, 5.4), 2), "turbidez": round(random.uniform(51, 100), 2), "oxigeno": round(random.uniform(0.1, 3.9), 2), "conductividad": round(random.uniform(1001, 2000), 2)}
            
        return color, datos

    def set_home(self, lat: float, lon: float, alt: float = 0.0) -> dict[str, Any]:
        with self._lock:
            if self.vehicle:
                try:
                    # Descargamos los comandos actuales primero
                    cmds = self.vehicle.commands
                    cmds.download()
                    cmds.wait_ready()
                    
                    # Inyectamos la nueva coordenada global
                    new_home = LocationGlobal(lat, lon, alt)
                    self.vehicle.home_location = new_home
                except Exception as e:
                    return {"ok": False, "message": f"Error seteando Home: {str(e)}"}
            else:
                self.connection_state = "simulated_home_set"
                
        events.log_event("uav.control", f"Home manual: {lat}, {lon}", {"action": "set_home"})
        return {"ok": True, "message": "Punto HOME establecido correctamente", "state": self.status()}

    def return_to_launch(self) -> dict[str, Any]:
        with self._lock:
            if self.vehicle:
                self.vehicle.mode = VehicleMode("RTL")
            else:
                self.mode = "RTL"
                
        events.log_event("uav.control", "Regresando a casa (RTL)", {"action": "rtl"})
        return {"ok": True, "message": "Modo RTL activado: Regresando a casa", "state": self.status()}

    

    async def telemetry_loop(self, sio):
        while True:
            if self.vehicle:
                try:
                    lat = self.vehicle.location.global_relative_frame.lat
                    lon = self.vehicle.location.global_relative_frame.lon
                    alt = self.vehicle.location.global_relative_frame.alt
                    heading = self.vehicle.heading
                    
                    if lat is not None and lon is not None:
                        # 1. RADAR EN EL BACKEND
                        if hasattr(self, 'current_waypoints') and self.current_waypoints:
                            THRESHOLD = 0.00005
                            for idx, wp in enumerate(self.current_waypoints):
                                if idx not in self.visited_waypoints:
                                    wp_lat = float(wp.lat if hasattr(wp, 'lat') else wp['lat'])
                                    wp_lon = float(wp.lon if hasattr(wp, 'lon') else wp['lon'])
                                    
                                    # Si el dron entra al radio de la coordenada
                                    if abs(wp_lat - lat) < THRESHOLD and abs(wp_lon - lon) < THRESHOLD:
                                        color, sensores = self.simular_lectura_sensores()
                                        self.visited_waypoints.add(idx)
                                        
                                        # Emitimos la lectura como si el dron la acabara de enviar
                                        await sio.emit('sensor.reading', {
                                            "wp_index": idx,
                                            "color": color,
                                            "sensorData": sensores
                                        }, namespace="/telemetry")

                        # 2. EMITIR TELEMETRÍA NORMAL
                        telemetry_data = {
                            "lat": lat, "lon": lon, "alt": alt, "heading": heading,
                            "battery": self.vehicle.battery.level if self.vehicle.battery else None,
                            "mode": self.vehicle.mode.name, "armed": self.vehicle.armed
                        }
                        await sio.emit('telemetry.update', telemetry_data, namespace="/telemetry")
                except Exception as e:
                    print(f"Error temporal leyendo telemetría: {e}")
                    
            await asyncio.sleep(0.5)


uav_service = UAVService()