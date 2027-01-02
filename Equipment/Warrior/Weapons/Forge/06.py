GUIDE=(85,1454,445,1082,476)
WIDTH=.665
WPX=588
FOCUS=(514,322,761)
GRIPDETAIL=(445,1142,855)
# BODY
# 斧背与阶梯头采用厚实的双面大倒角锻件，斧口单独由楔形截面向外收薄。
rock=[(219,196),(234,182),(340,182),(349,172),(349,154),(360,143),(389,143),
      (397,134),(397,97),(409,85),(481,85),(493,98),(493,123),(504,131),
      (581,131),(594,143),(594,159),(602,168),(668,168),(681,182),(681,191),
      (692,198),(739,198),(736,556),(541,533),(510,502),(467,478),(371,450),
      (351,427),(327,412),(233,412),(219,398)]
panel("Terraced summit and hammer poll",rock,54,'rock',13,ang=33,quality=1.24)
cut=[]
for a in np.linspace(0,1,18):
    y=194+371*a
    bulge=4*a*(1-a)
    end=794+13*bulge-2*a
    seat=729+5*bulge-3*a
    yt=y+5-12*a
    half=[(seat,yt,55),(seat+3,yt,56),(end-7,y,8),(end,y,1.2)]
    cut.append(half+[(x,b,-d) for x,b,d in half[::-1]])
# 单独确定最大外径，避免曲线离散采样造成尺寸累计误差。
correct=807-max(r[3][0] for r in cut)
for ring in cut:
    for j in (3,4):
        x,y,z=ring[j]
        ring[j]=(x+correct,y,z)
loft("Cliff | ground cutting surface",cut,faces_mat('steel','silver','rim','steel','rim','silver','steel','rock'),26,1.15,'steel')
# 以山字本身作为青铜抱箍。琥珀线位于外框与主脊之间。
def seal(t):
    """对山字三峰分别收边，保留内凹处的等宽灯槽。"""
    return [(311+t,216+t),(368-t,216+t),(368-t,340+t),(415+t,340+t),
            (415+t,141+t),(472-t,141+t),(472-t,340+t),(520+t,340+t),
            (520+t,216+t),(577-t,216+t),(577-t,394-t),(311+t,394-t)]
panel('Bronze | mountain seat',seal(-2),59,'bronzeD',3)
panel('Recessed amber seal',seal(2),61,'amber',1)
panel('Cast bronze | three peaks',seal(5),74,'bronze',10,ang=25)
lathe("Gunmetal shaft",445,[(316,36),(450,36),(485,32),(823,30),(875,29),(1150,27),(1370,30)],'iron',24,.86)
lathe("Grip | broad leather braid",445,[(836,32),(850,34),(1082,30),(1312,34),(1328,31)],'wrap',24,.82,quality=1.5)
for y in [841,1321]:
    band("Ferrule",445,y,34,17,'black',24,.9)
lathe("Pommel | square anvil",445,[(1327,48),(1346,73),(1365,83),(1427,83),(1433,81),(1444,81),(1454,72)],
      rings_mat('black','bronze','bronze','bronzeD','black','iron'),4,.93,phase=pi/4,corner=.145,ang=26,cap='iron')

