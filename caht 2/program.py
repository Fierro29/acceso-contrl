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

        self.num_detection = {
            'helmet' : 0,
            'vest' : 0,
            'face' : 0,
        }
        self.init_tensorflow()
        self.init_network()

    def init_tensorflow(self):
        # self.obj.stringReady.connect(self.string_ready)
        thread = threading.Thread(target = self.obj.update, args=())
        thread.start()


    def init_network(self):
        #self.network.stringReady.connect(self.set_acs)
        networkthread = threading.Thread(target = self.network.start, args=())
        networkthread.start()

    def reset_success(self):
        time.sleep(5)
        print("success_event") 
        self.obj.success = False

    def success(self):
        self.obj.success = True
        self.Opendoor()  
        Thread(target=self.reset_success, args=[]).start()

    def string_ready(self, detected):
        if(len(detected) == 0):
            return

        for raw in detected:
            name = raw.split(": ")
            if self.obj.face_detection.epi_is_actived == True:
                if(name[0] == "vest" or name[0] == "helmet"):
                    self.num_detection[name[0]] = 1

            if self.obj.face_detection.face_is_actived == True:
                if(name[0] == "face" and self.num_detection[name[0]] == 0):
                    self.num_detection[name[0]] = 1
                
        if self.check_success():
            self.success()

        for objs in self.num_detection:
            self.num_detection[objs] = 0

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

    def Opendoor(self):
        if self.ACS!=None:
            self.ACS.OpenDoor(0)

if __name__ == "__main__":
    window = MainWindow()