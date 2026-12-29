"""ニューヨークの空。青い夜と、町明かり。  python3 sky_newyork.py"""
from skykit import *

c = gradient([(0, "#8a5f9c"), (6, "#4a4a9a"), (25, "#23306e"), (90, "#101a48")])
save("newyork", c, "#7a5a98", 0.5)
