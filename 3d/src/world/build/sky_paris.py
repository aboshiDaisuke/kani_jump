"""パリの空。桃色の夕焼け。  python3 sky_paris.py"""
from skykit import *

c = gradient([(0, "#ffc58f"), (8, "#ffa9a0"), (24, "#d79ac8"), (50, "#8f94dc"), (90, "#6b7fd0")])
save("paris", c, "#ffc9a0", 0.45)
