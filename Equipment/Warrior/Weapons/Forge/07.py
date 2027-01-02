GUIDE=(77,1462,508,1270,254)
WIDTH=.21
WPX=186
FOCUS=(508,1031,540)
GRIPDETAIL=(508,1262,603)
# BODY
# 大幅度斜切刀尖、厚背、双面凹槽与渐薄的右侧开锋。
blade=[]
for l,r,yl,yr,d,g in [(402,588,77,228,1.2,0),(404,587,120,257,16,0),
   (407,586,204,277,18,.05),(410,585,243,291,18,.76),(412,584,279,317,18,1),
   (431,576,697,706,19,1),(438,571,869,871,20,1),(440,570,901,904,20,.68),
   (441,570,918,922,20,.04),(443,568,1000,1000,21,0),(445,567,1066,1066,21,0)]:
    center=501
    w=2.2+8.5*g
    trans=[(l,.62),(l+4,.84),(center-w-2,1),(center-w,.96),
           (center-w*.65,.94-g*.43),(center+w*.65,.94-g*.43),
           (center+w,.96),(center+w+2,1),(r-28,.83),(r-26,.80),(r-3,.21),(r,.057)]
    half=[(x,yl+(yr-yl)*(x-l)/(r-l),max(.46,d*q)) for x,q in trans]
    blade.append(half+[(x,y,-z) for x,y,z in half[::-1]])
m=['steel','ice','steel','blue','graphite','blue','steel','ice','silver','silver','rim']
loft("Glacier | recessed fuller",blade,faces_mat(*(m+['steel']+m[::-1]+['blue'])),23,1.35,'silver')
# 独立叶形握柄，贴合双手长度，深蓝编绳与分段银色尾锥。
lathe('Grip | midnight braid',508,[(1040,35),(1140,39),(1170,37),(1270,34),(1370,36),(1399,40)],
      'bluecord',20,.81,quality=1.65)
lathe('Glacial counterweight',508,[(1386,42),(1394,48),(1401,49),(1406,50),(1439,58),(1445,52),(1462,8)],
      rings_mat('steel','silver','blue','blue','steel','iron'),8,.86,phase=pi/8,ang=26,cap='iron')
# 寒龙下颚的鳞甲从喉部向剑身逐层抬起。
for i in range(4):
    y=1119-i*21
    w=39+10*i
    plate=[(508-w,y-35),(508,y-15),(508+w,y-35),(508+w+4,y+6),(508,y+36),(508-w-4,y+6)]
    panel('Gorget lamella '+str(i+1),plate,35+6*i,'blue',4,'steel',quality=1.5)
# 几何塑形的龙额、鼻吻和眼窝同时向前后两个面鼓起，鳞片依原画分布。
sculpt('Frost dragon | brow and muzzle',[(945,503,511,21),(965,467,550,41),
       (994,439,579,61),(1018,424,590,67),(1040,429,592,70),
       (1055,446,572,66),(1067,467,547,54),(1086,499,518,42)],
       '@blue',48,5,True,.84,12,[(508,1040,23,14,22),(476,1026,16,9,-10),
       (541,1026,16,9,-10),(508,990,15,30,8)],1.75)
# 外侧银角渐细，顶部短角环抱刀根；侧面保持锻造厚度。
for s in (-1,1):
    def offset(points):
        """按刀轴对称布置左右角、鳞片与须。"""
        return [(508+s*x,*r) for x,*r in points]
    sweep('Swept silver horn',offset([(56,1046,0,27,32),(87,1048,0,28,30),
            (122,1065,0,22,24),(151,1081,0,14,16),(181,1089,0,6,7),(206,1088,0,.67,.8)]),
            '@steel',16,3,quality=1.62)
    for i in range(3):
        x=59+i*8
        sweep('Temporal scale',offset([(43,1051-i*14,0,26,40),
            (x,1042-i*14,0,23-i*3,32),(x+23,1031-i*14,0,15-i*2,21),
            (x+36-i*6,1011-i*13,0,.6,1)]),'@blue',10,3,quality=1.4)
    for face in (-1,1):
        sweep('Silver crown horn',offset([(21,997,face*48,13),(35,971,face*46,12),
               (43,953,face*38,8),(41,941,face*35,5),(33,916,face*31,.55)]),
              '@steel',12,3,quality=1.25)
        sweep('Carved eyebrow',offset([(6,1032,face*75,2),(22,1017,face*73,9),
              (41,1004,face*59,10),(68,971,face*39,.72)]),'@blue',12,3)
        disc('Eye | ice',508+s*33,1024,[(52*face,7),(64*face,7),(66*face,4)],'azure',12,.45)
        sweep('Ice tusk',offset([(28,1056,face*64,7),(27,1069,face*62,7),(24,1080,face*61,4),
              (19,1090,face*60,.55)]),'ivory',10,3)
        sweep('Silver whisker',offset([(15,1041,face*80,3),(40,1033,face*72,5),
            (68,1045,face*58,4),(93,1034,face*37,3),(125,1037,face*24,.55)]),'steel',9,3)
        sweep('Whisker curl',offset([(28,1046,face*72,4),(56,1053,face*62,5),
             (78,1054,face*49,4),(91,1046,face*32,.6)]),'@blue',9,3)

