from tkinter import ttk
from PIL import ImageFont, ImageDraw, Image
import os
from tensorflow import saved_model, convert_to_tensor, newaxis
from object_detection.utils import label_map_util
from object_detection.utils import visualization_utils as viz_utils
import cv2 
import numpy as np
from deepface.detectors import FaceDetector
from deepface.DeepFace import find, extract_faces
from shutil import copyfile
from threading import Thread, Timer
import threading 
import time

from dlib import get_frontal_face_detector
from socket import socket, AF_INET, SOCK_STREAM

MODEL_EPI_V2 = 'my_ssd_mobnet_v1' 
LABEL_MAP_V2 = 'label_map_v2.pbtxt'

face_cascade = cv2.CascadeClassifier('cascade.xml')

xmlTemplate = """<annotation>
	<folder>%(folder)s</folder>
	<filename>%(filename)s</filename>
	<path>D:\Escritorio\Mediapipe\tf\env-gpu-tf2\TFODCourse\Tensorflow\%(filename)s</path>
	<source>
		<database>Unknown</database>
	</source>
	<size>
		<width>%(width)s</width>
		<height>%(height)s</height>
		<depth>3</depth>
	</size>
	<segmented>0</segmented>"""

objtemplate = """
	<object>
		<name>%(objname)s</name>
		<pose>Unspecified</pose>
		<truncated>0</truncated>
		<difficult>0</difficult>
		<bndbox>
			<xmin>%(xmin)s</xmin>
			<ymin>%(ymin)s</ymin>
			<xmax>%(xmax)s</xmax>
			<ymax>%(ymax)s</ymaxll 
		</bndbox>
	</object>
"""

endtemplate = "</annotation>"

paths = {
    'ANNOTATION_PATH': os.path.join('Tensorflow', 'workspace','annotations'),
    'OUTPUT_EPIV2_PATH' : os.path.join('Tensorflow', 'workspace','models',MODEL_EPI_V2, 'export')
}

files = {
    'LABELMAP_EPIV2': os.path.join(paths['ANNOTATION_PATH'], LABEL_MAP_V2)
}

metrics = ["cosine", "euclidean", "euclidean_l2"]
backends = ['opencv', 'ssd', 'dlib', 'mtcnn', 'retinaface', 'mediapipe']
models = ["VGG-Face", "Facenet512", "OpenFace", "DeepFace", "DeepID", "Dlib", "ArcFace"]

category_index_v2 = label_map_util.create_category_index_from_labelmap(files['LABELMAP_EPIV2'])

print("load models")
detect_fn_epiv2 = saved_model.load(os.path.join(paths['OUTPUT_EPIV2_PATH'], 'saved_model'))

class CameraBufferCleanerThread(Thread):
    def __init__(self, camera, name='camera-buffer-cleaner-thread'):
        self.camera = camera
        self.last_frame = None
        super(CameraBufferCleanerThread, self).__init__(name=name)
        self.start()

    def run(self):
        while True:
            ret, self.last_frame = self.camera.read()

class Worker():
    name = ""
    waiting = True
    success = False
    detected_v2=[]
    is_coping_image = False

    fontpath = "./arial.ttf"  
    cap = ""  
    image_np_with_detections =""

    font = ImageFont.truetype(fontpath, 30)
    

    def __init__(self, program):
        super(Worker, self).__init__()
        self.program = program
        self.face_detection = ""

    def reset_waiting(self):
        print("reset waiting")
        self.waiting = True


    def update(self):
        print("open cap")
        self.update_db()

        self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        self.cap.set(3, 600)
        self.cap.set(4, 425)

        # Establece la nueva posición de la cámara dentro de la ventana de self.captura
        #self.cap.set(cv2.self.cap_PROP_POS_X, 100)
        #self.cap.set(cv2.self.cap_PROP_POS_Y, 500)
        cam_cleaner = CameraBufferCleanerThread(self.cap)
        print("cap is open")

        self.face_detection = FaceDetection(self.cap, self)
        thread = threading.Thread(target = self.face_detection.main, args=())
        thread.start()

        while self.cap.isOpened() :
            if(self.success == False):
                _, self.frame = self.cap.read()

                if(self.waiting == True):
                    gray = cv2.cvtColor(self.frame, cv2.COLOR_BGR2GRAY)
                    faces = face_cascade.detectMultiScale(gray, 1.1, 4)
                    if(len(faces) > 0):
                        self.waiting = False
                        t = Timer(20, self.reset_waiting, args=None, kwargs=None)
                        t.start()

                detected = self.analyz_vector(self.frame)
                # array de objetos detectados
                # self.stringReady.emit(detected)
                self.program.string_ready(detected)
                if cv2.waitKey(10) & 0xFF == ord('q'):
                    self.cap.release()
                    cv2.destroyAllWindows()
                    break

    def convert_image_to_tensor(self, img):
        input_tensor = convert_to_tensor(img)
        input_tensor = input_tensor[newaxis, ...]
        input_tensor = input_tensor[:, :, :, :3]

        return input_tensor

    def prepare_detections(self, detections):
        num_detections = int(detections.pop('num_detections'))
        detections = {key: value[0, :num_detections].numpy()
                for key, value in detections.items()}
        detections['num_detections'] = num_detections

        detections['detection_classes'] = detections['detection_classes'].astype(np.int64)
        return detections

    def face_register(self, img, name):
        copyfile(img, 'db/' + name + '.jpg')

    def send_message_unity(self, message):
        self.face_detection.send_message_unity(message)

    def save_frame(self):

        detector = FaceDetector.build_model("mtcnn") #set opencv, ssd, dlib, mtcnn or retinaface

        # ///obj = FaceDetector.detect_face(detector, "mtcnn", self.frame)
        obj = extract_faces(self.frame, (224, 224), "opencv", False, True, False)
        isDetected = False

        if len(obj) > 0:
            for  face in obj:    
                region = face["facial_area"]
                regionImg = self.frame[region["y"]:region["y"]+region["h"], region["x"]:region["x"]+region["w"]]

                print("start face recognition")
                txt = self.face_recognition(regionImg)
                if txt == '':   
                    cv2.imwrite("db/tmp.jpg", regionImg)
                    isDetected = True                      

        return isDetected
    
    def update_db(self):
        if os.path.exists('db/tmp.jpg'):
            os.remove('db/tmp.jpg')
            
        if os.path.exists('db/representations_facenet512.pkl'):
            os.remove('db/representations_facenet512.pkl')

    def multiple_face_recognition(self, image_np_with_detections):
        detector = FaceDetector.build_model("mtcnn") #set opencv, ssd, dlib, mtcnn or retinaface

        #obj = FaceDetector.detect_face(detector, "mtcnn", self.image_np_with_detections)
        obj = extract_faces(self.frame, (224, 224), "opencv", False, True, False)
        if len(obj) > 0:
            for face in obj:  
                if(face["confidence"] > 0.5):
                    region = face["facial_area"]
                    if region["h"] > 65 and region["w"] > 65:
                        regionImg = self.image_np_with_detections[region["y"]:region["y"]+region["h"], region["x"]:region["x"]+region["w"]]
                        name = self.face_recognition(regionImg)
                        if name != '':   
                            img_pil = Image.fromarray(self.image_np_with_detections)
                            draw = ImageDraw.Draw(img_pil)
                            draw.text((region["x"], region["y"]),  name, font = self.font, fill = (0, 128, 255, 1))
                            self.image_np_with_detections = np.array(img_pil)

                            cv2.rectangle(img=self.image_np_with_detections, pt1 = (region["x"], region["y"]), pt2 = (region["w"] + region["x"], region["h"] + region["y"]), color = (0, 128, 255), thickness = 2, lineType=cv2.LINE_AA)
        return self.image_np_with_detections


    def face_recognition(self, face):
        self.name = ""
        result= find(img_path = face, db_path  =  'db', enforce_detection = False, model_name = models[1], distance_metric = metrics[2], silent = True)
        print(result)
        result = result[0]
        if len(result.get('identity')) > 0  and result.empty == False and result.get('Facenet512_euclidean_l2')[0] < 0.9:
            result = result.get('identity')[0][3:].split("/")[0].split("-")[0]
            self.name = result
            self.detected_v2.append("face: 100%")
            return result

        return ''

    def analyz_vector(self,image_np):
        input_tensor = self.convert_image_to_tensor(image_np)
        input_tensor = input_tensor[...,::-1]

        detections = detect_fn_epiv2(input_tensor)

        detections = self.prepare_detections(detections)
        self.detected_v2 = []
        self.image_np_with_detections = image_np.copy()
        if self.face_detection.variable_abre_loop:
            if self.face_detection.epi_is_actived:
                self.detected_v2 = viz_utils.visualize_boxes_and_labels_on_image_array(
                    self.image_np_with_detections,
                    detections['detection_boxes'],
                    detections['detection_classes'],
                    detections['detection_scores'],
                    category_index_v2,
                    use_normalized_coordinates=True,
                    max_boxes_to_draw=2,
                    min_score_thresh=.95,
                    agnostic_mode=False)

            if self.face_detection.face_is_actived:
                self.image_np_with_detections = self.multiple_face_recognition(self.image_np_with_detections)
        # si se quiere abrir puerta por detector de caras se debera agregar en detected_v2 el tema de ,multiple_face_detected
        cv2.imshow('object detection',  self.image_np_with_detections)
        return self.detected_v2
    







class FaceDetection():
    def __init__(self, cap, program):
        self.sock = socket(AF_INET, SOCK_STREAM)
        self.server_address = ('127.0.0.1', 8880)
        self.sock.bind(self.server_address)
        self.sock.listen(1)

        self.cap = cap
        self.program = program
        self.connection =""

        self.detector = get_frontal_face_detector()

        self.variable_abre_loop = False
        self.epi_is_actived = False
        self.face_is_actived = False

    def variance_of_laplacian(self, image, quality):
        fm = cv2.Laplacian(image, cv2.CV_64F).var()
        print("QUALITY {}".format(fm))
        if fm < quality:
            return False
        return True

    def detect_face(self, img, quality):
        if img is not None:
            dets, scores, idx = self.detector.run(img, 1, -1)
            print(scores)
            for i, d in enumerate(dets):
                if(scores[i] > 0.35):
                    print("Detection {}, score: {}, face_type:{}".format(d, scores[i], idx[i]))
                    if self.variance_of_laplacian(img, quality):
                        return True
            return False

    def read_cap(self):
        _, frame = self.cap.read()
        if frame is not None:
            return frame
        return None     
    
    def send_message_unity(self, message):
        if message == "Cara":
            message +=": "+ self.program.name
        self.connection.sendall(bytearray(message.encode()))

    def main(self):
        while self.cap.isOpened():
            print('waiting for connection')
            self.connection, client_address = self.sock.accept()
            print('accepted')
            try:
                while True:
                    data = self.connection.recv(2048).decode('utf-8')
                    print('received {!r}'.format(data))    

                    if data:
                        if data == 'face_detection':
                            frame = self.read_cap()
                            while self.detect_face(frame, 20) == False:
                                time.sleep(0.5)
                                frame = self.read_cap()
                            self.connection.sendall(bytearray('new face'.encode()))

                        elif data == 'open_detection':
                            self.variable_abre_loop = True
                        elif data == "close_detection":
                            self.variable_abre_loop = False

                        elif data == "active_epi":
                            self.epi_is_actived = True
                        elif data == "disactive_epi":
                            self.epi_is_actived = False

                        elif data == "active_face":
                            self.face_is_actived = True
                        elif data == "disactive_face":
                            self.face_is_actived = False

                    else:
                        print('no data from', client_address)
                        break
            finally:
                self.connection.close()
