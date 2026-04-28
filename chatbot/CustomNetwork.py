from twisted.internet import protocol, reactor, endpoints
import threading,time,datetime
from CloudC import CloudC
from CloudC import MyTool
from CloudC import AcsCommon

class CallBackFuntionCmd():
    def __init__(self):
        protocol.Protocol.__init__(self)
        self.cmdcall = None
        self.Cmd=''
        self.TimeOut=False
        self.CmdHasResult=False
        self.OutTime=50

    def SetCmd(self,cmd,outtime=50):
        self.OutTime=outtime
        self.Cmd = cmd
        self.TimeOut=False
        self.CmdHasResult=False
        self.thread = threading.Thread(target=self._CmdOuttime)
        self.thread.start()

    def RunCallBack(self,Rxdata):
        if not self.TimeOut:
            self.CmdHasResult=True
            resault= Rxdata[7]==0x06
            print(self.Cmd,MyTool.bytesToHexString(Rxdata) +str(resault))  #
        self.Cmd=''

    def _CmdOuttime(self):
        time.sleep(self.OutTime/100)
        self.TimeOut = True
        if not self.CmdHasResult:
            print(self.Cmd, "超时")

class AcsNet(protocol.Protocol):
    def dataReceived(self, data):
        if not AcsCommon.CheckTCPRecData(data):
            return
        if not self.Acs:
            self.Acs = CloudC.ControllerFactory(data).NewController(self)

        rrdata,etype = self.Acs.GetControllerData(data)

        if etype != 0:
            print(' 接收:' + MyTool.bytesToHexString(data))

        if etype ==  2: # Request
            open  = 1

            relay = self.Acs.RequestEvent.Reader
            opentime = 1
            Card = str(self.Acs.RequestEvent.Card)

            Name = "姓名"
            if self.Acs.RequestEvent.Record.get('Name', None) != None:
                Name = self.Acs.RequestEvent.Record['Name']

            Note = self.Acs.RequestEvent.Record['Note']
            Time =  datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            Voice = "应答语音"

            rrdata = self.Acs.RequestEvent.ReturnData(open,relay,opentime,Card,Name,Note,Time,Voice)
            self.transport.write(bytes(rrdata))
            print(' 发送:' + MyTool.bytesToHexString(rrdata))
        elif rrdata!=None:
            self.transport.write(bytes(rrdata))
            if etype != 0:
                print(' 发送:' + MyTool.bytesToHexString(rrdata))
        else:
            self.CallBack.RunCallBack(data)

        self.stringReady.set_acs(self.Acs)

        self.firstLink = False
        data=None

    def SendCmd(self,cmd,data,outtime=50):
        self.CallBack.SetCmd(cmd,outtime)
        self.transport.write(bytes(data))

    def __init__(self, stringReady):
        protocol.Protocol.__init__(self)
        self.firstLink = True
        self.CallBack = CallBackFuntionCmd()
        self.Acs=None
        self.stringReady = stringReady

    def connectionMade(self):
        print("connection made")

    def readConnectionLost(self):
        print("readConnectionLost")
        self.transport.loseConnection()

    def writeConnectionLost(self):
        print("writeConnectionLost")

    def connectionLost(self, reason):
        self.firstLink = False
        print("connectionLost", reason)
        self.transport.loseConnection()

class EchoFactory(protocol.Factory):
    def buildProtocol(self, addr):
        return AcsNet(self.stringReady)

    def Stop(self):
        pass
        #reactor.stop()

    def __init__(self, stringReady):
        protocol.Factory.__init__(self)
        self.stringReady = stringReady

class CustomNetwork():        
    def start(self):
        self.EchoFactory = EchoFactory(self.program)
        endpoints.serverFromString(reactor,self.Port).listen(self.EchoFactory)
        reactor.run(installSignalHandlers=False)

    def __init__(self,port, program):
        super(CustomNetwork, self).__init__()
        self.Port=port
        self.program = program



