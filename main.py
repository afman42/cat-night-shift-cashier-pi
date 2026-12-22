import os, math, struct, zlib, binascii

SS = 2
W = H = 1024
N = W * SS
INK = (40, 36, 52)
TEAL = (24, 150, 150)
FUR = (150, 158, 175)
STRIPE = (105, 112, 132)
CREAM = (250, 242, 225)
pix = bytearray(N * N * 3)

def fill(c):
    pix[:] = bytes(c) * (N * N)

def rect(x, y, w, h, c):
    a, b = max(0, round(x * SS)), min(N, round((x + w) * SS))
    t, d = max(0, round(y * SS)), min(N, round((y + h) * SS))
    if a >= b or t >= d: return
    row = bytes(c) * (b - a)
    for j in range(t, d):
        k = (j * N + a) * 3
        pix[k:k + len(row)] = row

def ellipse(x, y, rx, ry, c):
    x, y, rx, ry = x * SS, y * SS, rx * SS, ry * SS
    if rx <= 0 or ry <= 0: return
    for j in range(max(0, math.ceil(y - ry - .5)), min(N, math.ceil(y + ry - .5))):
        v = (j + .5 - y) / ry
        d = rx * math.sqrt(max(0, 1 - v * v))
        a, b = max(0, math.ceil(x - d - .5)), min(N, math.ceil(x + d - .5))
        if b > a:
            k = (j * N + a) * 3
            pix[k:k + (b - a) * 3] = bytes(c) * (b - a)

def circle(x, y, r, c):
    ellipse(x, y, r, r, c)

def rounded_rect(x, y, w, h, r, c):
    r = min(r, w / 2, h / 2)
    rect(x + r, y, w - 2 * r, h, c)
    rect(x, y + r, w, h - 2 * r, c)
    for a in (x + r, x + w - r):
        for b in (y + r, y + h - r): circle(a, b, r, c)

def line(x, y, u, v, w, c):
    count = max(1, math.ceil(math.hypot(u - x, v - y) / max(.7, w * .25)))
    for i in range(count + 1):
        t = i / count
        circle(x + (u - x) * t, y + (v - y) * t, w / 2, c)

def polygon(points, c):
    p = [(x * SS, y * SS) for x, y in points]
    lo, hi = min(y for x, y in p), max(y for x, y in p)
    for j in range(max(0, math.ceil(lo - .5)), min(N, math.ceil(hi - .5))):
        y = j + .5
        hits = []
        for (a, b), (u, v) in zip(p, p[1:] + p[:1]):
            if (b <= y < v) or (v <= y < b): hits.append(a + (y - b) * (u - a) / (v - b))
        hits.sort()
        for a, b in zip(hits[::2], hits[1::2]):
            l, r = max(0, math.ceil(a - .5)), min(N, math.ceil(b - .5))
            if r > l:
                k = (j * N + l) * 3
                pix[k:k + (r - l) * 3] = bytes(c) * (r - l)

def ellipse_outline(x, y, rx, ry, w, c):
    arc(x, y, rx, ry, 0, 360, w, c)

def arc(x, y, rx, ry, start, stop, w, c):
    n = max(2, math.ceil(abs(stop - start) * math.pi / 180 * max(rx, ry) / max(.7, w * .25)))
    for i in range(n + 1):
        a = math.radians(start + (stop - start) * i / n)
        circle(x + rx * math.cos(a), y + ry * math.sin(a), w / 2, c)

def box(x, y, w, h, r, c, border=6):
    rounded_rect(x, y, w, h, r, INK)
    rounded_rect(x + border, y + border, w - 2 * border, h - 2 * border, max(1, r - border), c)

def oval(x, y, rx, ry, c, border=6):
    ellipse(x, y, rx, ry, INK)
    ellipse(x, y, rx - border, ry - border, c)

def shape(p, c, width=6):
    polygon(p, c)
    for (x, y), (u, v) in zip(p, p[1:] + p[:1]): line(x, y, u, v, width, INK)

FONT = {
'A': '.###./#...#/#...#/#####/#...#/#...#/#...#',
'B': '####./#...#/#...#/####./#...#/#...#/####.',
'C': '.####/#..../#..../#..../#..../#..../.####',
'D': '####./#...#/#...#/#...#/#...#/#...#/####.',
'E': '#####/#..../#..../####./#..../#..../#####',
'F': '#####/#..../#..../####./#..../#..../#....',
'G': '.####/#..../#..../#.###/#...#/#...#/.###.',
'H': '#...#/#...#/#...#/#####/#...#/#...#/#...#',
'I': '#####/..#../..#../..#../..#../..#../#####',
'J': '..###/...#./...#./...#./...#./#..#./.##..',
'K': '#...#/#..#./#.#../##.../#.#../#..#./#...#',
'L': '#..../#..../#..../#..../#..../#..../#####',
'M': '#...#/##.##/#.#.#/#...#/#...#/#...#/#...#',
'N': '#...#/##..#/#.#.#/#..##/#...#/#...#/#...#',
'O': '.###./#...#/#...#/#...#/#...#/#...#/.###.',
'P': '####./#...#/#...#/####./#..../#..../#....',
'Q': '.###./#...#/#...#/#...#/#.#.#/#..#./.##.#',
'R': '####./#...#/#...#/####./#.#../#..#./#...#',
'S': '.####/#..../#..../.###./....#/....#/####.',
'T': '#####/..#../..#../..#../..#../..#../..#..',
'U': '#...#/#...#/#...#/#...#/#...#/#...#/.###.',
'V': '#...#/#...#/#...#/#...#/#...#/.#.#./..#..',
'W': '#...#/#...#/#...#/#...#/#.#.#/##.##/#...#',
'X': '#...#/#...#/.#.#./..#../.#.#./#...#/#...#',
'Y': '#...#/#...#/.#.#./..#../..#../..#../..#..',
'Z': '#####/....#/...#./..#../.#.../#..../#####',
'0': '.###./#...#/#..##/#.#.#/##..#/#...#/.###.',
'1': '..#../.##../..#../..#../..#../..#../.###.',
'2': '.###./#...#/....#/...#./..#../.#.../#####',
'3': '####./....#/....#/.###./....#/....#/####.',
'4': '...#./..##./.#.#./#..#./#####/...#./...#.',
'5': '#####/#..../#..../####./....#/....#/####.',
'6': '.###./#..../#..../####./#...#/#...#/.###.',
'7': '#####/....#/...#./..#../.#.../.#.../.#...',
'8': '.###./#...#/#...#/.###./#...#/#...#/.###.',
'9': '.###./#...#/#...#/.####/....#/....#/.###.',
'$': '..#../.####/#.#../.###./..#.#/####./..#..',
'.': '...../...../...../...../...../.##../.##..',
':': '...../.##../.##../...../.##../.##../.....',
}
def text(s, x, y, scale, c):
    for char in s:
        for j, row in enumerate(FONT[char].split('/')):
            for i, p in enumerate(row):
                if p == '#': rect(x + i * scale, y + j * scale, scale, scale, c)
        x += 6 * scale

# Night shop: warm pools of fluorescent light, cold street beyond the glass.
fill((30, 58, 74))
rect(0, 112, 1024, 12, (45, 78, 88))
rect(0, 728, 1024, 296, (85, 132, 134))
for j in range(5):
    for i in range(12):
        x = i * 100 - (50 if j % 2 else 0)
        rect(x + 2, 735 + j * 72, 96, 68, (167, 182, 166) if (i + j) % 2 else (64, 111, 117))
for x, w in ((276, 334), (718, 251)):
    ellipse(x + w / 2, 82, w * .63, 65, (34, 65, 79))
    ellipse(x + w / 2, 78, w * .56, 39, (46, 80, 89))
    box(x - 8, 43, w + 16, 36, 13, (100, 122, 120), 5)
    rounded_rect(x, 49, w, 20, 8, (255, 249, 213))
    rect(x + 16, 51, w - 32, 5, (255, 255, 239))
# Window and a lonely street. No exterior lettering.
box(34, 151, 293, 446, 17, (89, 133, 143), 8)
rounded_rect(47, 164, 267, 418, 8, (18, 30, 62))
rect(48, 459, 264, 115, (26, 43, 68))
for x, y, w, h in ((49, 385, 65, 130), (116, 416, 50, 100), (221, 392, 91, 124)):
    rect(x, y, w, h, (25, 40, 65))
    for xx in range(x + 12, x + w - 8, 20): rect(xx, y + 19, 7, 13, (100, 111, 111))
line(49, 537, 312, 537, 5, (78, 104, 124))
ellipse(130, 553, 43, 3, (105, 97, 125))
circle(236, 220, 30, (247, 234, 184))
circle(247, 209, 29, (18, 30, 62))
for x, y, r in ((77, 213, 2), (154, 190, 2), (282, 279, 2), (188, 248, 2), (272, 188, 1.7)):
    line(x-r, y, x+r, y, 2, (184, 204, 216))
    line(x, y-r, x, y+r, 2, (184, 204, 216))
line(72, 178, 105, 178, 3, (62, 83, 111))
line(72, 187, 88, 187, 3, (62, 83, 111))
rect(53, 367, 254, 9, (69, 100, 118))
rect(177, 167, 8, 414, (69, 100, 118))
# Wider pink halo and pale neon edges stay legible at thumbnail size.
line(91, 282, 108, 253, 3, (113, 109, 136))
line(266, 282, 250, 253, 3, (113, 109, 136))
rounded_rect(55, 267, 251, 99, 24, (65, 39, 85))
rounded_rect(61, 273, 239, 87, 21, (115, 47, 108))
rounded_rect(68, 280, 225, 73, 17, (186, 69, 137))
rounded_rect(74, 286, 213, 61, 13, (255, 154, 204))
box(78, 290, 205, 53, 10, (31, 29, 60), 4)
for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3)):
    text('OPEN', 100 + dx, 301 + dy, 6.7, (166, 60, 126))
for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
    text('OPEN', 100 + dx, 301 + dy, 6.7, (255, 201, 226))
text('OPEN', 100, 301, 6.7, (255, 110, 180))
# Clock hands deliberately read 3:00; small hanging 24-hour placard.
line(375, 116, 375, 143, 4, INK)
box(337, 137, 77, 43, 7, (245, 224, 168), 5)
text('24H', 349, 149, 3, INK)
oval(514, 201, 59, 59, (238, 233, 211), 7)
ellipse_outline(514, 201, 46, 46, 2, (203, 197, 179))
for a in range(0, 360, 30):
    v = math.radians(a)
    line(514 + 43 * math.cos(v), 201 + 43 * math.sin(v),
         514 + 48 * math.cos(v), 201 + 48 * math.sin(v), 3, INK)
line(514, 201, 514, 166, 5, INK)
line(514, 201, 543, 201, 7, INK)
circle(514, 201, 6, (209, 111, 102))
# Shelves: darker, quieter than the little cashier.
PACK = [(198, 89, 95), (216, 170, 74), (105, 158, 129), (147, 118, 163), (215, 132, 76)]
for unit, (sx, sw) in enumerate(((646, 165), (825, 169))):
    box(sx, 152, sw, 408, 7, (39, 68, 77), 6)
    for row in range(3):
        base = 280 + row * 130
        rect(sx + 7, base - 108, sw - 14, 103, (39, 63, 73))
        for k in range(4):
            x = sx + 14 + k * 35
            c = PACK[(k + row * 2 + unit) % len(PACK)]
            h = (67, 80, 73, 59)[(k + row) % 4]
            if row == 1 and k % 2 == 0:
                box(x + 3, base - h, 24, h, 7, c, 3)
                box(x + 8, base - h - 13, 14, 17, 3, (168, 179, 166), 2)
                rect(x + 7, base - 42, 16, 23, (217, 217, 189))
                circle(x + 15, base - 32, 4, c)
            elif row == 2:
                box(x, base - h, 28, h, 5, c, 3)
                ellipse(x + 14, base - h + 5, 11, 3, (202, 206, 192))
                rect(x + 4, base - 40, 20, 14, (226, 218, 187))
            else:
                shape([(x, base-3), (x+2, base-h), (x+27, base-h+3), (x+30, base-3)], c, 3)
                line(x + 6, base - h + 9, x + 23, base - h + 10, 2, (235, 217, 184))
                ellipse(x + 15, base - h / 2, 8, 11, (233, 218, 178))
                line(x + 10, base - h / 2, x + 20, base - h / 2, 3, c)
        rect(sx + 2, base, sw - 4, 12, INK)
        rect(sx + 6, base + 2, sw - 12, 6, (99, 136, 137))
        for x in (sx + 28, sx + 96):
            rect(x, base + 3, 20, 6, (232, 218, 176))
# Tiny moon-side-out break sign and mop bucket in the aisle.
line(946, 577, 946, 610, 3, INK)
box(916, 605, 61, 59, 8, (221, 192, 142), 5)
circle(947, 633, 16, (50, 77, 92))
circle(954, 627, 14, (221, 192, 142))
line(982, 715, 1004, 544, 8, INK)
line(982, 715, 1004, 544, 4, (202, 160, 112))
box(941, 747, 68, 77, 13, (204, 157, 78), 5)
ellipse(975, 753, 31, 9, (81, 117, 119))
arc(975, 753, 27, 30, 183, 357, 4, INK)
circle(951, 824, 8, INK)
circle(999, 824, 8, INK)
# Extra ladder in the aisle: visibly even taller than the cashier's stool.
for x, u in ((350, 316), (388, 414)):
    line(x, 610, u, 915, 14, INK)
    line(x, 610, u, 915, 7, (164, 116, 78))
for y in (669, 729, 789, 849):
    t = (y - 610) / 305
    line(350 - 34 * t, y, 388 + 26 * t, y, 12, INK)
    line(350 - 34 * t, y, 388 + 26 * t, y, 5, (210, 159, 100))
box(338, 597, 64, 23, 8, (213, 162, 102), 5)
# Counter has an open recessed cashier bay: tall stool remains legible.
box(40, 704, 950, 258, 14, (24, 140, 140), 8)
rect(52, 729, 926, 29, (13, 100, 109))
rect(61, 775, 312, 162, (29, 151, 148))
rect(641, 775, 327, 162, (29, 151, 148))
line(80, 788, 80, 923, 4, (63, 178, 164))
line(951, 788, 951, 923, 4, (63, 178, 164))
box(388, 735, 243, 227, 18, (30, 57, 63), 7)
ellipse(503, 944, 102, 15, (22, 46, 53))
# Stool, long legs, cross-rung. Seat behind the tiny vest.
for x, y, u, v in ((439, 651, 417, 938), (529, 651, 566, 938)):
    line(x, y, u, v, 20, INK)
    line(x, y, u, v, 10, (176, 119, 75))
    line(x + 2, y + 20, u + 2, v - 15, 3, (222, 170, 107))
line(427, 831, 552, 831, 15, INK)
line(427, 829, 552, 829, 7, (204, 148, 88))
oval(484, 650, 88, 21, (198, 142, 88), 6)
# Left and right counter surfaces frame, rather than hide, the stool.
shape([(41, 647), (369, 647), (399, 693), (399, 746), (41, 746)], (245, 232, 200), 7)
shape([(626, 646), (989, 646), (989, 746), (626, 746), (605, 697)], (245, 232, 200), 7)
line(47, 729, 388, 729, 4, (206, 179, 143))
line(635, 729, 981, 729, 4, (206, 179, 143))
# Belt and little rollers under the absurdly large tin.
box(59, 655, 310, 63, 21, (65, 68, 78), 6)
for x in (79, 100, 337, 354): line(x, 669, x + 10, 703, 2, (97, 103, 112))
line(102, 709, 328, 709, 3, (120, 128, 133))
# Tuna tin: cylinder almost as tall as its exhausted operator.
ellipse(240, 683, 105, 12, (44, 48, 57))
box(151, 454, 176, 203, 12, (157, 184, 198), 7)
rect(160, 467, 159, 162, (186, 207, 214))
rect(289, 467, 29, 175, (127, 157, 174))
rect(160, 498, 159, 119, (247, 209, 114))
rect(160, 505, 128, 104, (247, 221, 147))
rect(160, 498, 159, 7, (217, 122, 91))
rect(160, 610, 159, 7, (217, 122, 91))
text('TUNA', 175, 519, 4.2, INK)
ellipse(221, 575, 29, 14, (34, 119, 136))
polygon([(245, 575), (266, 560), (266, 590)], (34, 119, 136))
circle(205, 572, 3, CREAM)
arc(224, 577, 9, 7, 265, 85 + 360, 2, (247, 221, 147))
rect(283, 514, 30, 84, CREAM)
for i, w in ((0, 2), (4, 1), (7, 3), (12, 2), (16, 1), (19, 3), (24, 1)):
    rect(286 + i, 520, w, 70, INK)
oval(239, 455, 88, 24, (202, 219, 224), 6)
ellipse_outline(239, 455, 73, 14, 2, (114, 144, 161))
ellipse_outline(239, 455, 64, 10, 2, (175, 195, 205))
oval(253, 452, 13, 6, (127, 151, 164), 3)
line(163, 641, 316, 641, 5, (220, 230, 228))
arc(239, 646, 84, 16, 0, 180, 6, INK)
# Scanner arch turned towards barcode, with a short, unmistakable red beam.
box(337, 567, 44, 102, 13, (65, 80, 92), 6)
box(323, 655, 69, 28, 10, (80, 95, 105), 5)
shape([(337, 573), (330, 534), (344, 515), (367, 522), (373, 570)], (78, 95, 107), 6)
line(337, 537, 354, 541, 10, INK)
line(338, 537, 351, 540, 5, (255, 95, 107))
polygon([(339, 537), (283, 550), (283, 587)], (222, 118, 115))
line(337, 541, 286, 570, 9, (217, 69, 92))
line(337, 541, 286, 570, 5, (255, 65, 87))
for y in (551, 565, 580):
    line(285, y, 314, y, 7, (217, 69, 92))
    line(285, y, 314, y, 4, (255, 88, 110))
# Enlarged, outlined wordless BEEP burst; no caption or speech bubble.
shape([(347, 478), (355, 459), (365, 478), (385, 470), (376, 490),
       (392, 503), (370, 507), (362, 525), (350, 508), (330, 512),
       (339, 493), (326, 478)], (255, 217, 115), 4)
line(351, 488, 358, 480, 3, (255, 248, 205))
line(332, 463, 326, 455, 4, (255, 217, 115))
line(385, 457, 391, 449, 4, (255, 217, 115))
# Tail hangs well below counter height, with an unhurried curl.
for width, c in ((29, INK), (17, FUR)):
    line(528, 631, 564, 727, width, c)
    line(564, 727, 575, 789, width, c)
    arc(549, 787, 26, 27, 0, 190, width, c)
for x, y in ((548, 691), (557, 716), (570, 761)):
    line(x - 7, y + 3, x + 7, y - 3, 6, STRIPE)
arc(549, 787, 26, 27, 105, 178, 16, STRIPE)
# One hind leg and a cream foot dangling just above the rung.
line(480, 639, 477, 784, 27, INK)
line(480, 639, 477, 784, 16, FUR)
for y in (718, 748): line(470, y, 484, y + 3, 5, STRIPE)
oval(478, 792, 23, 14, CREAM, 5)
line(469, 792, 468, 800, 2, STRIPE)
line(480, 793, 479, 802, 2, STRIPE)
# Oversized uniform: narrow neck, drooping shoulders, large loose hem.
shape([(448, 491), (510, 491), (542, 524), (554, 632),
       (522, 651), (479, 641), (431, 649), (417, 623), (420, 531)], TEAL, 7)
polygon([(444, 497), (478, 519), (506, 497), (493, 566), (469, 568)], CREAM)
shape([(442, 499), (470, 526), (455, 554), (431, 521)], (54, 184, 170), 4)
shape([(510, 498), (482, 525), (496, 552), (528, 521)], (54, 184, 170), 4)
line(479, 549, 479, 637, 3, (11, 103, 116))
for y in (573, 598, 623): circle(480, y, 2.8, (223, 213, 176))
box(491, 564, 59, 23, 3, (250, 242, 225), 3)
text('PUDDING', 495, 572, 1.22, INK)
line(436, 597, 462, 599, 3, (8, 105, 115))
line(436, 599, 439, 619, 3, (8, 105, 115))
line(439, 619, 462, 619, 3, (8, 105, 115))
# The reach: absurd length, tiny flattened paw planted on the barcode side.
line(429, 522, 328, 540, 25, INK)
line(429, 522, 328, 540, 14, FUR)
line(421, 523, 410, 525, 25, TEAL)
line(385, 523, 387, 536, 6, STRIPE)
line(364, 527, 366, 540, 6, STRIPE)
line(342, 532, 344, 545, 5, STRIPE)
oval(315, 540, 22, 10, CREAM, 4)
line(302, 539, 303, 545, 2, STRIPE)
line(310, 539, 311, 546, 2, STRIPE)
# Ears, broad cheeks, tiny muzzle; all expression is in the lids.
shape([(401, 388), (401, 310), (453, 355)], FUR, 7)
shape([(493, 354), (545, 319), (551, 395)], FUR, 7)
polygon([(411, 328), (413, 368), (438, 353)], (213, 150, 153))
polygon([(532, 337), (511, 358), (540, 374)], (213, 150, 153))
oval(474, 425, 91, 79, FUR, 7)
polygon([(391, 418), (405, 407), (405, 437)], STRIPE)
polygon([(556, 418), (541, 408), (541, 438)], STRIPE)
polygon([(390, 449), (411, 439), (407, 455)], STRIPE)
polygon([(554, 448), (535, 440), (540, 458)], STRIPE)
for x, y, u, v in ((453, 365, 458, 393), (474, 362, 474, 391), (495, 365, 490, 393)):
    line(x, y, u, v, 8, STRIPE)
# Broad half-lids, dark flat brows, small straight-ahead pupils. No smile.
for x in (438, 508):
    ellipse(x, 432, 30, 20, INK)
    ellipse(x, 433, 26, 15, (238, 230, 187))
    rect(x - 32, 410, 64, 22, FUR)
    ellipse(x, 439, 6.5, 8, INK)
    line(x - 29, 431, x + 29, 431, 9, INK)
    line(x - 23, 406, x + 23, 406, 7, INK)
    arc(x, 436, 29, 16, 30, 150, 3, STRIPE)
ellipse(461, 467, 24, 15, CREAM)
ellipse(487, 467, 24, 15, CREAM)
shape([(466, 454), (483, 454), (475, 461)], (217, 135, 146), 2.5)
line(475, 462, 475, 475, 2.5, INK)
line(462, 477, 488, 477, 3.5, INK)
for x, y in ((449, 463), (455, 468), (495, 463), (491, 470)): circle(x, y, 1.4, STRIPE)
line(424, 460, 390, 452, 2.5, INK)
line(423, 471, 388, 474, 2.5, INK)
line(524, 460, 558, 452, 2.5, INK)
line(525, 470, 551, 473, 2.5, INK)
line(551, 473, 558, 484, 2.5, INK)
# Cap tilted; right ear tip bent over the oversized strap.
shape([(418, 364), (425, 336), (495, 329), (522, 351), (520, 370)], TEAL, 6)
line(435, 344, 487, 337, 3, (63, 185, 175))
shape([(411, 362), (518, 349), (551, 366), (543, 379), (420, 379)], (10, 105, 115), 6)
line(422, 370, 535, 366, 3, (62, 183, 170))
shape([(525, 347), (545, 331), (548, 355), (539, 360)], FUR, 4)
polygon([(533, 347), (542, 339), (543, 353)], (213, 150, 153))
# Coffee raised to chin; cream paw wraps round cup, handle stays visible.
line(528, 551, 548, 570, 24, INK)
line(528, 551, 548, 570, 13, FUR)
line(548, 570, 563, 535, 23, INK)
line(548, 570, 563, 535, 13, FUR)
line(544, 554, 554, 561, 5, STRIPE)
oval(600, 523, 17, 18, (229, 173, 112), 5)
ellipse(600, 523, 8, 10, (30, 58, 74))
box(549, 494, 48, 55, 9, (238, 191, 133), 5)
rect(555, 507, 36, 8, (251, 221, 176))
oval(573, 496, 24, 8, (108, 70, 63), 4)
ellipse(572, 495, 16, 3, (68, 46, 47))
oval(554, 538, 12, 9, CREAM, 4)
line(549, 536, 558, 536, 1.8, STRIPE)
line(549, 541, 558, 541, 1.8, STRIPE)
arc(570, 475, 7, 11, 90, 270, 3, (184, 207, 198))
arc(570, 453, 7, 11, -90, 90, 3, (184, 207, 198))
arc(586, 465, 5, 9, 90, 270, 2, (135, 171, 173))
# Register has weight: big machine, small operator, bright readable total.
ellipse(745, 687, 110, 13, (197, 177, 145))
shape([(673, 558), (802, 558), (848, 638), (654, 638)], (78, 92, 103), 7)
box(651, 627, 206, 64, 10, (65, 79, 92), 7)
rect(663, 655, 181, 5, (113, 128, 135))
box(668, 666, 160, 15, 3, (39, 49, 63), 3)
circle(837, 674, 3, (231, 192, 113))
line(738, 555, 738, 513, 21, INK)
line(738, 555, 738, 513, 10, (100, 120, 128))
box(670, 453, 164, 69, 12, (76, 94, 105), 6)
box(680, 463, 144, 44, 6, (29, 65, 59), 4)
text('$3.50', 690, 476, 4.1, (162, 246, 164))
circle(817, 514, 2.5, (170, 246, 172))
for row in range(4):
    for col in range(5):
        x, y = 688 + col * 25 - row * 5, 572 + row * 14
        shape([(x, y), (x+17, y), (x+21, y+8), (x-3, y+8)],
              (226, 220, 194) if col < 4 else (221, 149, 110), 1.5)
box(805, 592, 23, 29, 4, (147, 205, 175), 2)
# Curling receipt, deliberately no legible type.
box(819, 548, 36, 11, 4, (28, 38, 51), 2)
shape([(823, 553), (826, 532), (820, 512), (823, 485), (848, 482),
       (845, 511), (853, 534), (849, 553)], (250, 240, 213), 3)
for y in (499, 508, 520, 529, 538): line(829, y, 841, y, 1.5, (155, 156, 147))
# Glass tip jar, coins and a fish label instead of lettering.
box(871, 574, 61, 85, 13, (115, 167, 171), 4)
rounded_rect(880, 588, 43, 62, 7, (139, 183, 181))
for x, y in ((887, 642), (900, 646), (915, 641), (897, 634)):
    oval(x, y, 8, 4, (236, 192, 96), 1.5)
box(868, 570, 67, 14, 5, (180, 204, 198), 4)
rect(881, 593, 4, 27, (211, 232, 215))
box(882, 604, 40, 24, 4, (244, 228, 187), 2)
ellipse(899, 616, 9, 5, (39, 123, 133))
polygon([(905, 616), (914, 610), (914, 622)], (39, 123, 133))
circle(895, 615, 1, CREAM)
# Customer basket at far edge, milk only, small and quiet.
shape([(853, 665), (975, 665), (962, 720), (865, 720)], (210, 116, 102), 5)
shape([(884, 642), (884, 610), (901, 595), (927, 603), (929, 665), (886, 665)], (234, 229, 199), 4)
polygon([(884, 610), (901, 617), (927, 603), (901, 595)], (160, 194, 189))
polygon([(901, 617), (927, 603), (929, 665), (902, 665)], (133, 178, 182))
rect(887, 633, 13, 18, (98, 153, 168))
line(901, 595, 909, 590, 4, (225, 219, 194))
arc(915, 666, 43, 40, 180, 360, 6, INK)
arc(915, 666, 43, 40, 180, 360, 2, (232, 157, 124))
box(851, 662, 127, 12, 4, (224, 134, 111), 4)
for x in range(868, 964, 17): line(x, 684, x + 3, 707, 5, (120, 77, 77))
line(867, 715, 961, 715, 3, (240, 163, 125))
# Final quiet texture: panel seam and worn stool feet, no extra words.
line(65, 949, 380, 949, 5, (10, 98, 109))
line(642, 949, 968, 949, 5, (10, 98, 109))
line(84, 892, 104, 887, 2, (63, 178, 164))
line(878, 913, 909, 910, 2, (63, 178, 164))

# Exact 2x2 box filter; PNG RGB8, filter 0, no ancillary chunks.
def png():
    raw = bytearray((W * 3 + 1) * H)
    stride = N * 3
    for y in range(H):
        dst = y * (W * 3 + 1) + 1
        top = y * SS * stride
        for x in range(W):
            k = top + x * SS * 3
            for c in range(3):
                raw[dst + x * 3 + c] = (pix[k+c] + pix[k+c+3] +
                    pix[k+c+stride] + pix[k+c+stride+3]) // 4
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', binascii.crc32(kind + data) & 0xffffffff)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)) +
            chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))

if __name__ == '__main__':
    data = png()
    assert len(data) <= 1048576
    out = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, 'entry.png')
    with open(path, 'wb') as f: f.write(data)
    os.chmod(path, 0o644)
    print(len(data))
