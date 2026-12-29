"""京都: 紅葉の秋の午後 の仲間 (踏める敵) と、飛ぶ群れ。どの場面にも出るので、はじめに読む。"""
from pals import *

p = Prop("kyoto_critter", ao=0.3)
p.add(ball(0.3).at(0, 0, 0.3).mat("plain", "#ffffff", 0.7))
lite("kyoto")

p = Prop("kyoto_flock_body", ao=0.25, ground=False, ao_power=0.4)
p.add(ball(0.18).mat("plain", "#ffffff", 0.6, 0, 0.1))
wing("kyoto_flock", [(-0.12, 0.14, 0.0), (-0.16, 0.18, 0.12), (-0.17, 0.19, 0.24), (-0.14, 0.17, 0.35), (-0.06, 0.14, 0.45), (0.03, 0.09, 0.52)], 0.02, lambda x, y: "#ffffff")
