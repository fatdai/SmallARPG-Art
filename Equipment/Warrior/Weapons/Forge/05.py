GUIDE=(81,1454,512,1212,112)
WIDTH=None
FOCUS=(512,324,730)
GRIPDETAIL=(512,1260,523)
# BODY
# 横截面按俯视图转过约 11°。每条纵向棱角压出狭小银光，棱面沿长度连续收腰。
def hexshaft(name,rows,m):
    # 六棱车锻截面，横向对齐双银边。
    lathe(name,512,rows,m,6,phase=radians(19),corner=.043,ang=26,quality=1.15)
hexshaft("Striking cap",[(81,89),(86,98),(94,100),(98,97),(125,97),(128,100),(136,100),(142,94)],
          rings_mat('rim','silver','iron','graphite','iron','silver','steel'))
for i,(up,down,wide,neck) in enumerate([(139,366,100,74),(364,637,103,75),(635,932,106,76)]):
    # 两端向外延展，四周转折处压一条窄亮边。
    rows=[]
    for j in range(13):
        t=j/12
        r=neck+(wide-neck)*(abs(2*t-1)**2.13)*(.92+.08*t)
        rows.append((up+(down-up-10)*t,r))
    rows.extend([(down-8,wide),(down-2,wide-6),(down,wide-9)])
    hexshaft('Fluted iron %d'%(i+1),rows,rings_mat(*(['graphite']*12+['steel','silver','iron'])))
hexshaft('Neck',[(929,94),(948,84),(972,76),(1005,69),(1045,65),(1097,64)],'graphite')
# 承力短颈留出净握区，将参考图紧密的双珠稍向末端集中。
lathe("Collar | stepped bronze",512,[(1085,65),(1088,80),(1095,94),(1108,94),(1116,81),
             (1121,62),(1127,60),(1131,67),(1140,67),(1145,50),(1150,53),(1156,53),(1162,28)],
             rings_mat('brass','lightgold','brass','brass','antique','gilt','brass','gold','gilt','gold','brass','antique'),28)
lathe("Grip | turned bronze",512,[(1154,27),(1166,24),(1180,21),(1211,20),(1242,21),(1258,24),(1275,27)],'antique',20,ang=34)
for y in [1165,1261]:
    band("Fillet",512,y,26,6,'brass')
# 上大下小两颗实体珠，轮廓分段抛光，末珠以亮铜束腰。
lathe('Upper globe',512,[(1264,22),(1269,32),(1281,43),(1295,49),(1311,51),(1328,48),
                       (1343,39),(1353,30),(1357,26)],'brass',28,ang=55)
lathe('Pommel spindle',512,[(1352,29),(1358,30),(1362,22),(1375,21),(1379,26),(1383,25)],'gilt',20)
lathe('End globe',512,[(1378,21),(1385,31),(1398,39),(1410,42),(1421,41),(1433,36),(1446,24),(1452,12),(1454,5)],'antique',26,ang=58)
band('End globe | equator',512,1411,43.6,12,'gold',26)

