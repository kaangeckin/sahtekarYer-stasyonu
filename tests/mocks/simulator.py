import math
import random
from datetime import datetime

class TelemetrySimulatorProvider:
    """Geliştirme aşaması için sahte veri üretir (Arayüz tabanlı tasarıma uygun).
    
    Space tuşu ile tam kontrol:
      - Başlangıç: İrtifa 3-6m, basınç ~1012 hPa, sistem bekleme modunda.
      - 1. Space: İrtifa → 3350-3400m'ye 1 saniyede çıkar, basınç düşer.
      - 2. Space: İrtifa → başlangıç değerine 1 saniyede iner, basınç artar.
      - Her Space basımında yön değişir (toggle).
    """
    
    def __init__(self):
        self.step_counter = 0
        self.reset()

    def reset(self):
        """Simülatörü başlangıç durumuna sıfırlar."""
        self.h_start = random.uniform(3.0, 6.0)        # Başlangıç irtifası (3-6m)
        self.h_target = random.uniform(3350.0, 3400.0)  # Hedef irtifa (3350-3400m)
        self.alt = self.h_start                          # Mevcut irtifa
        self.phase = "idle"                              # idle / climbing / descending
        self.transition_from = self.h_start              # Geçiş başlangıç noktası
        self.transition_to = self.h_target               # Geçiş bitiş noktası
        self.transition_progress = 0.0                   # 0.0 → 1.0 (1.5 saniye)
        self.press_drift = -1.0                          # Basıncın 1010-1012 arası gezmesi için
        self.paket_no = 0
        print(f"[SIMÜLATÖR] Sıfırlandı. Başlangıç irtifası: {self.h_start:.1f} m, hedef: {self.h_target:.1f} m")

    def toggle_direction(self):
        """Space tuşuna basıldığında değerlerin ivmeli (kübik) değişimi başlar."""
        if self.phase == "idle" or self.phase == "descending":
            self.transition_from = self.alt
            self.transition_to = self.h_target
            self.transition_progress = 0.0
            self.phase = "climbing"
            print(f"[SIMÜLATÖR] SPACE → TIRMANMA: {self.alt:.1f} m → {self.h_target:.1f} m (1.5 saniye, Roket İvmelenmesi)")
        else:
            self.transition_from = self.alt
            self.transition_to = self.h_start
            self.transition_progress = 0.0
            self.phase = "descending"
            print(f"[SIMÜLATÖR] SPACE → İNİŞ: {self.alt:.1f} m → {self.h_start:.1f} m (1.5 saniye, Roket İvmelenmesi)")
            
    def read_data(self) -> dict:
        """Her 100ms'de bir çağrılır. İrtifa ve basınç verisi üretir."""
        
        # ── İrtifa hesaplama ──
        is_stable = (self.phase == "idle") or (self.transition_progress >= 1.0)
        
        if self.phase == "climbing" or self.phase == "descending":
            if self.transition_progress < 1.0:
                # Yüksek frekans: 50Hz (0.02s). 1.5 saniye toplam süre = 75 adım.
                self.transition_progress += 0.02 / 1.5
                if self.transition_progress >= 1.0:
                    self.transition_progress = 1.0
                
                # Gerçek roket kalkışı / Anti-gravity ivmelenmesi:
                ease = self.transition_progress ** 3
                self.alt = self.transition_from + (self.transition_to - self.transition_from) * ease
            else:
                # Geçiş bitti (tepede veya tabanda bekleme)
                if self.phase == "climbing":
                    self.alt += random.uniform(-0.15, 0.15)
                    self.alt = max(self.transition_to - 3.0, min(self.transition_to + 3.0, self.alt))
                    self.h_target = self.alt  # Senkronize tut
                else:
                    self.alt += random.uniform(-0.15, 0.15)
                    self.alt = max(3.0, min(6.0, self.alt))
                    self.h_start = self.alt
            
        elif self.phase == "idle":
            # Başlangıçta bekleme
            self.alt += random.uniform(-0.15, 0.15)
            self.alt = max(3.0, min(6.0, self.alt))
            self.h_start = self.alt  # Bir sonraki inişin hedefi senkronize kalsın
            
        alt = self.alt

        # ── Basınç hesaplama (Barometrik Formül) ──
        P0 = 1012.0      # başlangıç basıncı (hPa)
        T0 = 289.843     # sıcaklık sabiti (Kelvin) - 1372.1m'de 858.7 hPa elde etmek için kalibre edildi
        g = 9.80665      # yerçekimi ivmesi (m/s²)
        M = 0.0289644    # havanın molar kütlesi (kg/mol)
        R = 8.3144598    # gaz sabiti (J/(mol·K))
        L = 0.0065       # sıcaklık düşüş katsayısı (K/m)
        
        exponent = (g * M) / (R * L)
        
        # 3 noktayı tam oturtmak için sanal irtifa eşlemesi:
        # alt = 970.0   -> h_virtual = 0.0           -> P = 1012.0
        # alt = 1372.1  -> h_virtual = 1372.1        -> P = 858.7
        # alt = 3300.0  -> h_virtual = 3400.373448   -> P = 667.0
        if alt <= 1372.1:
            h_virtual = (alt - 970.0) * (1372.1 / (1372.1 - 970.0))
        else:
            h_virtual = 1372.1 + (alt - 1372.1) * ((3400.373448 - 1372.1) / (3300.0 - 1372.1))
            
        if h_virtual < 0.0:
            h_virtual = 0.0
            
        press = P0 * (1.0 - (L * h_virtual) / T0) ** exponent
        
        # Basıncın gezinmesi (titremesi)
        if is_stable:
            self.press_drift += random.uniform(-0.05, 0.05)
            if self.phase == "climbing":
                self.press_drift = max(-2.0, min(2.0, self.press_drift))
            else:
                self.press_drift = max(-2.0, min(0.0, self.press_drift))
        else:
            # Roket uçuşa geçince drift'i yavaşça sıfırlayarak formülü saf haliyle uygula
            self.press_drift *= 0.95
            
        press += self.press_drift
        
        # Ekrana aralıklı olarak göster (her 25 adımda = 0.5 saniye)
        if self.step_counter % 25 == 0:
            phase_text = {"idle": "BEKLEME", "climbing": "TIRMANMA", "descending": "İNİŞ"}
            print(f"[BAROMETRİK] Faz: {phase_text.get(self.phase, '?')} | İrtifa: {alt:.1f} m -> Basınç: {press:.1f} hPa")
            
        self.step_counter += 1
        self.paket_no += 1
        
        return {
            "velocity":          None,
            "altitude":          round(alt, 1),
            "accel_x":           None,
            "accel_y":           None,
            "accel_z":           None,
            "temperature":       None,
            "pressure":          round(press, 1),
            "latitude":          None,
            "longitude":         None,
            "sinyal_gücü":       None,
            "paket_no":          self.paket_no,
            "paket_kaybi":       None,
            "vertical_velocity": None,
            "gyro_x":            None,
            "gyro_y":            None,
            "gyro_z":            None,
            "timestamp":         datetime.now().strftime("%H:%M:%S.%f")[:-3],
        }
