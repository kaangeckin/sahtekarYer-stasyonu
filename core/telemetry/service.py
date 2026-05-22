import time
from PyQt5.QtCore import QThread
from core.events.state_bus import StateBus

class TelemetryService(QThread):
    """
    ORKESTRA ŞEFİ: Telemetri verilerini sağlayıcıdan (provider) alır, 
    gerekirse doğrular (validator) ve StateBus üzerinden UI'a yayınlar.
    """
    def __init__(self, provider, state_bus: StateBus):
        super().__init__()
        self.simulator_provider = provider
        self.serial_provider = None
        self.provider = self.simulator_provider
        self.state_bus = state_bus
        self._running = True
        self._paused = True  # Varsayılan olarak duraklatıldı
        
        # Kalman Filtreleri
        from core.telemetry.processing.kalman import KalmanFilter1D
        self.kalman_altitude = KalmanFilter1D(process_noise=0.1, measurement_noise=100.0, estimated_error=1.0)
        self.kalman_velocity = KalmanFilter1D(process_noise=0.05, measurement_noise=4.0, estimated_error=1.0)
        self.kalman_vertical_velocity = KalmanFilter1D(process_noise=0.05, measurement_noise=1.0, estimated_error=1.0)
        self.kalman_pressure = KalmanFilter1D(process_noise=0.01, measurement_noise=10.0, estimated_error=1.0)
        
        # Sinyal Bağlantıları
        self.state_bus.connect_serial.connect(self.handle_connect_serial)
        self.state_bus.disconnect_serial.connect(self.handle_disconnect_serial)
        self.state_bus.space_pressed.connect(self.handle_space_pressed)

    def handle_connect_serial(self, port, baudrate):
        from core.telemetry.providers.serial_port import SerialPortProvider
        if self.serial_provider:
            self.serial_provider.disconnect()
        self.serial_provider = SerialPortProvider(port, baudrate)
        self.provider = self.serial_provider
        self._paused = False
        print(f"TelemetryService: Gerçek donanıma geçildi ({port} @ {baudrate})")

    def handle_disconnect_serial(self):
        if self.serial_provider:
            self.serial_provider.disconnect()
        self.provider = self.simulator_provider
        self._paused = True
        print("TelemetryService: Seri port bağlantısı kesildi, duraklatıldı.")

    def handle_simulation_command(self, cmd: str):
        if cmd == "start":
            self.provider = self.simulator_provider
            self._paused = False
        elif cmd == "stop":
            self._paused = True
        elif cmd == "clear":
            self._paused = True
            if hasattr(self.simulator_provider, "reset"):
                self.simulator_provider.reset()
            self.kalman_altitude.reset()
            self.kalman_velocity.reset()
            self.kalman_vertical_velocity.reset()
            self.kalman_pressure.reset()
            self.state_bus.telemetry_updated.emit({})

    def handle_space_pressed(self):
        """Space tuşuna basıldığında simülatördeki yönü değiştirir."""
        if hasattr(self.simulator_provider, "toggle_direction"):
            self.simulator_provider.toggle_direction()
            
        # Simülatördeki bu inanılmaz ani değişimin Kalman filtresi tarafından
        # "gürültü" sanılıp 4-5 saniye geciktirilmesini (lag) engellemek için
        # filtreleri sıfırlıyoruz. Böylece UI tam 1 saniyelik geçişi olduğu gibi görür.
        self.kalman_altitude.reset()
        self.kalman_velocity.reset()
        self.kalman_vertical_velocity.reset()
        self.kalman_pressure.reset()

    def run(self):
        while self._running:
            if self._paused:
                time.sleep(0.02)  # 50Hz yüksek frekans
                continue
                
            # Sağlayıcıdan veriyi al
            data = self.provider.read_data()
            
            if data:
                if "altitude" in data:
                    if data["altitude"] is not None:
                        data["altitude_raw"] = data["altitude"]
                        data["altitude_kalman"] = round(self.kalman_altitude.update(data["altitude"]), 1)
                        data["altitude"] = data["altitude_kalman"]
                    else:
                        data["altitude_raw"] = None
                        data["altitude_kalman"] = None
                        data["altitude"] = None
                if "velocity" in data:
                    if data["velocity"] is not None:
                        data["velocity_raw"] = data["velocity"]
                        data["velocity_kalman"] = round(self.kalman_velocity.update(data["velocity"]), 1)
                        data["velocity"] = data["velocity_kalman"]
                    else:
                        data["velocity_raw"] = None
                        data["velocity_kalman"] = None
                        data["velocity"] = None
                if "vertical_velocity" in data:
                    if data["vertical_velocity"] is not None:
                        data["vertical_velocity_raw"] = data["vertical_velocity"]
                        data["vertical_velocity_kalman"] = round(self.kalman_vertical_velocity.update(data["vertical_velocity"]), 1)
                        data["vertical_velocity"] = data["vertical_velocity_kalman"]
                    else:
                        data["vertical_velocity_raw"] = None
                        data["vertical_velocity_kalman"] = None
                        data["vertical_velocity"] = None
                if "pressure" in data:
                    if data["pressure"] is not None:
                        data["pressure_raw"] = data["pressure"]
                        data["pressure_kalman"] = round(self.kalman_pressure.update(data["pressure"]), 1)
                        data["pressure"] = data["pressure_kalman"]
                    else:
                        data["pressure_raw"] = None
                        data["pressure_kalman"] = None
                        data["pressure"] = None
            
                # Veriyi StateBus üzerinden yayınla
                self.state_bus.telemetry_updated.emit(data)
            time.sleep(0.02)  # 50Hz yüksek frekans

    def stop(self):
        self._running = False
        if self.serial_provider:
            self.serial_provider.disconnect()

