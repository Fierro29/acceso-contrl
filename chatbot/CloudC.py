 
import struct #Parte 1: importaciones 2-6
from CloudC import AcsCommon, MyTool
import time
import datetime
import string

class RBaseEvent: #Parte 2: conversiones de datos binarios a enteros y fechas 8-13
    def bytes2Int(self,data):
        return data[0]  + (data[1]<< 8)  + (data[2] << 16) + (data[3] << 24)

    def bytes2Time(self,data):
        return datetime.datetime(data[5]+2000, data[4],data[3],data[2], data[1], data[0])

class RTCPHeartStatus(RBaseEvent,AcsCommon.AcsCommon): #Parte 3: maneja el estado 15-81
    def GetHeart(self, heartdata):
        if len(heartdata)< 74:return
        #heartdata = heartdata[8:len(heartdata)]

        heartlist = struct.unpack_from('7sB6s6BH3sBH6sH10s16s', heartdata)
        self.Time = self.bytes2Time(heartlist[2])
        self.DoorStatus = heartlist[3]
        self.CardNumInPack = heartlist[4]
        self.DirPass = heartlist[5]
        self.ControlType = heartlist[7]
        self.RelayOut = heartlist[8]
        self.Output = heartlist[9]
        self.Ver = heartlist[11]
        self.OEMCODE = heartlist[12]
        self.Serial = heartlist[13].decode()
        self.Input = heartlist[14]
        self.ID = heartlist[15]

        if len(heartdata) >= 74:
            Ndata = heartdata[62:len(heartdata) ]
            heartlist = struct.unpack_from('iB4sBBB', Ndata)
            self.PassedNum = heartlist[1]
            dd = struct.unpack_from('i', heartlist[2])
            self.IndexCmd = dd[0]
            self.CmdOK = heartlist[3]

    def __init__(self):
        AcsCommon.AcsCommon.__init__(self)
        self.Heard=bytearray(7)
        self.Time = bytearray(6)
        self.DoorStatus = 0x00
        self.CardNumInPack = 0x00
        self.DirPass = 0x00
        self.ControlType = 0x00
        self.RelayOut = 0x00
        self.Output = 0x1100
        self.Ver = 0x00
        self.OEMCODE = 0x1001
        self.Serial = ''
        self.ID = ""
        self.PassedNum=0
        self.Input  = 0x1100
        self.IndexCmd = int(0x00)
        self.CmdOK = 0x00

    def ReturnData(self,OemCode,PullIndex,Pullcmd):
        self.Head(0x56,0)
        buffer = self.head
        buffer.append(OemCode & 0xff)
        buffer.append(OemCode >> 8 & 0xff)

        if Pullcmd !=None and PullIndex>0 :
            ln = 1 +1 +  2 +1 + 1 +18 +40 +16 + 32 + 20
            buffer.extend(bytearray(ln))
            buffer.append(PullIndex &0xff)
            buffer.append(PullIndex>>8 & 0xff)
            buffer.append(PullIndex>>16 & 0xff)
            buffer.append(PullIndex>>24 & 0xff)
            buffer.extend(Pullcmd)
        buffer = self.EndBuffer(buffer)
        return buffer

    def GetString(self):
        str0 = "   Serial=%s"
        str = str0%(  self.Serial  )
        return str

class RTCP_RequestEvent(RBaseEvent,AcsCommon.AcsCommon): #Parte 4: peteción de acceso 83-183
    def GetData(self, data):
        self.Record.clear()
        ln = len(data)
        offset = 7 + 6 + 10 + 1 + 5 + 1 + 16 + 4
        if ln < offset+2: return None
        values = struct.unpack_from('7s6s10sB5sB16si', data)
        vData= data[offset:ln-2]
        self.Serial = values[1].decode()
        self.ID = values[2].decode()
        self.Reader = values[3] & 0x01
        self.Type = values[5]
        self.Card = values[7]
        self.Data = vData
        self.__GetRequestData(vData)
        return None

    def __GetRequestData(self, Requestdata):
        type = self.Type
        strCard = "" 
        
        if type == 0:  # 0 = 卡
            Note = "Card"
            strCard = self.Data.decode()
        elif type == 1:  # 1 = 串口232接口输入字符串, 如二维码等
            Note = "RS232"
            strCard = self.Data.decode()
        elif type == 2:  # 2 = 密码
            Note = "Password"
            strCard = self.Data.decode()
        elif type == 3:  # 3 = 按钮请求
            Note = "按钮请求"
            strCard = self.Data.decode()
        elif type == 6 or type == 26:  # 6 = 二代证数据
            Note = "二代证数据"
            rec = MyTool.GetChina(Requestdata)
            self.Record.update(rec)
            strCard = self.Record['Card']
        elif type == 9:  # 9 = Base64编码数据，用于串口输入，二维码
            Note = "Base64 Qrcode"
            base64str = Requestdata.decode()
            self.Card = MyTool.DecodeBase64(base64str)
            strCard = self.Card.decode() 
        elif type == 10:  # = 指纹数据；
            Note = "指纹数据"
        elif type == 11:  # = 指静脉数据；
            Note = "指静脉数据"
        elif type == 12:  # = RFID卡；
            Note = "RFID卡"
        elif type == 13 or type == 23:  # = 人脸；
            Note = "人脸"
        else:
            Note = "其他"
            
        strCard = strCard.strip()
        self.Card =  strCard
        self.Record['Card'] = strCard
        self.Record['Note'] = Note
        return self.Record

    def GetString(self):
        s = ""
        for key, value in self.Record.items():
            s = s + key + ':' + value + "\n"
        str0 = "Request:type=%d Reader=%d \n %s"
        str = str0 % (self.Type, self.Reader, s)
        return str

    def ReturnData(self,open,relay,opentime,Card,Name,Note,Time,Voice):
        self.Head(0x57,0)
        buffer = self.head
        buffer.append(open)
        buffer.append(relay)
        buffer.append(opentime&0xff)
        buffer.append((opentime>>8) & 0xff)

        buffer.append(0)
        buffer.append(0)
        buffer.append(0)

        buffer.extend(MyTool.StrtoBytes(Card,18))  #卡号
        buffer.extend(MyTool.StrtoBytes(Voice,40)) #声音
        buffer.extend(MyTool.StrtoBytes(Name,16))  #姓名
        buffer.extend(MyTool.StrtoBytes(Note,32))  #事件
        buffer.extend(MyTool.StrtoBytes(Time,20))  #时间

        buffer = self.EndBuffer(buffer)
        return buffer

    def __init__(self):
        AcsCommon.AcsCommon.__init__(self)
        self.Heard=bytearray(7)
        self.Type = 0
        self.Card =  ""
        self.Data = 0x00
        self.Door=0x00
        self.Reader = 0x00
        self.Serial = ""
        self.ID= ""
        self.String=""
        self.Record = {}

class RTCP_CardEvent(RBaseEvent,AcsCommon.AcsCommon): #Parte 5: registro de acceso 185-270
    def GetData(self, data):
        self.Record.clear()
        ln = len(data)
        offset = 7 + 4 + 6 + 6
        if ln < offset + 18: return None
        values = struct.unpack_from('7s4s6sBBBBBB', data)
        vData = data[offset:ln - 2]

        self.Card = str(self.bytes2Int(values[1]))
        self.EventTime = self.bytes2Time(values[2])
        self.EventType = values[3] & 0x7F

        if (values[3] & 0x80)==0x80:
            self.Reader = 1
        else:
            self.Reader = 0

        self.HasMore = values[5]
        self.IndexEvent = values[6]
        self.DataType = values[7] & 0x0F
        self.Data = vData
        self.__GetRequestData(vData)
        return self.ReturnData()

    def __GetRequestData(self, Requestdata):
        type = self.DataType
        strCard = ""
        if type == 0:  # 0 = 卡
            Note = "Card"
            strCard = self.Card
        elif type == 1:  # 1 = 串口232接口输入字符串, 如二维码等
            Note = "RS232"
            strCard = self.Data.decode()
        elif type == 2:  # 2 = 密码
            Note = "Password"
            strCard = self.Data.decode()
        elif type == 3:  # 3 = 按钮请求
            Note = "按钮请求"
            strCard = self.Card
        elif type == 6:  # 6 = 二代证数据
            Note = "二代证数据"
            c = MyTool.BCD2China(self.Data)
            strCard = c.decode()
        elif type == 9:  # 9 = Base64编码数据，用于串口输入，二维码
            Note = "Base64 Qrcode"
            strCard = Requestdata.decode()
        else:
            Note = "其他"

        strCard = strCard.strip()
        self.Card = strCard
        self.Record['Card'] = strCard
        self.Record['Note'] = Note
        return self.Record

    def GetString(self):
        s = ""
        for key, value in self.Record.items():
            s = s + key + ':' + value + "\n"
        str0 = "CardEvent: Time=%s Event=%d Reader=%d \n %s"
        str1 = self.EventTime.strftime("%Y-%m-%d %H:%M:%S")
        str = str0 % (str1, self.EventType, self.Reader, s)
        return str

    def ReturnData(self):
        self.Head(0x53,0)
        buffer = self.head
        buffer.append(self.IndexEvent)
        buffer = self.EndBuffer(buffer)
        return buffer

    def __init__(self):
        AcsCommon.AcsCommon.__init__(self)
        self.Heard=bytearray(7)
        self.Card =  ""
        self.EventTime =  datetime.date.today() # time.time() #bytearray(6)
        self.EventType = 0x00
        self.HasMore = 0x00
        self.IndexEvent = 0x00
        self.Reader = 0x00
        self.DataType=0
        self.Data=None
        self.String=""
        self.Record = {}

class RTCP_AlarmEvent(RBaseEvent,AcsCommon.AcsCommon): #Parte 6: evento de alarma 271-304
    def GetData(self, data):
        if len(data)<19:return None
        values = struct.unpack_from('7s6sBBBB', data)
        self.EventTime = self.bytes2Time(values[1])
        self.EventType = values[2]
        self.Reader = (values[3]>>4)&0xff
        self.HasMore = values[4]
        self.IndexEvent = values[5]
        return self.ReturnData()

    def ReturnData(self):
        self.Head(0x54,0)
        buffer = self.head
        buffer.append(self.IndexEvent)
        buffer = self.EndBuffer(buffer)
        return buffer

    def GetString(self):
        str0 = "AlarmEvent: Time=%s  Event=%d Reader=%d"
        str1 = self.EventTime.strftime("%Y-%m-%d %H:%M:%S")
        str = str0 % (str1, self.EventType,self.Reader)
        return str

    def __init__(self):
        AcsCommon.AcsCommon.__init__(self)
        self.Heard=bytearray(7)
        self.EventTime =  datetime.date.today() # time.time() #bytearray(6)
        self.EventType = 0x00
        self.HasMore = 0x00
        self.Reader=0
        self.IndexEvent = 0x00

class TCPBaseCommand(AcsCommon.AcsBaseClass): #Parte 7: clase base para enviar comandos 306-310

    def __init__(self):
        AcsCommon.AcsBaseClass.__init__(self)
        self.Serial = ''
        self.CardsBuffer=None

# remote control command  
    def _Cmd_OpenDoor(self,Relay):
        self.Head(0x2c ,Relay + 1)
        buffer = self.head
        buffer = self.EndBuffer(buffer)
        return buffer

    def _Cmd_CloseDoor(self ,Relay):
        self.Head(0x2e ,Relay + 1)
        buffer = self.head
        buffer = self.EndBuffer(buffer)
        return buffer

    def _Cmd_OpenDoorForever(self ,Relay):
        self.Head(0x2d ,Relay + 1)
        buffer = self.head
        buffer = self.EndBuffer(buffer)
        return buffer

    def _Cmd_SetAlarm(self,open,longtime):
        self.Head(0x18 ,0x00)
        buffer = self.head
        buffer.append(int(open)&0xff)
        buffer.append(longtime)
        buffer = self.EndBuffer(buffer)
        return buffer

    def _Cmd_SetFire(self ,open):
        self.Head(0x19,0x00)
        buffer = self.head
        buffer.append(int(not open)&0xff)
        buffer.append(0)
        buffer = self.EndBuffer(buffer)
        return buffer

    def _Cmd_Lock(self ,Relay,lock):
        self.Head(0x2F ,Relay + 1)
        buffer = self.head
        buffer.append(int(lock)&0xff)
        buffer = self.EndBuffer(buffer)
        return buffer

    def _Cmd_LockReader(self,Reader,lock):
        self.Head(0x5A ,0)
        buffer = self.head
        buffer.append(0)
        buffer.append(Reader & 0xff)
        buffer.append(0)
        buffer.append(int(lock)&0xff)
        buffer = self.EndBuffer(buffer)
        return buffer

    def _Cmd_Opens(self,open,relay,opentime,Card,Name,Note,Time,Voice):
        self.Head(0x73,0)
        buffer = self.head
        buffer.append(open)
        buffer.append(relay)
        buffer.append(opentime&0xff)
        buffer.append((opentime>>8) & 0xff)

        buffer.append(0)
        buffer.append(0)
        buffer.append(0)

        buffer.extend(MyTool.StrtoBytes(Card,18))  #卡号
        buffer.extend(MyTool.StrtoBytes(Voice,40))  #声音
        buffer.extend(MyTool.StrtoBytes(Name,16))  #姓名
        buffer.extend(MyTool.StrtoBytes(Note,32))  #事件
        buffer.extend(MyTool.StrtoBytes(Time,20))  #时间
        buffer = self.EndBuffer(buffer)
        return buffer

# system command
    def _Cmd_ResetSystems(self):
        self.Head(0x04 ,0x00)
        buffer = self.head
        buffer = self.EndBuffer(buffer)
        return buffer

    def _Cmd_Restart(self):
        self.Head(0x05 ,0x00)
        buffer = self.head
        buffer = self.EndBuffer(buffer)
        return buffer

    def _Cmd_SetTime(self):
        self.Head(0x07 ,0x00)
        buffer = self.head
        t = datetime.datetime.now()
        buffer.append(t.second & 0xff )
        buffer.append(t.minute& 0xff)
        buffer.append(t.hour& 0xff)
        buffer.append(t.weekday().real & 0xff)
        buffer.append(t.day& 0xff)
        buffer.append(t.month& 0xff)
        buffer.append((t.year-2000) & 0xff)
        buffer = self.EndBuffer(buffer)
        return buffer

    def _Cmd_ClearAllAlarmEvent(self):
        self.Head(0x3F ,0x00)
        buffer = self.head
        buffer = self.EndBuffer(buffer)
        return buffer

    def _Cmd_ClearAllCardEvent(self):
        self.Head(0x35 ,0x00)
        buffer = self.head
        buffer = self.EndBuffer(buffer)
        return buffer
# base data
    def _Cmd_ClearTimezone(self):
        self.Head(0x0F,0x00)
        buffer = self.head
        buffer = self.EndBuffer(buffer)
        return buffer

    def _Cmd_SetTimezone(self ,tzIndex,beginHour,beginMinute,endHour,endMinute,Week,Access,Holiday):
        self.Head(0x0d ,0x00)
        buffer = self.head

        buffer.append(tzIndex & 0xff)

        buffer.append(beginHour & 0xff)
        buffer.append(beginMinute & 0xff)
        buffer.append(endHour & 0xff)
        buffer.append(endMinute & 0xff)
        if Holiday:Week |= 0x80
        buffer.append(Week)
        buffer.append(Access & 0x7f)

        t = datetime.datetime.now()
        buffer.append((t.year - 2000+10) & 0xff)
        buffer.append(t.month & 0xff)
        buffer.append(t.day & 0xff)

        buffer.append(0)
        buffer.append(0)

        buffer = self.EndBuffer(buffer)
        return buffer

    def _Cmd_SetDoor(self ,openTime,closeTime,ToolongAlarm,AlarmType,AlarmTime,AlarmFire,AlarmExp,Duress,DoorSetBit=0):
        self.Head(0x61 ,0x00)
        buffer = self.head
        buffer.append(openTime & 0xff)
        buffer.append(openTime>>8 & 0xff)
        buffer.append(closeTime & 0xff)

        buffer.append(int(ToolongAlarm)&0xff)
        buffer.append(AlarmType & 0xff)
        buffer.append(AlarmTime & 0xff)
        buffer.append(AlarmTime >> 8 & 0xff)

        buffer.append(AlarmFire & 0xff)
        buffer.append(AlarmFire >> 8 & 0xff)

        buffer.append(AlarmExp & 0xff)
        buffer.append(AlarmExp >> 8 & 0xff)

        psd = self.GetPassword(Duress)  #  4 挟持密码，格式同卡的密码
        buffer.extend(psd)

        buffer.append(0)
        buffer.append(0)
        buffer.append(DoorSetBit)

        buffer = self.EndBuffer(buffer)
        return buffer

    def _Cmd_SetControl(self,rec):
        self.Head(0x63 ,0x00)
        buffer = self.head
        buffer.append(rec['RevOut'])                                #1        是否翻转
        buffer.append(rec['LockOut'])                               #1        是否禁止
        buffer.append(rec['RestartTime'])                           #1        控制器重启时间，每天什么时候重新启动，值具体的时钟时针值0 - 23
        buffer.append(rec['CheckType'])                             #1        验证模式：0 = 在线验证优先 1 = 脱机验证优先 2 = 仅在线验证 3 = 仅脱机验证
        buffer.extend(MyTool.WordToBytes(rec['WaitServerTime']))    #2        在线验证时服务器应答超时时间
        buffer.append(rec['Every2Out'])                             #1      任意输入时候输出   #define Every_Card      0x01
                                                                            #define Every_PIN       0x02
                                                                            #define Every_QR        0x04
                                                                            #define Every_China     0x08
                                                                            #define Every_Finger    0x10
                                                                            #define Every_VeiFinger 0x20
                                                                            #define Every_QRSelect  0x40
        buffer.append(int(rec['ButtonQuest']))                      #1        按钮是否需要服务器验证
        buffer.append(rec['MinQRLen'])                              #1        串口输入最小数据长度，少于该值则忽略
        buffer.append(int(rec['CloseWPass']))                       #1        门磁关闭的时候是否立即关闭门
        buffer.append(rec['KeepOutTimer'])                          #1        在多少秒内禁止同一个位置同一个数据连续输入。
        buffer.append(rec['OnlineCheck'])                           #1        在线时优先的时候，进出方向，强制使用模式， 1进方向在线判断，2出方向在线判断
        buffer.extend(MyTool.WordToBytes(rec['CardPassTimer']))     #2        禁止注册数据连续输入的时间值。是否禁止注册数据在一个时间段里面连续输入， 0表示不禁止，非0表示禁止时间
        buffer.append(int(rec['TzTimes']))                          #1        是否启用开放时间内限次功能
        buffer.append(int(rec['RPIN2isCard']))                      #1        卡加密码时候，出门是否直接刷卡。
        buffer.append(0)                                            #1
        buffer.append(rec['WaitNextTime'])                          #1        双卡，卡加密码的时候等待下次输入时间
        buffer.append(rec['TwoInAs'])                               #1        输入功能配置   单选0x01 // 输入做门磁
        buffer.append(rec['InputSpeed'])                            #1        输入灵敏度，越低越灵敏，指按钮，门磁等开关输入

        buffer.extend(MyTool.WordToBytes(rec['GATE2IRTimer']))      # 刷卡后通过时间
        buffer.append(rec['GateMode'])                              # 闸机运行模式
        buffer.append(0)
        buffer.extend(bytearray(3))
        buffer = self.EndBuffer(buffer)
        return buffer

    #设置应急号码参数
    def _Cmd_MCard(self,Card0,Card1,Card2,Card3,Card4,password,ChinaCode,QrCode):
        self.Head(0x64 ,0x00)
        buffer = self.head
        buffer.extend(MyTool.CardtoBytes(Card0))
        buffer.extend(MyTool.CardtoBytes(Card1))
        buffer.extend(MyTool.CardtoBytes(Card2))
        buffer.extend(MyTool.CardtoBytes(Card3))
        buffer.extend(MyTool.CardtoBytes(Card4))

        psd = self.GetPassword(password)
        buffer.extend(psd)
        buffer.extend(MyTool.StrtoBytes(ChinaCode, 18))
        buffer.extend(MyTool.StrtoBytes(QrCode,20))
        buffer = self.EndBuffer(buffer)
        return buffer

    def _Cmd_Set485Readers(self,UseRD485,RD485Model,Serials):
        self.Head(0x67 ,0x00)
        buffer = self.head
        buffer.append(UseRD485 & 0xff)
        buffer.append(RD485Model &0xff)
        buffer.append(0)
        buffer.extend(MyTool.StrtoBytes(Serials[0], 8))
        buffer.extend(MyTool.StrtoBytes(Serials[1], 8))
        buffer.extend(bytearray(4))
        buffer = self.EndBuffer(buffer)
        return buffer

    def _Cmd_AddHoliday(self,index,frmDate,toDate):
        self.Head(0x09 ,0x00)
        buffer = self.head

        buffer.append(index & 0xff)
        buffer.append((frmDate.year - 2000) & 0xff)
        buffer.append(frmDate.month & 0xff)
        buffer.append(frmDate.day & 0xff)

        buffer.append((toDate.year - 2000 ) & 0xff)
        buffer.append(toDate.month & 0xff)
        buffer.append(toDate.day & 0xff)

        buffer = self.EndBuffer(buffer)
        return buffer

    def _Cmd_ClearAllHoliday(self):
        self.Head(0x0c,0x00)
        buffer = self.head
        buffer = self.EndBuffer(buffer)
        return buffer

# card data command
    def _Cmd_AddCard(self,CardIndex,card,Qrcode,chinaCode,password,tz,begindate,enddate,name):
        self.Head( 0xC1,0x00)
        buffer = self.head

        buffer.append(CardIndex & 0xff)
        buffer.append(CardIndex >> 8 & 0xff)
        buffer.append(CardIndex >> 16 & 0xff)

        buffer.append(card & 0xff)
        buffer.append(card >> 8 & 0xff)
        buffer.append(card >> 16 & 0xff)
        buffer.append(card >> 24 & 0xff)
        buffer.extend(MyTool.StrtoBytes(Qrcode,9))
        buffer.extend(MyTool.StrtoBytes(chinaCode, 18))
        psd = self.GetPassword(password)
        buffer.extend(psd)

        buffer.append(tz & 0xff)
        buffer.append(tz>>8 & 0xff)

        buffer.append((begindate.year - 2000) & 0xff)
        buffer.append(begindate.month & 0xff)
        buffer.append(begindate.day & 0xff)
        buffer.append(begindate.hour & 0xff)
        buffer.append(begindate.minute & 0xff)

        buffer.append((enddate.year - 2000) & 0xff)
        buffer.append(enddate.month & 0xff)
        buffer.append(enddate.day & 0xff)
        buffer.append(enddate.hour & 0xff)
        buffer.append(enddate.minute & 0xff)
        buffer.extend(bytearray(5))
        buffer.extend(MyTool.StrtoBytes(name,8))

        buffer = self.EndBuffer(buffer)
        return buffer

    def _Cmd_DeleteEmp(self,index):
        self.Head(0x15 ,0x00)
        buffer = self.head
        buffer.append(index >> 24 & 0xff)
        buffer.append(index >> 16 & 0xff)
        buffer.append(index >> 8 & 0xff)
        buffer.append(index & 0xff)
        buffer = self.EndBuffer(buffer)
        return buffer

    def _Cmd_ClearAllEmp(self):
        self.Head( 0x17,0x00)
        buffer = self.head
        buffer = self.EndBuffer(buffer)
        return buffer

    def _Cmd_AddCardsData(self,card, Qrcode, chinaCode, password, tz,begindate, enddate, name):
        self.CardsBuffer.append(card & 0xff)
        self.CardsBuffer.append(card >> 8 & 0xff)
        self.CardsBuffer.append(card >> 16 & 0xff)
        self.CardsBuffer.append(card >> 24 & 0xff)
        psd = self.GetPassword(password)
        self.CardsBuffer.extend(psd)
        self.CardsBuffer.extend(MyTool.StrtoBytes(Qrcode, 9))
        self.CardsBuffer.extend(MyTool.China2BCD(chinaCode))

        self.CardsBuffer.append(tz & 0xff)
        self.CardsBuffer.append(tz>>8 & 0xff)
        self.CardsBuffer.append(1)

        self.CardsBuffer.append((begindate.year - 2000) & 0xff)
        self.CardsBuffer.append(begindate.month & 0xff)
        self.CardsBuffer.append(begindate.day & 0xff)
        self.CardsBuffer.append(begindate.hour & 0xff)
        self.CardsBuffer.append(begindate.minute & 0xff)

        self.CardsBuffer.append((enddate.year - 2000) & 0xff)
        self.CardsBuffer.append(enddate.month & 0xff)
        self.CardsBuffer.append(enddate.day & 0xff)
        self.CardsBuffer.append(enddate.hour & 0xff)
        self.CardsBuffer.append(enddate.minute & 0xff)
        self.CardsBuffer.extend(MyTool.StrtoBytes(name, 8))
        return self.CardsBuffer

    def _Cmd_AddCards(self,CardNumInPack,isLast,CardIndex,card, Qrcode, chinaCode, password, tz,begindate, enddate, name):
        #CardNumInPack = CardNumInPack  # 40
        if ((CardNumInPack < 15) or (CardNumInPack > 60)): return None

        PageIndex =  int(CardIndex / CardNumInPack) & 0xffff
        PageIndex = PageIndex+1
        CardNum = int(CardIndex % CardNumInPack) & 0xff

        if CardNum == 0:
            self.Head(0x89, 0x00)
            self.CardsBuffer = self.head
            hearddata = bytearray(7)
            self.CardsBuffer.extend(hearddata)

        self.CardsBuffer[7] = (PageIndex & 0xff)
        self.CardsBuffer[8] = (PageIndex >> 8 & 0xff)
        self.CardsBuffer[9] = ((CardNum+1) & 0xff)
        self.CardsBuffer[10] = (0)

        if CardNum == 0:
            self.CardsBuffer[11] = (CardIndex & 0xff)
            self.CardsBuffer[12] = (CardIndex >> 8 & 0xff)
            self.CardsBuffer[13] = (CardIndex >> 16 & 0xff)

        self._Cmd_AddCardsData(card, Qrcode, chinaCode, password, tz, begindate, enddate,name)

        if ((CardNum+1) >= CardNumInPack) or (isLast == True):
            self.EndBuffer(self.CardsBuffer)
            return self.CardsBuffer
        return None

# RS485 command
    def _Cmd_Send485(self,Com232,ArrayData):
        self.Head( 0xB1,0x00)
        buffer = self.head
        buffer[3] = Com232&0x03
        buffer.extend(ArrayData[0:512])
        buffer = self.EndBuffer(buffer)
        return buffer

    def _Cmd_SpeakerTo485(self,addr,StrSpeak):
        data = MyTool.StrtoBytes(StrSpeak,200)
        ln = len(data)
        self.Head(0x80 ,0x00)
        buffer = self.head
        buffer.append(addr & 0xff)
        buffer.append(ln & 0xff)
        buffer.append(0)
        buffer.extend(data)
        buffer = self.EndBuffer(buffer)
        return buffer

    def _Cmd_LCDLine(self,Page,addr,Delay2Home,ValueStr):
        self.Head(0x83,0x00)
        buffer = self.head
        buffer.append(Page & 0xff)
        buffer.append(addr & 0xff) #0x99 0x66 0x77 0x88
        buffer.append(Delay2Home & 0xff)
        data = ValueStr.encode(encoding="GB2312")
        data = data[0:32]
        buffer.extend(data)
        buffer = self.EndBuffer(buffer)
        return buffer

    def _Cmd_LCDLines(self,Delay2Home,Page,Card,Name,Note,Time):
        self.Head(0x82,0x00)
        buffer = self.head
        buffer.append(Delay2Home & 0xff)
        buffer.append(Page & 0xff)
        buffer.extend(MyTool.StrtoBytes(Card, 18))  # 卡号
        buffer.extend(MyTool.StrtoBytes(Name, 16))  # 姓名
        buffer.extend(MyTool.StrtoBytes(Note, 32))  # 事件
        buffer.extend(MyTool.StrtoBytes(Time, 20))  # 时间
        buffer = self.EndBuffer(buffer)
        return buffer

class AcsStandController(TCPBaseCommand): #Parte 8: Mando a distancia 725-887
    def OpenDoor(self, Relay):
        data = self._Cmd_OpenDoor(Relay)
        self.AcsNet.SendCmd('OpenDoor',data)

    def Pull_Opendoor(self, Relay):
        data = self._Cmd_OpenDoor(Relay)
        self.AddPullCmd(data)

    def CloseDoor(self, Relay):
        data = self._Cmd_CloseDoor(Relay)
        self.AcsNet.SendCmd('CloseDoor', data)

    def OpenDoorForever(self, Relay):
        data = self._Cmd_OpenDoorForever(Relay)
        self.AcsNet.SendCmd('OpenDoorForever', data)

    def SetAlarm(self, open, longtime):
        data = self._Cmd_SetAlarm(open,longtime)
        self.AcsNet.SendCmd('SetAlarm', data)

    def SetFire(self, open):
        data = self._Cmd_SetFire(open)
        self.AcsNet.SendCmd('SetFire', data)

    def SetLock(self, Relay, lock):
        data = self._Cmd_Lock(Relay,lock)
        self.AcsNet.SendCmd('Lock', data )

    def Opens(self, open, relay, opentime, Card, Name, Note, Time, Voice):
        data = self._Cmd_Opens(open, relay, opentime, Card, Name, Note, Time, Voice)
        self.AcsNet.SendCmd('Opens', data)

    def SetLockReader(self,Reader, lock):
        data = self._Cmd_LockReader(Reader, lock)
        self.AcsNet.SendCmd('SetLockReader', data )

# system command
    def ResetSystems(self):
        data = self._Cmd_ResetSystems()
        self.AcsNet.SendCmd('ResetSystems', data,600)

    def Restart(self):
        data = self._Cmd_Restart()
        self.AcsNet.SendCmd('Restart', data)

    def SetTime(self):
        data = self._Cmd_SetTime()
        self.AcsNet.SendCmd('SetTime', data)

    def ClearAllAlarmEvent(self):
        data = self._Cmd_ClearAllAlarmEvent()
        self.AcsNet.SendCmd('ClearAllAlarmEvent', data)

    def ClearAllCardEvent(self):
        data = self._Cmd_ClearAllCardEvent()
        self.AcsNet.SendCmd('ClearAllCardEvent', data)

# base data
    def ClearTimezone(self):
        data = self._Cmd_ClearTimezone()
        self.AcsNet.SendCmd('ClearTimezone',data,300)

    def SetTimezone(self, tzIndex,beginHour,beginMinute,endHour,endMinute,Week,Access,Holiday):
        data = self._Cmd_SetTimezone(tzIndex,beginHour,beginMinute,endHour,endMinute,Week,Access,Holiday)
        self.AcsNet.SendCmd('SetTimezone', data,200)

    def SetDoor(self, openTime,closeTime,ToolongAlarm,AlarmType,AlarmTime,AlarmFire,AlarmExp,Duress,DoorSetBit=0):
        data = self._Cmd_SetDoor(openTime,closeTime,ToolongAlarm,AlarmType,AlarmTime,AlarmFire,AlarmExp,Duress,DoorSetBit)
        self.AcsNet.SendCmd('SetDoor', data,200)

    def SetControl(self, rec):
        data = self._Cmd_SetControl(rec)
        self.AcsNet.SendCmd('SetControl', data, 600)

    def SetMCard(self, Card0, Card1, Card2, Card3, Card4, password, ChinaCode, QrCode):
        data = self._Cmd_MCard(Card0, Card1, Card2, Card3, Card4, password, ChinaCode, QrCode)
        self.AcsNet.SendCmd('SetMCard', data, 600)

    def Set485Readers(self, UseRD485, RD485Model, Serials):
        data = self._Cmd_Set485Readers(UseRD485, RD485Model, Serials)
        self.AcsNet.SendCmd('Set485Readers', data, 600)

    def AddHoliday(self,index,frmDate,toDate):
        data = self._Cmd_AddHoliday(index,frmDate,toDate)
        self.AcsNet.SendCmd('AddHoliday', data,200)

    def ClearAllHoliday(self):
        data = self._Cmd_ClearAllHoliday()
        self.AcsNet.SendCmd('ClearAllHoliday', data,200)

# card data command
    def AddCard(self,CardIndex, card, Qrcode, chinaCode, password, tz, begindate, enddate, name):
        data = self._Cmd_AddCard(CardIndex, card, Qrcode, chinaCode, password, tz, begindate, enddate, name)
        self.AcsNet.SendCmd('AddCard4Door', data,600)

    def Pull_AddCard(self,CardIndex, card, Qrcode, chinaCode, password, tz, begindate, enddate, name):
        data = self._Cmd_AddCard(CardIndex, card, Qrcode, chinaCode, password, tz, begindate, enddate, name)
        self.AddPullCmd(data)

    def DeleteEmp(self,index):
        data = self._Cmd_DeleteEmp(index)
        self.AcsNet.SendCmd('DeleteEmp', data,500)

    def ClearAllEmp(self):
        data = self._Cmd_ClearAllEmp()
        self.AcsNet.SendCmd('ClearAllEmp', data,800)

    def AddCards(self,isLast,CardIndex,card, Qrcode, chinaCode, password, tz,begindate, enddate, name):
        if ((self.HeartStatus.CardNumInPack < 15) or (self.HeartStatus.CardNumInPack > 60)): return False
        data = self._Cmd_AddCards(self.HeartStatus.CardNumInPack,isLast,CardIndex,card, Qrcode, chinaCode, password, tz,begindate, enddate, name)
        if(data!=None):
            self.AcsNet.SendCmd('AddCards', data,1000)
            return True
        else:return True

# RS485 command
    def Send485(self,Com232,ArrayData):
        data = self._Cmd_Send485(Com232,ArrayData)
        self.AcsNet.SendCmd('Send485', data,500)

    def SpeakerTo485(self,addr,StrSpeak):
        data = self._Cmd_SpeakerTo485(addr,StrSpeak)
        self.AcsNet.SendCmd('SpeakerTo485', data,200)

    def ShowLCDLine(self, Page, addr, Delay2Home, ValueStr):
        data = self._Cmd_LCDLine( Page, addr, Delay2Home, ValueStr)
        self.AcsNet.SendCmd('LCDLines', data, 200)

    def ShowLCDLines(self,Delay2Home, Page, Card, Name, Note, Time):
        data = self._Cmd_LCDLines(Delay2Home, Page, Card, Name, Note, Time)
        self.AcsNet.SendCmd('LCDLines', data, 200)
#=============================================================================
    def GetControllerData(self,data):
        if(data[self.Loc_Command] == 0x56):
            self.HeartStatus.GetHeart(data)
            self.Serial = self.HeartStatus.Serial
            Pullcmd, PullIndex = self.getPullCmd(self.HeartStatus.CmdOK,self.HeartStatus.IndexCmd)
            buffer = self.HeartStatus.ReturnData( self.OemCode, PullIndex, Pullcmd)
            return buffer, 1

        elif (data[self.Loc_Command] == 0xE7):  # 实时请求
            return self.RequestEvent.GetData(data), 2
        elif (data[self.Loc_Command] == 0x57):  # 应答返回
            return None,-1
        elif (data[self.Loc_Command] == 0x53):  # 刷卡
            return self.CardEvent.GetData(data),3
        elif (data[self.Loc_Command] == 0x54):  # 报警
            return self.AlarmEvent.GetData(data),4
        else:
            pass
            #print('not heart')
        return None,0

    def __init__(self,AcsNet):
        self.AcsNet = AcsNet
        TCPBaseCommand.__init__(self)
        self.HeartStatus = RTCPHeartStatus()
        self.RequestEvent = RTCP_RequestEvent()
        self.CardEvent = RTCP_CardEvent()
        self.AlarmEvent = RTCP_AlarmEvent()
        self.Serial = ''
        self.OemCode = 23456

class ControllerFactory: #Parte 9: fábrica de controladores 889-894
    def NewController(self,AcsNet):
        return AcsStandController(AcsNet)

    def __init__(self,Heartdata):
        pass
