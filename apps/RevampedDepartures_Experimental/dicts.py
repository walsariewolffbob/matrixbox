
css = ""
try: from css import _css as css
except: pass
from font_large import font_large
from font_small import font_small
from font_mini import font_mini
_LIST_ICON_ART = (
    # One width per font, the same for every icon: mini 5, small 9, large 9 px.
    (2, 6, 5, {      # mini: 5 px high
        "TRAIN": [".###.", "#...#", "#####", ".###.", "#.#.#"],
        "METRO": [".###.", "#...#", "#####", "#.#.#", ".#.#."],
        "TRAM":  ["..#..", ".###.", "#...#", "#####", ".#.#."],
        "BUS":   ["#####", "#...#", "#####", "#.#.#", "#...#"],
        "SHIP":  ["..##.", "..##.", "#####", "#####", ".###."]}),
    (1, 8, 9, {     # small: 7 px high
        "TRAIN": ["..#####..", ".#.....#.", ".#.....#.", ".#######.", ".#.###.#.", "..#####..", "#.#.#.#.#"],
        "METRO": ["..#####..", ".#######.", ".##...##.", ".##...##.", ".#######.", ".#.###.#.", "..#...#.."],
        "TRAM":  ["...###...", "....#....", "..#####..", ".#.....#.", ".#.....#.", ".#.###.#.", "..#####.."],
        "BUS":   [".#######.", ".#.....#.", ".#.....#.", ".#######.", ".#.###.#.", ".#######.", ".##...##."],
        "SHIP":  ["....#....", "...###...", ".#######.", ".#.#.#.#.", "#########", ".#######.", "..#####.."]}),
    (0, 14, 9, {    # large: 10 px high, 2 px strokes (the bus 1 px)
        "TRAIN": [".#######.", "#########", "##.....##", "##.....##", "#########", "#########", "##.###.##", ".#######.", ".........", "#.#.#.#.#"],
        "METRO": ["..#####..", ".#######.", "##.....##", "##.....##", "##.....##", "#########", "##.###.##", "#########", ".##...##.", "##.....##"],
        "TRAM":  ["#########", "...#.#...", "....#....", ".#######.", "##.....##", "##.....##", "#########", "##.###.##", "#########", ".##...##."],
        "BUS":   ["#########", "#.......#", "#.......#", "#.......#", "#########", "#########", "#.#####.#", "#########", ".##...##.", ".##...##."],
        "SHIP":  ["....#....", "...###...", "...###...", ".#######.", ".#.#.#.#.", ".#######.", "#########", ".#######.", "..#####..", "...###..."]}),
)

PLAT_MAX = 4                # letters of a platform that fit on a sign
def plat_text(value):
    return str(value or "").strip()[:PLAT_MAX].strip()
def plat_width(text):
    # mini-font letters (each starts with an empty column) and one more lit column after them
    w = 1
    for ch in text.lower():
        g = font_mini[ch] if ch in font_mini else font_mini["_"]
        w += g[0] if isinstance(g[1], int) else len(g[1])
    return w
def make_plat_sign(text, color):
    w = plat_width(text)
    rows = font_small["fontheight"]
    cells = [[1] * w for _ in range(7)]          # 1: lit, 0: dark (a letter)
    x = 0
    for ch in text.lower():
        g = font_mini[ch] if ch in font_mini else font_mini["_"]
        num = isinstance(g[1], int)
        gw = g[0] if num else len(g[1])
        for r in range(1, 7):                    # the letters start on the second row of the box
            if r >= len(g): break
            for c in range(gw):
                if (((g[r] >> (gw - c)) & 1) if num else (g[r][c] != "0")): cells[r][x + c] = 0
        x += gw
    lit = str(color)
    glyph = [w]
    for r in range(rows):
        glyph.append("".join((lit if v else "0") for v in cells[r]) if r < 7 else "0" * w)
    return glyph

def flag(flag):
    flag = flag.lower()
    if flag == 'se':
        data = 'iVBORw0KGgoAAAANSUhEUgAAAB4AAAAUCAIAAAAVyRqTAAAANUlEQVR42mPkDuhkwA2+FJRDGDwT8CnDCpgYaAZGjR41Gj9g/H9gNEBQAmQ0o48aPWo0KQAAQwkJrYRMj/IAAAAASUVORK5CYII='
    elif flag == 'dk':
        data = 'iVBORw0KGgoAAAANSUhEUgAAAB4AAAAUCAYAAACaq43EAAAAUElEQVR42mO8wGP8n4FIoP/5zGcGBgaGi7wmvAwUAhYS1VNsIQwwMQwQGLV41OLhZzHj/////48sH5NYZDJAi8zRxDVq8ajFQ9fiz1BMMQAA144RM3CaPTgAAAAASUVORK5CYII='
    elif flag == 'lu':
        data = 'iVBORw0KGgoAAAANSUhEUgAAAB4AAAAUCAIAAAAVyRqTAAAAL0lEQVR42mN8r63LQBvAxEAzMGr0sDCa8f///6MBMmo0bsDCuOTeaICMGj0gRgMAMnEF8FDcjm4AAAAASUVORK5CYII='
    elif flag == 'no':
        data = 'iVBORw0KGgoAAAANSUhEUgAAAB4AAAAUCAYAAACaq43EAAABt0lEQVR42u2VsUscQRjFfzO34242nibuBS1O1EowMVwhSNJe2jRp8gekSRcQ/xJLG8GAgulsBEELGwmJGIgkkYQQIhxXZC8hp0vudncmxd5phD01K2ihr5z3zTy+N+/jEz/vjhvS0GxigoDbX7aZ2azxojwFNx2Wd+Z4HOxSmywji0WQkiyQQJ2LR11ySbh6whZRlM5EEYecEEfnQoAxEIYJnzFclvb9dKbRwBwcgNHHH8/lIA7RfwLw/ezCfR/fpDNGQ6zhxh36wyqYEEJFsbkP4w8o7O2CYwMim/Bi1UlnhAAh0W+3WFnbgt5esBXzL1f5MHkPOTwIvyLAZBIWOE9+A/kTq3pcGLgF2kClBkHj3HNsEcWnl2ndcsAk9p/lzmkdz77+nt5x2+qv31jbeMerhQ3oUjx/9ojSxBhyaLCV+kxW14XxOwjrVrj6R1ha3+FpeRpsl+1Ps5SGC1D5DLZ9fNT+x+ra6MSJ4+TtV6haLggFKsee6qb0fpMf9x8i+wrZx0l6Hh23k+uCkEn3bcQx5BTScZGel10Yy+ocqDZn/vlHYxJ7lUr4c6zF6+10YcL5S9DN/wU4FZnycREEhwAAAABJRU5ErkJggg=='
    elif flag == 'fi':
        data = 'iVBORw0KGgoAAAANSUhEUgAAAB4AAAAUCAYAAACaq43EAAABJ0lEQVR42u2WvUoDQRSFvzuTGIwIRg1E1MKApZ0/mDYQGy2sJODPA9j7FvoA+gS22ol2FhZaWGhlEYQ0EkLcFZfVLGOxSRHZGJhgVMxpBu6dy5k5c+7MiDHGAC5tML99yM3FPUymwkCpwupmjtODIt0g1hiH6TEUP4Q+8e8hFpGIWPfEsr53bKISWglKKc6uHqg9uTAYDxOvPpnpMfKLWTy/TtiNFsSM70ZXGgMGmBqFoQTUgzAe1/DsQbkKWoPY9vFMuvOsJinAewDJAZjN/E1zxShV+FrqFCQ/Se14UK6BVvZSFzaWaGcuEeHy9hGn+gKJhrkcj/TECMsrc/hvgb25TIfKhZ0jrs/vWh6Jta0cJ/vF7z3jqHVZbrJ/Zf4z4uYPxO018Qfd3Vg8ljbJjwAAAABJRU5ErkJggg=='
    elif flag == 'cr':
        data = 'iVBORw0KGgoAAAANSUhEUgAAAB4AAAAUCAYAAACaq43EAAACw0lEQVR42sWWzWtUZxTGf+97752vZkyaZGJIJzFZaEKoG9sUiljyBaWoS4Uo2ELBnRZK0oV/QbsTEVwVSndFaVIKFVeVJlE6bZqQEj8xlEhwJtr5yDhfd+69x0Vm0d28gxQP3N3zPofnnOecc9W9xP5d3kDYQNwULEphey6BtrBrNQC8cBgd+Hh2CCVinFibgFzbpjOXZWgnjRtrQzkOdrSLsNNBv/bo2hdiYCdN+4s8nq2NFTeN7kKW5aPTWB1xKmvPyYnDxlfjVCOK6uwG+Zzms0+ztGeKDN9epRSPvr5i5XnEyxYL5z/h4vU51uwkxe0sK4ktFkZdti78Q/nDLF/PzvHD3DlUPYRVd5srdp9nmoKqwHvfzvPbmQvcOT7O2JXfGXrUSyzTxcjDLH0nhtGrNUYuf0fRf4GXh2bdVlszZ5pgFOHKSyrtPfxMjJ5shsHEfroXF4nVS+wemmLD1lhJj2O5HBW/jheJNjeatBA5kOLIQRER2RwclAeN56WPp+VJa1SiRMxmQHyf3R/nqT9L83J1hY7JKVQoRO7mL7S9exinv5/206dAKcPZNAy/WNxTl/pDlkC8fEFERJZBCvPzIiISVCrGiluqz9/als3JKRERefz+mNzv7RMRka2Zs7IOIkFgzGWbL7mA+MQ41sABSqkUkdFR/GSSUiqF1d3Nvo/G2fOyeamrhl9FRFxZS8mv/+nQbRDvpxsiIm4DY8SnZj7/PmOm1/Zjle3oN0d0R+KDQ5RvLeFXq8RPTlPbeMIXy+VCPjJU1qpumfApOGu42RWQY+SdQa79eZWBqVHY3ia7WeDixCXurv8FJGi+OhpsuvNL85NiOQT/liGo0tsTxtGKp+ka4KATcfBrxj22Wzqifh39doigpkhXo3sz+5ZCRxzwXXNjtZx4z43okA3UG1WwoYU73NI9/r/+QIpvIvErfYmMzokhvSQAAAAASUVORK5CYII='
    elif flag == 'bg':
        data = 'iVBORw0KGgoAAAANSUhEUgAAAB4AAAAUCAIAAAAVyRqTAAAALklEQVR42mP8//8/A20AEwPNwKjRw8JoRoZpeaMBMmr0wCS+a2pCowEyajRuAAC2awU1F7negAAAAABJRU5ErkJggg=='
    elif flag == 'jp':
        data = 'iVBORw0KGgoAAAANSUhEUgAAAB4AAAAUCAIAAAAVyRqTAAAA7klEQVR42mP8//8/A20AEwPNwNA0moWgin8/fz2dufrFsm1fr9xhYGDg1lGRiPaWTgthYmfDr5ERfzT+fPrqgnf2l4s30cR5DTT0t0xhlxYj0+h/P3+dNo/GNBduusmJJXjcji+sn85cjctcBgaGzxduPJu9lsxofLF0K/7QxK8An9Ffr93Db/SXK3dolfgYmZjINJpbSwm/0fgV4DNaIsYHv9ES0d5kGi2dFsJroIFLltdAQyothEyjmdjZ9LdMwWo6JMswsbGSnxsZGBj+/fr9bNaaF0u3QtIDj66qRJSXVFoIfnOJMnq0vKYWAADGDFTwIa4HKwAAAABJRU5ErkJggg=='
    elif flag == 'nl':
        data = 'iVBORw0KGgoAAAANSUhEUgAAAB4AAAAUCAYAAACaq43EAAAAPElEQVR42mNcJ6Pxn2EAABPDAIFRi0ctphlg/P///ycGBgZeOtv7eTSORy2mXapWdOserSRGLR61mCoAAE+xCPdcTrENAAAAAElFTkSuQmCC'
    elif flag == 'ch':
        data = 'iVBORw0KGgoAAAANSUhEUgAAAB4AAAAUCAIAAAAVyRqTAAAB70lEQVR42rVVPW8TQRB9M3PnDyXh/JGEKBiLAkr+AD0lEhUFf4SOnj9BhxAllNDzB2iQoECRCVbC2T7s4PPtzQ6FY2yR2GcTmGq1u/Nm9PbtG/rYDrFO0MLa1soIsF6Y8/MqAf8jaCG43B3PoUstQxhA7WrQRD7JpRndfPlMogYATXonT59onPBOAFuFTgVcM2k3C2/fuPOh83vv092W+/xVDkrwq6B5BSiEwIQAMNVBPN3WQQxTBAsXNiOE4X9klgICHYHjPnx+fuRzjfs6AmgCBZXBUQi/PnTupRFReRtQ7o/Dw32wzKpK2GqDT6ReBcSynzYeXtr7Ba4J5rz7pu1Xz3cePLI0heaQUKI6iADATJM+1EGEKtXR2zdHDx8H15nK8ofeL+/aDFJrcmULla2LmpFaY57f2FsmE8Z/i2CJmqGD2KdnhYTkvVOijXTtPVW2p8+o/XF4uH/r3Xup7QLQwfcv9++54+JnXKKQgLWXWJpAoEPAp/A6q6quc+S6Ez9M/kp8HnythAggAibSrC+KT5p1f9aVvTLMYFj2J5d7yDSBAQeQTNkAILVdkMAB3lZ/9CJ7MlCVLBsPX7/gqAnAJ7FlY6pSoWtT8SgQwHnXOfdQAsKWIGTo1f1aAebgwGbThcDFuBtMGSrLpgPsF7Z54KZ7ex53AAAAAElFTkSuQmCC'
    elif flag == 'fr':
        data = 'iVBORw0KGgoAAAANSUhEUgAAAB4AAAAUCAIAAAAVyRqTAAAALUlEQVR42mNkUJjPgBv8v5+AR/arthMeWSYGmoFRo0eNHjV61OhRo0eNpp3RAAw6BIfltkHQAAAAAElFTkSuQmCC'
    elif flag == 'lt':
        data = 'iVBORw0KGgoAAAANSUhEUgAAAB4AAAAUCAIAAAAVyRqTAAAALklEQVR42mP8u1OYgTaAiYFmYNToYWE0C/NGw9EAGTUaN2A8qK47GiCjRg+I0QAbewPs2Z/UegAAAABJRU5ErkJggg=='
    elif flag == 'be':
        data = 'iVBORw0KGgoAAAANSUhEUgAAAB4AAAAUCAYAAACaq43EAAAAN0lEQVR42u3NMREAIAzAwFBL+LeCBVBQkEAnWJI5d9+ATaE9KLU6mZNoly/4lLCwsLCwsLDw+w6cIgcVPp4cAgAAAABJRU5ErkJggg=='
    elif flag == 'uk':
        data = 'iVBORw0KGgoAAAANSUhEUgAAAB4AAAAUCAYAAACaq43EAAAFU0lEQVR42sWWfUyVZRjGf89z3gMShy+BwzHJNE1FRNN0SZmYpRlSS2vZVs02tU9LndGwhJoVkTasluL6Wqk5tAYVKVlLJwlmSGghSgoDLU0PkJzDx9F837s/XjjGzMr+6f73/riu936u696rMl/Y4it4t4L2xhMQEw3uCLAsEHrHES93Lc3g49wZHEqZTHtNHcpwEuqJZ+SxKua/WsY7mRthiLt3nwIcGk75odWHK20cC+anYaxYlh7x9KKp5K/6ijfeK6ej7ij0jYH4ixD4t6EArcHrh9Y2XGnjWfzITcyJ8TK46GW0/+sy4lxOcrPTqd+fQ2b2TFxRYVB3DLztNlt1iYAODc3tUHeciFHDyFq3hOplo1m+Mw81fSLVn+xCH78ljR+GXYvvyx0kRIayYvntNOzLYenyWUTGhtsEmjsAjfobAnZOQ0sH1P1C1JgksjcuoTprBLm78tBTU9n3aQXRm4sZc7IeTpR+LebdGXIQZP/wceLfXiY90ew/K5nPlYhr4LMC6ZL26EciInJwZJpU4pG9xhXyY+JYERG5K3ubQIa40tZK1ge10rhjj8jDD8oRkO/jB0lLYVFwbkBEIDlf5uSVy/bVm6R2TKp8A1I9eLQ0v70+WHjS65e5T66X2cu2innOvADYPHtG5ueXyX2PvS8H1mwQ84HZchikut9Qad5UHJxTfaRFHnhsoxD2hKgJcz6U1pYuptw7mcX3DWZAZRVNz70E2sA990FiZqZfsNYDyZPpqj2EcjgxPPGM+rkKUKimw3Tm5XO0rgnP00uInn5zsKfWe4bXC8rYubuBKHcESkRs3XZ14g9YRMS4gsXnvC0opxNlONAODU6N6Q9Qm5rBmZ/qUYYTI64vSd9+TognFnwdEBcb7BfTRLoCAHQGfscVHgphYbYmaodMkB45WmJhmoJyOEAr20qmSQ+3nrA6Om2rdatKh1+GUgoMw1a1CJwzeznR4VBopenxp6rU/S/ZqUZ0FBjaniGC+VvbBeT+KTT/UxhhAxPPG1EE0+rNXGndbVIBy0Kke9Xm+VU7E/vxZ5OrnquFPVMsC62V/RzdmzkvLoTAaT8hhsNOOA1UaOh5Bh2doMEM/M7B1AwCPeKK70tSRQkhnjgwLSzLBlJao13hwfYz/k5CI0IAw/7iWUu38GtjKylJHhY8dCMpnj7B4q6aQ/zy8kpiXU5ishbBoOE4wgCHA8SyBabA6OeGkJBeb9f25U68768DJQx45im8ySNYVdTE7uJy4hNc6OK8IvoEOrhzypAgqL/8O2rG3URjShJXnqqnY/holhRUMe+V7ZimhaG7j7JSOJQGERa+WcGCrE20+W37RN1yHRHjx+PfUU7lyGR8qVO4+fhe+l+dyGfFB+HYyfbgZfGXVcgP10yUWpBzt98qJz7ZKquK6uSq2ZsFZkrq3MKLnsw7lpYK3Caxw3IkJ7dUWrvM4NzTn2+TfYNGyWEQ6/57pGnrdtGJ7nA691RRM3YSTZOuJ+nyPrhLSln7SAHXrT/N4lmv0VDyDeChf0LERVWaEBsODKTlVx/Ln9nMVaOe58VXv8J3VoiaMY3RDfuJ+7SU/TtrCKRPQdeMnUTjhHGMGBBOwpZtrJ63hvEbfCyYsZKjX+yGofHQPwaQv/WqnbPAHQnDBnD6VDvZmYUMSnmenNxS2s5aRN8xnWuOHiChZBvG8IQQfisqoSAkmVXrK6kvzIcwpw0ogHWJ90UETLH/ZBIiaT3p44VnP2LNuj0smncDCxdOJSpjGsbqx9/yv7FhLw2bVkCYAUPd/w3wrwhINwFPJC0n2sjOLOS1t3fx+PyJ/AG47KznggSF7AAAAABJRU5ErkJggg=='
    elif flag == 'hu':
        data = 'iVBORw0KGgoAAAANSUhEUgAAAB4AAAAUCAYAAACaq43EAAAAV0lEQVR42mO8pKzziWEAAAsDAwPvQFjMxDBAYORZzHiagev/gCQukeT4gfHx/////48mrlGLh5XFLPE7ugcmOzFUqQ9MAcIgLD+auIZ5qmZgYPg8EBYDALhgDVyOgpKcAAAAAElFTkSuQmCC'
    elif flag == 'us':
        data = 'iVBORw0KGgoAAAANSUhEUgAAAB4AAAAUCAYAAACaq43EAAADJElEQVR42sWT20/TBxhAT28g1EJb2tpy6QUFagsWmTIql7HiMgQzcC7O7W1ZtixZsr0s/Ad7XZY9zbclyxZdppLhFIUgq4xCBCXKWkDpkBZ7AVp7AYpMfnvYX9A+rOf9y5dzvnyiQ60DazVmnWLi2iTNZ5t59jxGJLiBs8OOZ3CK46cbiWymeP53GGdnA57BKewuB+nCIt7/5Rs+Yo1l5GSLSOf8Sqg1H2Jn/QXSshIKZRJS27sUv3xFeiuDolyNRCwinthGIQiktjKojFpW/FEGqgu4WKUkIZZmvViaSmdSy4F1hc2oxRfYwKArRV5UwNKCn/rGahaDm2hVctRKOb6ZJxx1VBOOvGDDt4Lt5+9RV5SgJnukmjIFTbYq7t6axdnlYD2WZmE5zKk2G2Mjc7R1NRJLbvHAu0pnm52x0TledzkQq5SMWFyYhBQr0gPZpxbXfZaUySSKM+12bnt8WC16NOqD3L1xn55zTsbvP8FYocaoV3Nn0EN3fwuP/BFWl8JcqpHxTvE/RCUF2RtXlqtoshm5eW0S19lmQusJPA/99JxzMjw0zZs9J9iIpRmbXqDnfCvDv01zyuWgYGcXw6UB9Ic16HNILRLVfpqUyqSK97qbuD4yR31tBQZtKTev/sn5D99geMKLpVJDdaWGoSv36P+gg5mFNVaeRvh2b5W+3U2COaSWmqq0NDeYufLDKL0XOgiEYoxO+ui/0M6vP/3BmXedRDdT3Bh/TN/Fdq5ednO6z8lBnZq4+xmSMiUySWH2xhLrfzfubrNxZ2oRq0VPmUqO+9Ysb/WeZGLOj7FcjUFbyvjvM3T1nmD+aYiAx8u94GVaNQfIBRFHPkk22E2Kx+55aluspLYyhCJxbCYd3gd+ak8eYTuzRzAUw27U8tdDP3UtVlYjCb4Mz/O5SkIol9RvdzZQoVNCegdHvZGNeBqDRsFxuwnJ/j6Nx8zEE9uUlRTx2jELYkHgaE05dTYzVdcXeRWJ8jKXdxIEIQko+J+Rers/znl4TxCxD4hyWRx1z5IP8pd66Yuv82N8m8q8GOcttSjw3Y9CXlIPUbyWD+N/AWd4LqAkA3zEAAAAAElFTkSuQmCC'
    elif flag == 'au':
        data = 'iVBORw0KGgoAAAANSUhEUgAAAB4AAAAUCAIAAAAVyRqTAAAEdklEQVR42o2UW2yURRSAzznz33b/3QVLtSlQ2yIgKdcgSvASbg1CNCCiREJUVIhKSTTw0FjkEeWhGiEmooACCUYlGo0PSIBSYkAMMSgUFBVoLax06dJu9/JfZ44PtUtLi/E8zcw5882Zc8PO+s3OqFGbM4ntHx2CwBO6sf6JKfXN+3fNfbLh2wvSc0DhM6vmb6lG1fLbfU1dXTmPBDJDryACISlWxZOi0FvxCVLTtmnt+xoWjZ0+Xl7PAAAgIILs7CkfV7F94+JdJWk79D4sm5R3AiLoT1GSw5yj5CAwgPjhOH5TMCsm37Os849l00ZerayKqWB227mTI8dbk+/9rLa8tuPikWEVzx5KfrXniIqaQNgPzPGYNX92TepGznd9QOyPxpGPvl3I5IUdXbtqzutGGrK5wv0zUrXLR3y5077SboThjkjlO5805zu7osPs1KUkS9mLICKZc+fOm3R432u1K7cebTqrxSNKMfd9Ck8tqyNBHKqs45dVlkHymkaUPvZjyUPTJRCOLu9oT0V0YRjaDV8tPad6AiAEBkAEFarhw+2Z06pOnr6c6XGQkKVCQb1ozS7kEAmBIefIa8R5R3oeAvjpbrYs6ui0sz22bWoBegEgWwAIAIKImVFQd6Zw8LufIWIgIREmEnZXpoCIAKA9FZ3q5pyAaeWa2RtKXCOZ9GfNbJ27/M7GTdalyxyJfMB37djdxL5v2lYOLiNIBgx7CqALtAwkEPEIIISZwuo1tQ11C2cu3tKRyqCuiet/JmTcfnPJ5HWpFpl3Nl3Vfzp1YVHH7x8XYnvT+iOYndPaUloz5mDL323HfoFYBBAFYt3q2mjMar14jXRNMSMCKI4lop4fNp+44AUSCcSq+k17FlQ8lrtyvHzsS8c7v9599MGpo+a1/3q6qqZx5/cHIVY1o2ZFvm3FrOpczYQzZ9tYqWFRc897L7he2HTkLFk6MyjJIKi1LXX48BkXAAkBQGvAq5g0683KdxubwnS3KI17obquRD6QojRx/uT5pWdaX3l+zvp098vZji9iViZTyDj+w083ZnMuR03FDMympeuCCo5PpiGV+rdCYmXPiTF3Zy4mwdI0Q5ehsgxhhb6nGY4vSRBLqXJufNxobk/mUQNdA2YOQiBCQUQoe5zFSx6orhix9f0DWiIiVV/xwZg68HzN0osVyQCABEoVO0AICl0fdB0RenuREBn6KpjZNHUidJwBXaMRKzD14lPMAFICh4DEgnotpVRk6HCzG6D/yEBC1w2gL8Q3ZwgD3LzBoGl0R0ns8QXTSkvjmkAoapiHGBMAiMAMJJAGcgGABmwI0fE3rlv06bYX31i7EN1g8IWBYFCBYqlUqHiQIfV/HxTHoiYzx21LKhWzTVCMt4ETIbvBlImjj+3fMHViBQ/yQyuumAEFdmWdXZ+fONB8/q/kja6sK6IGK/4Pv0mQVAw4ZKyqX73lgJUCNwBLx1tm81DCSoECIECiW1TaIFsmQrRN5ttlbqAnREBDq7QhHGH4P9B+uYQhrf8BB9U4qPf2Dy0AAAAASUVORK5CYII='
    elif flag == 'cz':
        data = 'iVBORw0KGgoAAAANSUhEUgAAAB4AAAAUCAYAAACaq43EAAACOElEQVR42r2WTUhUURiGnzn3zp2440A56pgTaC2CwsllBG2q0ZC2ugoCq22E26A/i0wXklC0CXLVRt2lmLYvschFKqiji5pxnJh05o7Oj3PPaaMkpeLPjN/qcDjwnOe83wfHcf3hu/Cbe81VRwzd4nDKA0Sg+nayInhfDY/NqEOspCg9e4LY4jINTR20tPeRzeUPRVuovMTr9+I+6aPn1SD+xseMfJktPhhA2hKXoVF6rob4rwQNzZ3cbO8nU0R7sbFQClTepszvxV1TwduX76m+1sbHItmLfzfsDfu6GmKLy9Q3ddDyrI/cml1c8F/79exP+eh5PUhV4yOGx2aKC94oaUtcTo3S2mrisQRXmzu59byf7NrBs3ccq3+QXB/qnW+oCTKZHCvTYRx1Z+jpaOFGoAKyGZTaM9fSd300byMMAy6cR82FmLx4mYQvR9xhYO8djL67YZcsGR6k4aY+/JXuyAin0z+YmtEBBw4KDBZKkRMallmOmU3wZLKX1p+fWNEMpo760ZTcF3RHsFCSJZcH6XRzJTrOi9AQtako86aXVaGjK3mg5tK3thRY7ko8mSXapge4ExklLZxMlFQilETbRzftCBZK8tvwoAyTYPQbXaEPBFILzJtlrAon2gEt/wNvtjQzyzyd6KU1/JmUZvC95DiakgWFAuibOzYYHacrNEQgFWXO9JIuQJbbguPuckqySdomB7gbHmW1wFluC74Um7C6Zwc9gdSCNWeWkRZ6wZ91i6+P9Qci6Fw0aSQApQAAAABJRU5ErkJggg=='
    elif flag == 'it':
        data = 'iVBORw0KGgoAAAANSUhEUgAAAB4AAAAUCAYAAACaq43EAAAAnElEQVR42u2WsQ3CMBBFn4klCnJCUFCwDlLK7MBKDMFGtIgCGIA0SeGYgisQchyKUCDdl6xz8XRPrvwdh+oGbIGGVNqHK2UTrvtjXM4XHoik4/quC6ddTXu+FH69GuIEuHu98DZT6XXOyCfqGeNkDPhcOgXz1Qt+FhOb2MQmNrGJ/1vsJmIA8Fp5ZLD6vJYF/eSz1Uc5gCLDCdA8ARQrIVvWSukSAAAAAElFTkSuQmCC'
    elif flag == 'pt':
        data = 'iVBORw0KGgoAAAANSUhEUgAAAB4AAAAUCAYAAACaq43EAAACmklEQVR42sWWzUtUURjGf+eee5s7Hzd1dHSwD6ikJM0wDSo3LfqAwLaBG0nqfzBau06oRX9AbdrUKiPCCrJsEy76Qgir+dDMsZq5juO9c+5pMQZBZY2N9WzeA+/i4TzPOc/7CoZ6MkArUGAtWAbRkuLx5CJbS4pPlsE64QBZc/XAd/VfwDH4T/hzYg3Cl4iSgQgAsZHEQldqPgQBNNct42/xUEJgzJqV9jo1M9ckLZtQNOjunCXa4rOvqUjjjiU+vw0hsyZivA5RD8oOKirU5sYC8gYDnfNc2m+yZbyZ5Xsxlu5HcR+28GYwjntuCb2oMVQtpc7Z9B/McH1wjqUxGJ0KGFFt5Hd3g3QojEncsyu4pxeRWatqz81fPSSsgN6kC7GA9vEsyZEbTJw8he/Dof57yIEzKOqRiRzlpA+qOr9/TqwkdfEiyXCJy7cStPd9JO29Y+LRF7QO8L0U5lGfhAcrvcuIJ2Ui6U2oSPCXUmuwjABpau7O1ROZcmict/BCCt9W2CmLbe9CFGIarUEYqyr9tcdmwELR5mmqgXJ9mZTr0RFMcaIvzvG+Jvb6L/gUd9lxPo/9MoqVsVC2roHHQkPBZuFLmKv9rxi92Mae29c4fPMD6ViYB5vvkBxuRHZlMN0mRNqCNq+qW0u6Wy8AoR86tuJ1ug4Cn2Mdc1xZaOfZ/Gu63r8gnmjBOpAidzlK+FocuVVVq7QnGOrJ/3RACA2+hJLFkZ0LbIoX2dVZZHjGhckQfi6CPeGAo1CRqgOk8Ovk0gIsBVLzeDoBzSVy6SL552G2pwwK2RC6uYy2dNWptXZkfiMXGhpKEEhmPjhY0x4Sn6DVr3gabOR00hXptV1GRxVa6qq/z/rHYo1hrq48zm9XnxpuH0DhK87TAcZqAM6hAAAAAElFTkSuQmCC'
    elif flag == 'pl':
        data = 'iVBORw0KGgoAAAANSUhEUgAAAB4AAAAUCAIAAAAVyRqTAAAAKElEQVR42mP8//8/A20AEwPNwKjRo0YPR6MZ74jYjAbIqNGjRg8GowH0lwRQp1NvfQAAAABJRU5ErkJggg=='
    elif flag == 'ro':
        data = 'iVBORw0KGgoAAAANSUhEUgAAAB4AAAAUCAIAAAAVyRqTAAAALUlEQVR42mNk0K5nwA3+LJuOR/aSgwAeWSYGmoFRo0eNHjV61OhRo0eNpp3RAJx0BC3vx26OAAAAAElFTkSuQmCC'
    elif flag == 'at':
        data = 'iVBORw0KGgoAAAANSUhEUgAAAB4AAAAUCAYAAACaq43EAAAAbUlEQVR42mO8Icf6lIGBQYqBgeEzA30ALwMDwzMWKIMBiaaL5UwMAwRGnsUsvx79HhiLhZICB8Rixv///3+ic4pmYGBg+Dyaqkctpl12el6QODDZ6SIDw4BkJxZ2OdbRxDXMUzW0ycNL56bPZwDF9BRcyxHNIQAAAABJRU5ErkJggg=='
    elif flag == 'es':
        data = 'iVBORw0KGgoAAAANSUhEUgAAAB4AAAAUCAYAAACaq43EAAABx0lEQVR42sWWz4oTQRDGf93TY4gzCbubhZGNyi7+iQdBPAgS8eaDePFZvHjzCXwHb3rxsuKCB1HRILoqTNbgMokZzGTCTJeHCSjsIOKETF26qCr46K+6vyq1750PgR0gZj3WAoZm6fDHuRZwTU1msp/1YJtTG3ktwGrxWE//1l/jCMoUvmSQ5WoVuLFx92x5SgAFbEEUNRCBznaKGwnYZa4K1YxLojmwCelC8/yBz+i4QZ7MCNo5/XuWpm/hGHCqAJeZD+EArGtp5BkfDkC6PkGvwSSMiCx0d4H5qoE1fD+9y+xjk/HwHS1/h+t37nOmH/Pp6BEm/0rXjCpRffIvKWAB3vQi8uoKbwbwsh1wNNki/XaN2eereOMLkFbrsykF1hAPgHMLbizg/Vvh2euHXHYO8eiRzFu/H5+sClgAC/aSJXUVyRRuByFueMho+gPv7h560y3qpMqN2yXRJkw2hiRzh/4teNHr4URNbnaesN/5gmgD20BSQUDyp+qkgAgop6BceQoRF7SgnAyZCmQKawX1/z2O1UFwtlS5tCpUIheN0RkAmXVwVMGxFV1NuZKR+Yc6Z+VabVzP1jIk6pvHy5WntebVJ/4FO+efI6yeYM8AAAAASUVORK5CYII='
    elif flag == 'ie':
        data = 'iVBORw0KGgoAAAANSUhEUgAAAB4AAAAUCAIAAAAVyRqTAAAALUlEQVR42mNkmJXMgBv8T52DR5ah2Q6PJBMDzcCo0aNGjxo9avSo0aNG085oAMCkA+bWuN7nAAAAAElFTkSuQmCC'
    elif flag == 'de':
        data = 'iVBORw0KGgoAAAANSUhEUgAAAB4AAAAUCAIAAAAVyRqTAAAAJklEQVR42mNgGAWjYIAA4w2aGc3EMGr0qNF4E9//c6MBMmo0HgAA+2UCvgc1HB0AAAAASUVORK5CYII='
    else:
        return flag
    return "<img src='data:image/png;base64," + data + "' style='width: 25px; height: 16px; margin: -1px'/>"
     

def country_name(country):
  names = {"be":"Belgium", "ch":"Switzerland", "cr":"Croatia", "nl":"Netherlands",
           "no":"Norway", "de":"Germany", "se":"Sweden", "fi":"Finland",
           "dk":"Denmark", "fr":"France", "at":"Austria", "uk":"United Kingdom",
           "it":"Italy", "pl":"Poland", "cz":"Czechia", "hu":"Hungary",
           "ro":"Romania", "es":"Spain", "pt":"Portugal", "lt":"Lithuania", "lu":"Luxembourg", "ie":"Ireland",
          "us":"USA", "bg":"Bulgaria", "jp":"Japan", "au":"Australia"}
  try: return names[country]
  except: return country


station_names_dict = {
          'Hässelby strand': 'Hässelby str.', 
          'Skärmarbrink': 'Skärmarbr.',
          'Sankt Eriksplan': 'St. Eriksplan',
          'Hammarbyhöjden': 'Hammarbyh.',
          'Danderyds sjukhus': 'Danderyds sjh',
          'Fridhemsplan': 'Fridhemspl.',
          'Solna centrum': 'Solna C',
          'Enskede gård': 'Enskede grd',
          'Västra skogen': 'Väst. skogen',
          'Rådmansgatan': 'Rådmansg.',
          'Midsommarkransen': 'Midsommarkr.',
          'Sundbyberg centrum': 'Sundbyberg C',
          'Medborgarplatsen': 'Medborgarpl.',
          'Hägerstensåsen': 'Hägerstens:en',
          'Östermalmstorg': 'Östermalmst.',
          'Mörby centrum': 'Mörby centr.',
          'Tekniska högskolan': 'Tekn. Högsk.',
          'Kungsträdgården': 'Kungsträdg.',
          'Skogskyrkogården': 'Skogskyrkog.',
          'Stockholms östra': 'Stockholm Ö',
          'Stockholm C': 'Stockholm C',
          'Farsta strand': 'Farsta str.',
          'Cityterminalen': 'Cityterm.',}

spec_dict = {"Ö": '&Ouml;',
            "ö": '&ouml;',
            "Ä": '&Auml;',
            "ä": '&auml;',
            "Å": '&Aring;',
            "å": '&aring;'}

replace_list_destinations = [
            (" central", " C"),
            (" centraal", " C"),
            (" centrum", " C"),
            (" Central", " C"),
            (" Centraal", " C"),
            (" hauptbahnhof", " Hbf"),
            (" Hauptbahnhof", " Hbf"),
            
            (" Centrum", " C"),
            ("Kyrka", "K:a"),
            (" kyrka", " k:a"),
            (" Station", " Stn."),
            (" station", " stn."),
            (" sjukhuset", " sjh."),
            (" sjukhus", " sjh."),
            (" strand", " str."),
            (" flygplats", " fpl."),
            (" institutet", " inst."),
            ("hamnen", "h."),
            ("Norra", "N:a"),
            ("norra", "n:a"),
            ("Södra", "S:a"),
            ("södra", "s:a"),
            ("Östra", "Ö:a"),
            ("östra", "ö:a"),
            ("Västra", "V:a"),
            ("västra", "v:a"),
            ("ängen ", "äng. "),
            (" via ", " v "),
            ("torp ", "t. "),
            ("berget", "berg. "),
            ("linjen", "l. "),
            ("SkåneExpressen", "S-Exp."),
            ("Gustavsberg Lugnet", "Gustavsb. Lugn."),
            (" brygga", " bry."),
            (" holmen", " hlm."),
            ]

html_decode = {"%C3A4":"ä", "%20": " ", "%21": "!", "%22": "\"", "%23": "#", "%24": "$", "%25": "%", "%26": "&", "%27": "'", "%28": "(", "%29": ")", "%2A": "*", "%2B": "+", "%2C": ",", "%2D": "-", "%2E": ".", "%2F": "/", "%30": "0", "%31": "1", "%32": "2", "%33": "3", "%34": "4", "%35": "5", "%36": "6", "%37": "7", "%38": "8", "%39": "9", "%3A": ":", "%3B": ";", "%3C": "<", "%3D": "=", "%3E": ">", "%3F": "?", "%40": "@", "%41": "A", "%42": "B", "%43": "C", "%44": "D", "%45": "E", "%46": "F", "%47": "G", "%48": "H", "%49": "I", "%4A": "J", "%4B": "K", "%4C": "L", "%4D": "M", "%4E": "N", "%4F": "O", "%50": "P", "%51": "Q", "%52": "R", "%53": "S", "%54": "T", "%55": "U", "%56": "V", "%57": "W", "%58": "X", "%59": "Y", "%5A": "Z", "%5B": "[", "%5C": "\\", "%5D": "]", "%5E": "^", "%5F": "_", "%60": "`", "%61": "a", "%62": "b", "%63": "c", "%64": "d", "%65": "e", "%66": "f", "%67": "g", "%68": "h", "%69": "i", "%6A": "j", "%6B": "k", "%6C": "l", "%6D": "m", "%6E": "n", "%6F": "o", "%70": "p", "%71": "q", "%72": "r", "%73": "s", "%74": "t", "%75": "u", "%76": "v", "%77": "w", "%78": "x", "%79": "y", "%7A": "z", "%7B": "{", "%7C": "|", "%7D": "}", "%7E": "~", "%E2%82%AC": "\u20ac", "%E2%80%9A": "\u201a", "%C6%92": "\u0192", "%E2%80%9E": "\u201e", "%E2%80%A6": "\u2026", "%E2%80%A0": "\u2020", "%E2%80%A1": "\u2021", "%CB%86": "\u02c6", "%E2%80%B0": "\u2030", "%C5%A0": "\u0160", "%E2%80%B9": "\u2039", "%C5%92": "\u0152", "%C5%BD": "\u017d", "%E2%80%98": "\u2018", "%E2%80%99": "\u2019", "%E2%80%9C": "\u201c", "%E2%80%9D": "\u201d", "%E2%80%A2": "\u2022", "%E2%80%93": "\u2013", "%E2%80%94": "\u2014", "%CB%9C": "\u02dc", "%E2%84": "\u2122", "%C5%A1": "\u0161", "%E2%80": "\u203a", "%C5%93": "\u0153", "%C5%B8": "\u0178", "%C2%A1": "\u00a1", "%C2%A2": "\u00a2", "%C2%A3": "\u00a3", "%C2%A4": "\u00a4", "%C2%A5": "\u00a5", "%C2%A6": "\u00a6", "%C2%A7": "\u00a7", "%C2%A8": "\u00a8", "%C2%A9": "\u00a9", "%C2%AA": "\u00aa", "%C2%AB": "\u00ab", "%C2%AD": "\u00ac", "%C2%AE": "\u00ae", "%C2%AF": "\u00af", "%C2%B0": "\u00b0", "%C2%B1": "\u00b1", "%C2%B2": "\u00b2", "%C2%B3": "\u00b3", "%C2%B4": "\u00b4", "%C2%B5": "\u00b5", "%C2%B6": "\u00b6", "%C2%B7": "\u00b7", "%C2%B8": "\u00b8", "%C2%B9": "\u00b9", "%C2%BA": "\u00ba", "%C2%BB": "\u00bb", "%C2%BC": "\u00bc", "%C2%BD": "\u00bd", "%C2%BE": "\u00be", "%C2%BF": "\u00bf", "%C3%80": "\u00c0", "%C3%81": "\u00c1", "%C3%82": "\u00c2", "%C3%83": "\u00c3", "%C3%84": "\u00c4", "%C3%85": "\u00c5", "%C3%86": "\u00c6", "%C3%87": "\u00c7", "%C3%88": "\u00c8", "%C3%89": "\u00c9", "%C3%8A": "\u00ca", "%C3%8B": "\u00cb", "%C3%8C": "\u00cc", "%C3%8D": "\u00cd", "%C3%8E": "\u00ce", "%C3%8F": "\u00cf", "%C3%90": "\u00d0", "%C3%91": "\u00d1", "%C3%92": "\u00d2", "%C3%93": "\u00d3", "%C3%94": "\u00d4", "%C3%95": "\u00d5", "%C3%96": "\u00d6", "%C3%97": "\u00d7", "%C3%98": "\u00d8", "%C3%99": "\u00d9", "%C3%9A": "\u00da", "%C3%9B": "\u00db", "%C3%9C": "\u00dc", "%C3%9D": "\u00dd", "%C3%9E": "\u00de", "%C3%9F": "\u00df", "%C3%A0": "\u00e0", "%C3%A1": "\u00e1", "%C3%A2": "\u00e2", "%C3%A3": "\u00e3", "%C3%A4": "\u00e4", "%C3%A5": "\u00e5", "%C3%A6": "\u00e6", "%C3%A7": "\u00e7", "%C3%A8": "\u00e8", "%C3%A9": "\u00e9", "%C3%AA": "\u00ea", "%C3%AB": "\u00eb", "%C3%AC": "\u00ec", "%C3%AD": "\u00ed", "%C3%AE": "\u00ee", "%C3%AF": "\u00ef", "%C3%B0": "\u00f0", "%C3%B1": "\u00f1", "%C3%B2": "\u00f2", "%C3%B3": "\u00f3", "%C3%B4": "\u00f4", "%C3%B5": "\u00f5", "%C3%B6": "\u00f6", "%C3%B7": "\u00f7", "%C3%B8": "\u00f8", "%C3%B9": "\u00f9", "%C3%BA": "\u00fa", "%C3%BB": "\u00fb", "%C3%BC": "\u00fc", "%C3%BD": "\u00fd", "%C3%BE": "\u00fe", "%C3%BF": "\u00ff", 
"%C4%8C":"\u010c",
"%C4%86":"\u0106",
"%C5%BD":"\u017d",
"%C4%90":"\u0110",
"%C5%A0":"\u0160",
"%C4%8D":"\u010d",
"%C4%87":"\u0107",
"%C5%BE":"\u017e",
"%C4%91":"\u0111",
"%C5%A1":"\u0161"}



settingstoml = {"password": "PASSWORD",
            "mystation": "MYSTATION",
            "mini":"0",
            "msg": "MSG",
            "brightness": "BRIGHTNESS",
            "skin": "SKIN",
            "reset": "RESET",
            "maxdest": "MAXDEST",
            "scroll": "SCROLL", 
            "ssid": "SSID", 
            "offset": "OFFSET", 
            "server": "SERVER",
            "sleep": "SLEEP",
            "show_my_station":"SHOW_MY_STATION",
            "siteid":"SITEID",
            "METRO":"METRO",
            "SHIP":"SHIP",
            "BUS":"BUS",
            "TRAIN":"TRAIN",
            "TRAM":"TRAM",
            "direction": "DIRECTION",
            "show_msgs": "SHOW_MSGS",
            "buses_option":"BUSES_OPTION",
            "red":"RED",
            "green":"GREEN",
            "blue":"BLUE",
            "operator":"OPERATOR",
            "country":"COUNTRY",
            "listcolor":"LISTCOLOR",
            "language":"LANGUAGE",
            "color":"COLOR",
            }

settingstxt = {"password": "none",
            "data_host": "", "data_port": 90, "keep_departures_on_timeout": 0,
            "dk_api_key": "", "list_disruption_ticker": 0, "stagger_fetch": 0,
            "list_custom_scroll_show": 0, "list_custom_scroll_text": "",
            "mystation": "",
            
            "brightness": 0,
            
            "rotation":0,
            
            "maxdest": 5,
            "scroll": 0, 
            "custom_scroll_show": 0,
            "custom_scroll_text": "",
            "custom_scroll_position": 0,
            "ssid": "my_ssid", 
            "offset": 0, 
            "mini":0,
            "large_list":0,
            "xs_line_id":0,
            "show_clock_row":0,
            "clock_row_date":0,
            "clock_row_position":"bottom",
            "clock_row_align":"left",
            "clock_row_color":"white",
            "dest_scroll":0,
            "list_icons":0, "crowd_icons":0, "platform":0,
            "list_icon_color":"orange", "crowd_color":"orange", "platform_color":"orange",
            
            "clocktime": 0, 

            "user": "", 
            "power": 20, 
            "show_lines": [],
            "strip_dest": [],
            "dest_abbrev": [],
            "rt_indicator": 0, 
            "line_length": 3, 
            "no_more_departures": "", 
            "mins":" min",
            "now_style":"text",
            "now_text":"Nu",
            "night_bus_highlight":0,

            "sleep": 0,
            "button_mode": 0,
            "long_button_mode": 2,
            "show_my_station":0,
            "siteid":"00",
            "METRO":1,
            "SHIP":0,
            "BUS":0,
            "TRAIN":0,
            "TRAM":0,
            "direction": 0,
            "show_msgs": 0,
            "buses_option":0,
            "red":1,
            "green":1,
            "blue":1,
            "operator":"",
            "country":"se",
            "listcolor":1,
            "listcolor_time":1,
            "language":"en",
            "version":"2.99",
            "color":1,
            "long":0,
            "invert":0,
            "multiple":0,
            "station_selection_mode":0,
            "multi_station_columns":3,
            "timer": {"Monday":"", "Tuesday":"", "Wednesday":"", "Thursday":"", "Friday":"", "Saturday":"", "Sunday":""},
            "stations":{"1":{"mystation":"",
                             "siteid":"",
                             "METRO":1,
                             "SHIP":1,
                             "BUS":1,
                             "TRAIN":1,
                             "TRAM":1,
                             "direction": 0,
                            "show_msgs": 0,
                            "buses_option":0,
                            "red":1,
                            "green":1,
                            "blue":1,
                            "operator":"sl",
                            "country":"se",
                            "offset": 0, 
                            "active":True
                             },
                        "2":{"mystation":"T-Centralen",
                             "siteid":"9001",
                             "METRO":1,
                             "SHIP":1,
                             "BUS":1,
                             "TRAIN":1,
                             "TRAM":1,
                             "direction": 0,
                            "show_msgs": 0,
                            "buses_option":0,
                            "red":1,
                            "green":1,
                            "blue":1,
                            "operator":"sl",
                            "country":"se",
                            "offset": 0, 
                            "active":True},
                        "3":{"mystation":"0",
                             "siteid":"00",
                             "METRO":1,
                             "SHIP":1,
                             "BUS":1,
                             "TRAIN":1,
                             "TRAM":1,
                             "direction": 0,
                            "show_msgs": 0,
                            "buses_option":0,
                            "red":1,
                            "green":1,
                            "blue":1,
                            "operator":"sl",
                            "country":"se",
                            "offset": 0, 
                            "active":True}
               

            }
            }


weekday = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
month = {"Jan":1, "Feb":2, "Mar":3, "Apr":4, "May":5, "Jun":6, "Jul":7, "Aug":8, "Sep":9, "Oct":10, "Nov":11, "Dec":12}

list_shade = {"be":1}

language = {"se":{"settings":{"connected":"Ansluten",
                              "font_mini":"List-typsnitt",
                              "font_mini_line":"Litet",
                              "not_connected":"Ej ansluten",
                              "title":"Inst&#228;llningar",
                              "network":"Ditt nätverk",
                              "connections":"Anslutningar",
                              "password":"Ditt lösenord",
                              "search":"Sök station",
                              "_search":"Sök",
                              "no_departures":"Antal avgångar",
                              "subway":"Tunnelbana",
                              "buses":"Bussar",
                              "more":"Mer",
                              "all_buses":"Alla bussar",
                              "only_nightbuses":"Endast nattbussar",
                              "trains":"Tåg",
                              "trams":"Spårväg/lokalbanor",
                              "ships":"Båtar",
                              "traffic_types":"Trafikslag",
                              "hide_departures":"Dölj avgångar inom",
                              "direction":"Riktning",
                              "brightness":"Ljusstyrka",
                              "scroll":"Scrollhastighet",
                              "list":"Visa avgångar som lista",
                              "t_info":"Visa trafikstörningar",
                              "turn_off":"Släck skärmen vid inga avgångar",
                              "button_mode":"Knappen byter vy, inte ström",
                              "show_station":"Visa stationsnamn med jämna mellanrum",
                              "multiple":"Flera stationer (sammanslagen lista)",
                              "save":"Spara",
                              "return":"Återgå",
                              "advanced":"Avancerat",
                              "clock":"Klocka",
                              "advanced_settings":"Avancerade inställningar",
                              "temp":"Systemets temperatur",
                              "minutes":"minuter",
                              "angle":"Vinkel",
                              "rotation":"Rotera skärm",
                              "width":"Displaybredd",
                              "country":"Land",
                              "tone":"LED-ton",
                              "orange":"Orange",
                              "yellow":"Gul",
                              "white":"Vit",
                              "list_colors_line":"Växla linjefärg",
                              "list_colors_time":"Växla minutfärg",
                              "not_required":"ej obligatorisk",
                              "clear":"Rensa",
                              "connect":"Anslut",
                              "info":"Välkommen till inställningar",
                              "_instructions":"""<details><summary>...</summary>För support, besök <a href='http://t-skylt.se'>T-Skylt.se</a></details>""",
                              "instructions":"""Första gången du ansluter till skylten är adressen 192.168.4.1. 
                              Därefter beror adressen på vilken IP den får av din router. 
                              Notera IP-adressen vid uppstart av skylten.
                              <br><br>
                              Ladda om denna sida när du anslutit till ditt nätverk!
                              """,
                              "system_language": "Språk (language)",
                              "low":"Låg",
                              "middle":"Medel",
                              "high":"Hög",
                              "no_data":"Data ej tillgänglig",
                              "select_operator":"Välj operatör",
                              "choose_country":"Välj land",
                              "invert":"Invertera färger",
                              "operator":"OPERATÖR",
                              "clocktime":"Visa alltid avgångstid",
                              "time_display_type":"Tidsvisning",
                              "time_display_dynamic":"Dynamisk",
                              "time_display_time":"Visa alltid tid",
                              "time_display_countdown":"Visa alltid nedräkning",
                              "rt_indicator":"Realtidsindikation",
                              "power":"WiFi TX-styrka (7-20)",
                              "show_lines":"Visa linjer (kommasep.)",
                              "line_length":"Linjelängd (0-6)",
                              "no_more_departures_label":"Inga avg.-meddelande",
                              "mins_label":"Minutförkortning",

                              "monday":"måndag",
                              "tuesday":"tisdag",
                              "wednesday":"onsdag",
                              "thursday":"torsdag",
                              "friday":"fredag",
                              "saturday":"lördag",
                              "sunday":"söndag",

                              "user":"E-postadress",
                              "timer_title":"Timer - Välj när skylten ska vara på",
                              },
                      
                      "display":{"your_settings":"Inställningar:      ",
                                 "no_more_departures":"Inga avgångar",
                                 "no_connection":"Ingen anslutning", "data_error":"Datafel", "search_station":"Sök station", "select_traffic":"Välj trafikslag",
                                 "check_connection":"Kontrollera din anslutning",
                                 "north_south":"Norr- och södergående",
                                 "north":"Norrgående",
                                 "south":"Södergående",
                                 "_north_south":"Norr- och söder",
                                 "_north":"Norr",
                                 "_south":"Söder",
                                 "new_version_available":"Ny version tillgänglig: ",
                                 "sign":"Departures",
                                 "departures":" avgångar ",
                                 "lightsoff":"Släcker ",
                                 "hiding":"Döljer avg. inom ",

                                 "connect_to":"Anslut till WIFI: ",
                                 "wifi_step1":"1. Anslut till WiFi", "wifi_step2":"2. Besök", "loading_departures":"Hämtar avgångar...",
                                 "password_2":"Lösenord: ",
                                 "go_to":"Besök: ",
                                 "settings":"Inställningar: ",
                                 "save":" ",
                                 "select_network":"Välj nätverk: ",
                                 "reboot":"Startar om...",
                                 "updating":"Uppdaterar: ",
                                 "updating_file":"^ Uppdaterar fil: ",
                                 "no_update":"Ingen uppdatering",
                                 "new_version":"Ny version: ",
                                 "try_again":"Försök igen - ",

                                 "saving":"Sparar...",
                                 "searching":"Söker...",
                                 "checking_update":"Söker uppdatering...",
                                 "no_update": "Ingen uppdatering",
                                 "dont_turn_off":"^ Stäng inte av",
                                 "error":"Fel",
                                 "connecting":"Ansluter:",
                                 "loading":"Laddar...",
                                 "select_station":"Välj station: ",
                                 "decoding_error": "^ Avkodningsfel"



                                 }},


            "en":{"settings":{"connected":"Connected",
                              "font_mini":"List font",
                              "font_mini_line":"Small",
                              "not_connected":"Not connected",
                              "title":"Settings",
                              "network":"Your WIFI",
                              "connections":"Connections",
                              "password":"Your password",
                              "search":"Enter station name",
                              "_search":"Search",
                              "no_departures":"No. of departures",
                              "subway":"Subway",
                              "buses":"Buses",
                              "more":"More",
                              "all_buses":"All buses",
                              "only_nightbuses":"Night buses only",
                              "trains":"Trains",
                              "trams":"Trams",
                              "ships":"Ships",
                              "traffic_types":"Traffic types",
                              "hide_departures":"Hide depts. within",
                              "direction":"Direction",
                              "brightness":"Brightness",
                              "scroll":"Scroll speed",
                              "list":"Show departures as a list",
                              "t_info":"Show traffic disruption messages",
                              "turn_off":"Turn off display when no departures",
                              "button_mode":"Button switches view instead of power",
                              "show_station":"Periodically show station name",
                              "multiple":"Multiple stations (merged list)",
                              "save":"Save",
                              "return":"Return",
                              "advanced":"Advanced",
                              "clock":"Clock",
                              "advanced_settings":"Advanced settings",
                              "temp":"System temperature",
                              "minutes":"minutes",
                              "angle":"Angle",
                              "rotation":"Rotate display",
                              "width":"Display width",
                              "country":"Country",
                              "tone":"LED-tone",
                              "orange":"Orange",
                              "yellow":"Yellow",
                              "white":"White",
                              "list_colors_line":"Toggle line colour",
                              "list_colors_time":"Toggle minutes colour",
                              "not_required":"not required",
                              "clear":"Clear",
                              "connect":"Connect",
                              "system_language": "Language",
                              "info":"Welcome to settings",
                              "_instructions":"""<details><summary>...</summary>For support, visit <a href='http://t-skylt.se'>T-Skylt.se</a></details>""",
                              "instructions":"""The first time you connect to the display, the address is 192.168.4.1. 
                              The future address will be assigned by your router. 
                              Look for the IP address during bootup.
                              <br><br>
                              Please refresh this page after connecting to your WIFI!
                              """,
                              "low":"Low",
                              "middle":"Medium",
                              "high":"High",
                              "no_data":"No data available",
                              "select_operator":"Select operator",
                              "choose_country":"Choose country",
                              "invert":"Invert colors",
                              "operator":"OPERATOR",
                              "clocktime":"Always show departure time",
                              "time_display_type":"Time display type",
                              "time_display_dynamic":"Dynamic",
                              "time_display_time":"Always show time",
                              "time_display_countdown":"Always show countdown",
                              "rt_indicator":"Real-time indicator",
                              "power":"WiFi TX power (7-20)",
                              "show_lines":"Show lines (comma sep.)",
                              "line_length":"Line length (0-8)",
                              "no_more_departures_label":"No departures message",
                              "mins_label":"Minutes abbreviation",

                              "monday":"Monday",
                              "tuesday":"Tuesday",
                              "wednesday":"Wednesday",
                              "thursday":"Thursday",
                              "friday":"Friday",
                              "saturday":"Saturday",
                              "sunday":"Sunday",

                              "user":"E-mail",
                              "timer_title":"Timer - Select when the display operates",

                              },
                              
                      
                      "display":{"your_settings":"Your settings:        ",
                                 "no_more_departures":"No departures",
                                 "no_connection":"No connection", "data_error":"Data error", "search_station":"Search station", "select_traffic":"Select traffic type",
                                 "check_connection":"Check your connection",
                                 "north_south":"North and southbound",
                                 "north":"Northbound",
                                 "south":"Southbound",
                                 "_north_south":"North and south",
                                 "_north":"North",
                                 "_south":"South",
                                 "new_version_available":"New version available: ",
                                 "sign":"Departures",
                                 "departures":" departures ",
                                 "lightsoff":"Lights off ",
                                 "hiding":"Hiding depts. within ",
                                 

                                 "connect_to":"Connect to WIFI: ",
                                 "wifi_step1":"1. Connect to WiFi", "wifi_step2":"2. Browse to", "loading_departures":"Loading departures...",
                                 "password_2":"Password: ",
                                 "go_to":"Visit: ",

                                 "settings":"Settings: ",
                                 "save":" ",
                                 "select_network":"Select network: ",

                                 "reboot":"Rebooting...",
                                 "updating":"Updating: ",
                                 "updating_file":"^ Updating file: ",
                                 "no_update":"No update available",
                                 "new_version":"New version: ",
                                 "try_again":"Try again - ",
                                 "checking_update":"Checking for updates...",


                                 "saving":"Saving...",
                                 "searching":"Searching...",
                                 "no_update": "No update available",
                                 "dont_turn_off":"^ Do not turn off",
                                 "error":"Error",
                                 "connecting":"Connecting:",
                                 "loading":"Loading...",

                                 "select_station":"Select station: ",
                                 "decoding_error": "^ Decoding error"

                                 }}}
