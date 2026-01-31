import os
import sys
import io
from PIL import Image, ImageFilter
from klein import Klein
from twisted.internet import threads
import requests
import shutil
import time
import math

# to use: 
# python3 airquality.py (non-https, local)
# python3 airquality.py https (with https certificates)
# sudo nohup python3 -u airquality.py https & (production, with https, in background)

##uses source tiles from waqi.info, hitting only once every 24 hours per tile to avoid over-using waqi.info.

##needs simplification and style corrections
##needs time improvements
def time_usage(func):
    def wrapper(*args, **kwargs):
        beg_ts = time.time()
        retval = func(*args, **kwargs)
        end_ts = time.time()
        print("elapsed time: %f" % (end_ts - beg_ts))
        return retval
    return wrapper

##if using https set your key and cert files
privateKeyPath = '/etc/letsencrypt/live/domainname.tld/privkey.pem'
certificatePath = '/etc/letsencrypt/live/domainname.tld/cert.pem'

##cached data folder (images from WAQI and processed images)
cachePath = 'cache/aqi/'

##WAQI token (http://waqi.info)
token = "<fetch from secure storage, register at https://aqicn.org/faq/2015-09-18/map-web-service-real-time-air-quality-tile-api/>"
uri = "https://tiles.waqi.info/tiles/usepa-aqi/{z}/{x}/{y}.png?token="+token

def cacheDir(z):
    return os.path.join(cachePath,str(z))

def WAQIfilename(x, y, z):
    name= "waqi_"+str(z)+"_"+str(x)+"_"+str(y)+".png"
    return os.path.join(cacheDir(z),name)

def processedFilename(x,y,z):
    name = "processed_" + str(z) + "_" + str(x) + "_" + str(y) + ".png"
    return os.path.join(cacheDir(z), name)

def WAQIgetTile(x, y, z):
    url = uri.replace('{z}',str(z)).replace('{x}',str(x)).replace('{y}',str(y))
    status = -1
    try:
        r = requests.get(url, stream=True)
        status = r.status_code
        if r.status_code==200:
            with open(WAQIfilename(x, y, z), 'wb') as f:
                r.raw.decode_content = True
                shutil.copyfileobj(r.raw,f)

            return r.status_code, Image.open(WAQIfilename(x, y, z))
    except:
        print("Exception ", sys.exc_info()[0])
    ##any response other than 200 just return a blank image
    return status, Image.new('RGBA',(256,256),(0,0,0,0))


def fileLastModified(fn):
    if os.path.isfile(fn):
        stat = os.stat(fn)
        return stat.st_mtime

    return -1

def overaday(filetime):
    ##is file over 24 hours old?
    return (time.time() - filetime) > 86400

@time_usage
def processedCacheHandler(x,y,z):
    l = fileLastModified(processedFilename(x,y,z))
    if l == -1 or overaday(l):
      #  return process(x,y,z,256)
      return maketile(WAQIcacheHandler(x, y, z))

    if os.path.isfile(processedFilename(x,y,z)):
        return Image.open(processedFilename(x,y,z))

    return Image.new('RGBA',(256,256),(0,0,0,0))

def WAQIcacheHandler(x, y, z):
    l = fileLastModified(WAQIfilename(x, y, z))
    ##no cached file or over 24 hours old
    if l == -1 or overaday(l):
        return WAQIgetTile(x, y, z)[1]

    ##sanity - already covered in above, but double check there is actually a file there
    if os.path.isfile(WAQIfilename(x,y,z)):
        ##keep same format as fresh tile
        return Image.open(WAQIfilename(x, y, z))
    # all else fails - blank tile
    return Image.new('RGBA',(256,256),(0,0,0,0))


def ImageMerge(i1, i2, coords=(0,0)):
    originalmode = i2.mode
    if not i1.mode == "RGBA" or not i2.mode == "RGBA":
        i1 = i1.convert("RGBA")
        i2 = i2.convert("RGBA")

    r, g, b, a = i1.split()
    t = Image.merge("RGB", (r, g, b))
    m = Image.merge("L", (a,))
    i2.paste(t, coords, m)
    return i2.convert(originalmode)

epsilon = 12
def square(size,rgbacolor):
    ##remove grays
    if abs(rgbacolor[0]-rgbacolor[1])<epsilon and abs(rgbacolor[1]-rgbacolor[2])<epsilon:
        return Image.new('RGBA',size,(0,0,0,0))
    i = Image.new('RGBA',size,(rgbacolor[0],rgbacolor[1],rgbacolor[2],128))
    return i.filter(ImageFilter.GaussianBlur())


def checksquare(img):
    colors = img.getcolors(img.size[0]*img.size[1])
    colors.sort(reverse=True)
    if not colors == None:
        if len(colors)>1:
            if colors[0][1]==(0,0,0,0):
                return square(img.size,colors[1][1])
            else:
                return square(img.size,colors[0][1])
        if len(colors)>0:
            return square(img.size,colors[0][1])
    return square(img.size,(0,0,0,0))

step = 16
##assumes divisible by step
def maketile(img):
    s = int(img.size[0]/step)
    outimg = Image.new('RGBA',img.size,(0,0,0,0))
    for x in range(0,step):
        for y in range(0,step):
            coords = (x*s,y*s,(x*s)+s,(y*s)+s)
            cutImage = checksquare(img.crop(coords))
            outimg = ImageMerge(cutImage,outimg,coords)


    return outimg

def tileXYiterator(size,x,y,z):
    extent = pow(2,z)-1
    for ix in range(x-1,x+2):
        for iy in range(y-1,y+2):
            wx = ix
            wy = iy
            if ix<0:
                wx = extent
            if iy<0:
                wy = extent
            if ix>extent:
                wx = 0
            if iy>extent:
                wy = 0
            yield wx,wy, (ix-(x-1))*size, (iy-(y-1))*size

def process(x,y,z,size):
    i = Image.new('RGBA',(size*3,size*3),(0,0,0,0))

    for items in tileXYiterator(size,x,y,z):
        img = maketile(WAQIcacheHandler(items[0],items[1],z))
        i = ImageMerge(img,i,(items[2],items[3]))

    i = i.filter(ImageFilter.GaussianBlur(radius=step/2))
    i = i.crop((size,size,size*2,size*2))
    i.save(processedFilename(x,y,z))
    return i

##callback helper
def ImgCallBackBytes(img):
    img = img.resize((256, 256))
    imgBytes = io.BytesIO()
    img.save(imgBytes, format='PNG')
    imgBytes = imgBytes.getvalue()
    ##python2
    # return str(imgBytes)
    return imgBytes



##set up endpoints
app = Klein()

@app.route("/aqi/<int:x>/<int:y>/<int:z>", branch=True)
def aqiHandler(request,x,y,z):
    global work
    if not os.path.isdir(cacheDir(z)):
        os.mkdir(cacheDir(z))
    request.setHeader('content-type', 'image/png')
#    work = threads.deferToThread(WAQIcacheHandler,x,y,z)
    work = threads.deferToThread(processedCacheHandler,x,y,z)
    return work.addCallback(ImgCallBackBytes)

@app.route("/")
def info(request):
    request.setHeader('content-type','text/plain')
    return "Air quality data provided by the World Air Quality Index project and the EPA.\nSee http://aqicn.org/ and http://aqicn.org/sources/ for more information."

##set up https if needed
https = False
for v in sys.argv:
    if v.lower() == 'https':
        https = True

endpointdesc = 'ssl:8088:privateKey='+privateKeyPath+':certKey='+certificatePath

if not https:
    endpointdesc = ''

##double check cache dir is there
if not os.path.isdir(cachePath):
    os.mkdir(cachePath)

#run the service
print("Running on 0.0.0.0")
app.run('0.0.0.0', 8088, endpoint_description=endpointdesc )
