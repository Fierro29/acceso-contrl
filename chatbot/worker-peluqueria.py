print('importing libraries')
from turtle import delay
import cv2
from dlib import get_frontal_face_detector
from socket import socket, AF_INET, SOCK_STREAM
from threading import Thread

print('init server')
sock = socket(AF_INET, SOCK_STREAM)
server_address = ('127.0.0.1', 8880)
sock.bind(server_address)
sock.listen(1)

detector = get_frontal_face_detector()

class CameraBufferCleanerThread(Thread):
    def __init__(self, camera, name='camera-buffer-cleaner-thread'):
        self.camera = camera
        self.last_frame = None
        super(CameraBufferCleanerThread, self).__init__(name=name)
        self.start()

    def run(self):
        while True:
            _, self.last_frame = self.camera.read()

def variance_of_laplacian(image, quality):
    fm = cv2.Laplacian(image, cv2.CV_64F).var()
    print("QUALITY {}".format(fm))
    if fm < quality:
        return False
    return True

def check_dimensions_face(d_face):
    left = d_face.left()
    top = d_face.top()
    right = d_face.right()
    bottom = d_face.bottom()

    width = right - left
    height = bottom - top
    if width > 180 and height > 180:
        print("las dimensiones de la cara detectada son: {} / {}".format(width,height))
        return True
    return False

def detect_face(img, quality):
    if img is not None:
        dets, scores, idx = detector.run(img, 1, -1)
        print(scores)
        
        for i, d in enumerate(dets):
            # modificar este parametro para ver si detecta cara
            if(scores[i] > 0.35):
                if check_dimensions_face(d):
                    print("Detection {}, score: {}, face_type:{}".format(d, scores[i], idx[i]))
                    if variance_of_laplacian(img, quality):
                        return True
        return False

def read_cap(cap):
    _, frame = cap.read()
    if frame is not None:
        return frame
    return None     

def main():
    print('open cam')
    cap = cv2.VideoCapture(1)
    cap.set(3, 1920)
    cap.set(4, 1080)
    cam_cleaner = CameraBufferCleanerThread(cap)

    while cap.isOpened():
        print('waiting for connection')
        connection, client_address = sock.accept()
        print('accepted')
        try:
            while True:
                data = connection.recv(2048).decode('utf-8')
                print('received {!r}'.format(data))    

                if data:
                    if data == 'face_detection':
                        frame = read_cap(cap)
                        while detect_face(frame, 20) == False:
                            delay(10)
                            frame = read_cap(cap)
                        connection.sendall(bytearray('new face'.encode()))
                else:
                    print('no data from', client_address)
                    break
        finally:
            connection.close()

if __name__ == '__main__':
    main()