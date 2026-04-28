import workerFuturito
import CustomNetwork
import os
import time
import threading
from threading import Thread


class MainWindow():
    def __init__(self, *args, **kwargs):
        self.obj = workerFuturito.Worker(self)
        self.network = CustomNetwork.CustomNetwork("tcp:8001", self)
        self.ACS = None  # ✅ Inicialización explícita para evitar AttributeError

        self.num_detection = {
            'helmet': 0,
            'vest': 0,
            'face': 0,
        }
        self.init_tensorflow()
        self.init_network()

    def init_tensorflow(self):
        thread = threading.Thread(target=self.obj.update, args=(), daemon=True)  # ✅ daemon=True
        thread.start()

    def init_network(self):
        network_thread = threading.Thread(target=self.network.start, args=(), daemon=True)  # ✅ daemon=True
        network_thread.start()

    def reset_success(self):
        time.sleep(5)
        print("success_event")
        self.obj.success = False

    def success(self):
        self.obj.success = True
        self.open_door()  # ✅ Renombrado a snake_case (PEP 8)
        Thread(target=self.reset_success, args=(), daemon=True).start()  # ✅ args=() y daemon=True

    def string_ready(self, detected):
        if not detected:  # ✅ Forma pythónica de verificar lista vacía
            return

        for raw in detected:
            parts = raw.split(": ")  # ✅ Renombrado a 'parts' para mayor claridad
            if len(parts) < 1:
                continue  # ✅ Evita IndexError si el formato es inesperado

            name = parts[0]

            if self.obj.face_detection.epi_is_actived:  # ✅ Sin comparación explícita == True
                if name in ("vest", "helmet"):
                    self.num_detection[name] = 1

            if self.obj.face_detection.face_is_actived:
                if name == "face" and self.num_detection[name] == 0:
                    self.num_detection[name] = 1

        if self.check_success():
            self.success()

        for key in self.num_detection:  # ✅ Renombrado 'objs' a 'key' para mayor claridad
            self.num_detection[key] = 0

    def check_success(self):
        if self.num_detection["helmet"] > 0 and self.num_detection["vest"] > 0:
            self.obj.send_message_unity("Epis")
            return True

        if self.num_detection["face"] > 0:
            self.obj.send_message_unity("Cara")
            return True

        return False

    def set_acs(self, ACS):
        self.ACS = ACS

    def open_door(self):  # ✅ Renombrado de Opendoor a open_door (PEP 8)
        if self.ACS is not None:  # ✅ Uso de 'is not None' en lugar de '!= None'
            self.ACS.OpenDoor(0)


if __name__ == "__main__":
    window = MainWindow()
    