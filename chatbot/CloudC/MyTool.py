import os,base64
import struct

def bytesToHexString(bs):
    return ''.join(['%02X ' % b for b in bs])

def bytesToString(bs):
    return bytes.decode(bs,encoding='utf8')

def WordToBytes(Value):
    buffer=bytearray(2)
    buffer[0] = (Value & 0xff)
    buffer[1] = (Value >> 8 & 0xff)
    return buffer

def CardtoBytes(card):
    buffer=bytearray(4)
    buffer[0] = (card & 0xff)
    buffer[1] = (card >> 8 & 0xff)
    buffer[2] = (card >> 16 & 0xff)
    buffer[3] = (card >> 24 & 0xff)
    return buffer

def StrtoBytes(value,maxlen):
    data = value.encode(encoding="GB2312")
    data = data[0:maxlen]
    data = bytearray(data)
    if(len(data)<maxlen):
        ln = maxlen - len(data)
        data.extend(bytearray(ln))
    return data

def GetString(str,Maxlen):
    if len(str)>Maxlen:return bytearray(Maxlen)
    lst = bytearray(Maxlen-len(str))
    bstr = bytearray(str.encode())
    bstr.extend(lst)
    return  bstr

def China2BCD(strValue):
    if len(strValue)<18:return bytearray(10)
    strValue = strValue[0:18]
    data = strValue.encode(encoding="GB2312")
    value = bytearray(10)
    for i in range(8):
        h = ((data[i * 2]) << 4) & 0xF0;
        k = data[i * 2 + 1] & 0x0F;
        value[i] = (h | k)&0xff
    value[8] = data[16];
    value[9] = data[17];
    return value

def BCD2China(BytesValue):
    if len(BytesValue)<10:return bytearray(18)
    Value= bytearray(BytesValue)
    data = bytearray(18)
    for i in range(8):
        data[i * 2]   = ((Value[i]>>4) & 0x0f) | 0x30
        data[i * 2+1] = (Value[i] & 0x0f) | 0x30
    data[16] = Value[8];
    data[17] = Value[9];
    return data

def DecodeBase64(value):
    value = value.replace(" ", "+")
    value = value.replace("-", "+").replace("_", "/")
    ln = (len(value) % 4)&0xFF
    if(ln==2):value += "=="
    if(ln == 3): value += "="
    value = base64.b64decode(value)
    return value

def GetUnCode(value):
    #d = bytes.fromhex(value)
    strdata = value.decode('UTF-16', 'ignore')
    strdata = strdata.strip().replace("\0", "")
    return strdata

def GetNation(value):
    var = value.decode('UTF-16', 'ignore')
    c = int(var)&0xff
    nationality = ["汉", "蒙古", "回", "藏", "维吾尔", "苗", "彝", "壮", "布依", "朝鲜",
        "满", "侗", "瑶", "白", "土家", "哈尼", "哈萨克", "傣", "黎", "傈僳", "佤", "畲", "高山",
        "拉祜", "水", "东乡", "纳西", "景颇", "柯尔克孜", "土", "达斡尔", "仫佬", "羌", "布朗",
        "撒拉", "毛南", "仡佬", "锡伯", "阿昌", "普米", "塔吉克", "怒", "乌孜别克", "俄罗斯", "鄂温克",
        "德昂", "保安", "裕固", "京", "塔塔尔", "独龙", "鄂伦春", "赫哲", "门巴", "珞巴", "基诺"]
    if (c > 0): c=c-1
    if (c < len(nationality)):
        return nationality[c]

def GetChina(data):
    rec={}
    list = struct.unpack_from('B12sB4s8s70s18s30s8s8s', data)
    hasPhoto = list[0]
    rec["Name"]     = GetUnCode(list[1])
    rec["Sex"]      = chr(list[2])
    rec["Nation"]   = GetNation(list[3])
    rec["BirthDay"] = list[4].decode()
    rec["Addr"]     = GetUnCode(list[5])
    rec["Card"]     = list[6].decode()
    rec["Dept"]     = GetUnCode(list[7])
    rec["DateFrm"]  = list[8].decode()
    rec["DateTo"]   = list[9].decode()

    if (rec["Sex"] == "1"):
        rec["Sex"] = "男"
    else:
        rec["Sex"] = "女"

    if(hasPhoto==0x01):
        ln = 1+12+1+4+8+70+18+30+8+8
        photodata = data[ln:len(data)]
        if len(photodata) == 1024:
            SaveChianPhoto(rec["Card"],photodata)
    print(rec)
    return rec


def SaveChianPhoto(File,photodata):
    File = File+".wlt"
    try:
      #  Photodata = DecodeBase64(PhotoBase64)
        print(photodata)
        f = open(File, "wb")
        f.write(photodata)
        f.close()
        os.popen("PhotoConsole.exe " + File)
        return True
    except:
        return False