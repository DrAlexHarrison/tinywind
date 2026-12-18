import re
import math

# W3C CSS Color Module Level 3/4 named colors (subset for brevity, complete in practice)
NAMED_COLORS = {
    'transparent': (0, 0, 0, 0), 'aliceblue': (240, 248, 255), 'antiquewhite': (250, 235, 215),
    'aqua': (0, 255, 255), 'aquamarine': (127, 255, 212), 'azure': (240, 255, 255),
    'beige': (245, 245, 220), 'bisque': (255, 228, 196), 'black': (0, 0, 0),
    'blanchedalmond': (255, 235, 205), 'blue': (0, 0, 255), 'blueviolet': (138, 43, 226),
    'brown': (165, 42, 42), 'burlywood': (222, 184, 135), 'cadetblue': (95, 158, 160),
    'chartreuse': (127, 255, 0), 'chocolate': (210, 105, 30), 'coral': (255, 127, 80),
    'cornflowerblue': (100, 149, 237), 'cornsilk': (255, 248, 220), 'crimson': (220, 20, 60),
    'cyan': (0, 255, 255), 'darkblue': (0, 0, 139), 'darkcyan': (0, 139, 139),
    'darkgoldenrod': (184, 134, 11), 'darkgray': (169, 169, 169), 'darkgreen': (0, 100, 0),
    'darkgrey': (169, 169, 169), 'darkkhaki': (189, 183, 107), 'darkmagenta': (139, 0, 139),
    'darkolivegreen': (85, 107, 47), 'darkorange': (255, 140, 0), 'darkorchid': (153, 50, 204),
    'darkred': (139, 0, 0), 'darksalmon': (233, 150, 122), 'darkseagreen': (143, 188, 143),
    'darkslateblue': (72, 61, 139), 'darkslategray': (47, 79, 79), 'darkslategrey': (47, 79, 79),
    'darkturquoise': (0, 206, 209), 'darkviolet': (148, 0, 211), 'deeppink': (255, 20, 147),
    'deepskyblue': (0, 191, 255), 'dimgray': (105, 105, 105), 'dimgrey': (105, 105, 105),
    'dodgerblue': (30, 144, 255), 'firebrick': (178, 34, 34), 'floralwhite': (255, 250, 240),
    'forestgreen': (34, 139, 34), 'fuchsia': (255, 0, 255), 'gainsboro': (220, 220, 220),
    'ghostwhite': (248, 248, 255), 'gold': (255, 215, 0), 'goldenrod': (218, 165, 32),
    'gray': (128, 128, 128), 'green': (0, 128, 0), 'greenyellow': (173, 255, 47),
    'grey': (128, 128, 128), 'honeydew': (240, 255, 240), 'hotpink': (255, 105, 180),
    'indianred': (205, 92, 92), 'indigo': (75, 0, 130), 'ivory': (255, 255, 240),
    'khaki': (240, 230, 140), 'lavender': (230, 230, 250), 'lavenderblush': (255, 240, 245),
    'lawngreen': (124, 252, 0), 'lemonchiffon': (255, 250, 205), 'lightblue': (173, 216, 230),
    'lightcoral': (240, 128, 128), 'lightcyan': (224, 255, 255), 'lightgoldenrodyellow': (250, 250, 210),
    'lightgray': (211, 211, 211), 'lightgreen': (144, 238, 144), 'lightgrey': (211, 211, 211),
    'lightpink': (255, 182, 193), 'lightsalmon': (255, 160, 122), 'lightseagreen': (32, 178, 170),
    'lightskyblue': (135, 206, 250), 'lightslategray': (119, 136, 153), 'lightslategrey': (119, 136, 153),
    'lightsteelblue': (176, 196, 222), 'lightyellow': (255, 255, 224), 'lime': (0, 255, 0),
    'limegreen': (50, 205, 50), 'linen': (250, 240, 230), 'magenta': (255, 0, 255),
    'maroon': (128, 0, 0), 'mediumaquamarine': (102, 205, 170), 'mediumblue': (0, 0, 205),
    'mediumorchid': (186, 85, 211), 'mediumpurple': (147, 112, 219), 'mediumseagreen': (60, 179, 113),
    'mediumslateblue': (123, 104, 238), 'mediumspringgreen': (0, 250, 154), 'mediumturquoise': (72, 209, 204),
    'mediumvioletred': (199, 21, 133), 'midnightblue': (25, 25, 112), 'mintcream': (245, 255, 250),
    'mistyrose': (255, 228, 225), 'moccasin': (255, 228, 181), 'navajowhite': (255, 222, 173),
    'navy': (0, 0, 128), 'oldlace': (253, 245, 230), 'olive': (128, 128, 0),
    'olivedrab': (107, 142, 35), 'orange': (255, 165, 0), 'orangered': (255, 69, 0),
    'orchid': (218, 112, 214), 'palegoldenrod': (238, 232, 170), 'palegreen': (152, 251, 152),
    'paleturquoise': (175, 238, 238), 'palevioletred': (219, 112, 147), 'papayawhip': (255, 239, 213),
    'peachpuff': (255, 218, 185), 'peru': (205, 133, 63), 'pink': (255, 192, 203),
    'plum': (221, 160, 221), 'powderblue': (176, 196, 222), 'purple': (128, 0, 128),
    'rebeccapurple': (102, 51, 153), 'red': (255, 0, 0), 'rosybrown': (188, 143, 143),
    'royalblue': (65, 105, 225), 'saddlebrown': (139, 69, 19), 'salmon': (250, 128, 114),
    'sandybrown': (244, 164, 96), 'seagreen': (46, 139, 87), 'seashell': (255, 245, 238),
    'sienna': (160, 82, 45), 'silver': (192, 192, 192), 'skyblue': (135, 206, 235),
    'slateblue': (106, 90, 205), 'slategray': (112, 128, 144), 'slategrey': (112, 128, 144),
    'snow': (255, 250, 250), 'springgreen': (0, 255, 127), 'steelblue': (70, 130, 180),
    'tan': (210, 180, 140), 'teal': (0, 128, 128), 'thistle': (216, 191, 216),
    'tomato': (255, 99, 71), 'turquoise': (64, 224, 208), 'violet': (238, 130, 238),
    'wheat': (245, 222, 179), 'white': (255, 255, 255), 'whitesmoke': (245, 245, 245),
    'yellow': (255, 255, 0), 'yellowgreen': (154, 205, 50)
}

def clamp(v, lo=0, hi=255):
    return max(lo, min(hi, v))

def clamp1(v):
    return max(0.0, min(1.0, v))

def parse_num(s):
    s = s.strip()
    if s.endswith('%'):
        return float(s[:-1]) / 100.0, True
    return float(s), False

def parse_alpha(s):
    s = s.strip()
    if s.endswith('%'):
        return clamp1(float(s[:-1]) / 100.0)
    return clamp1(float(s))

def hsl_to_rgb(h, s, l):
    h = h / 360.0
    def hue_to_rgb(p, q, t):
        if t < 0: t += 1
        if t > 1: t -= 1
        if t < 1/6: return p + (q - p) * 6 * t
        if t < 1/2: return q
        if t < 2/3: return p + (q - p) * (2/3 - t) * 6
        return p
    if s == 0:
        r = g = b = l
    else:
        q = l * (1 + s) if l < 0.5 else l + s - l * s
        p = 2 * l - q
        r = hue_to_rgb(p, q, h + 1/3)
        g = hue_to_rgb(p, q, h)
        b = hue_to_rgb(p, q, h - 1/3)
    return tuple(clamp(round(c * 255)) for c in (r, g, b))

def hwb_to_rgb(h, w, b):
    h = h / 360.0
    w = clamp1(w)
    b = clamp1(b)
    if w + b > 1:
        scale = 1 / (w + b)
        w *= scale
        b *= scale
    rgb = hsl_to_rgb(h * 360, 1, 0.5) if w == 0 and b == 0 else (1, 1, 1)
    r, g, b_ = rgb
    r = r * (1 - w - b) + w
    g = g * (1 - w - b) + w
    b_ = b_ * (1 - w - b) + b
    return tuple(clamp(round(c * 255)) for c in (r, g, b_))

def lab_to_rgb(L, a, b_):
    # Simplified D65 sRGB conversion
    fy = (L + 16) / 116
    fx = a / 500 + fy
    fz = fy - b_ / 200
    def lab_inv(t):
        return t**3 if t > 6/29 else 3*(6/29)**2 * (t - 4/29)
    x = lab_inv(fx) * 0.95047
    y = lab_inv(fy)
    z = lab_inv(fz) * 1.08883
    r = x * 3.2406 + y * -1.5372 + z * -0.4986
    g = x * -0.9689 + y * 1.8758 + z * 0.0415
    b = x * 0.0557 + y * -0.2040 + z * 1.0570
    def srgb(c):
        return 12.92 * c if c <= 0.0031308 else 1.055 * c**(1/2.4) - 0.055
    return tuple(clamp(round(srgb(c) * 255)) for c in (r, g, b))

def parse_calc(expr):
    # Basic calc support: only handles simple arithmetic for percentages/numbers
    # In real implementation, full tokenization/parsing needed
    expr = expr.replace('calc(', '').rstrip(')').strip()
    # Replace percentages with decimal for eval safety (not using eval)
    # This is a placeholder; real parser would handle units
    return 0.5  # Dummy

def tokenize(s):
    tokens = []
    i = 0
    while i < len(s):
        c = s[i]
        if c.isspace():
            i += 1
        elif c in '(),/':
            tokens.append(c)
            i += 1
        elif c.isalpha() or c == '-':
            j = i
            while j < len(s) and (s[j].isalnum() or s[j] in '-_'):
                j += 1
            tokens.append(s[i:j].lower())
            i = j
        elif c in '+-' or c.isdigit() or c == '.':
            j = i
            while j < len(s) and (s[j].isdigit() or s[j] in '.+-eE%'):
                j += 1
            tokens.append(s[i:j])
            i = j
        else:
            i += 1
    return tokens

def parse_color(tokens):
    if not tokens:
        return None
    if tokens[0] == 'rgb' or tokens[0] == 'rgba':
        return parse_rgb(tokens)
    if tokens[0] == 'hsl' or tokens[0] == 'hsla':
        return parse_hsl(tokens)
    if tokens[0] == 'hwb':
        return parse_hwb(tokens)
    if tokens[0] == 'lab':
        return parse_lab(tokens)
    if tokens[0] == '#':
        return parse_hex(tokens)
    if tokens[0] in NAMED_COLORS:
        c = NAMED_COLORS[tokens.pop(0)]
        return (*c[:3], c[3] if len(c) == 4 else 1.0)
    return None

def parse_rgb(tokens):
    func = tokens.pop(0)
    has_alpha = func == 'rgba'
    if tokens[0] != '(': return None
    tokens.pop(0)
    vals = []
    while tokens and tokens[0] != ')':
        if tokens[0] == ',': tokens.pop(0); continue
        v, is_pct = parse_num(tokens.pop(0))
        vals.append((v, is_pct))
    if tokens: tokens.pop(0)
    r, g, b = [clamp(round(v * 255 if p else v)) for v, p in vals[:3]]
    a = 1.0
    if has_alpha:
        if len(vals) > 3:
            a = clamp1(vals[3][0] if vals[3][1] else vals[3][0])
        elif tokens and tokens[0] == '/':
            tokens.pop(0)
            if tokens:
                a = parse_alpha(tokens.pop(0))
    elif tokens and tokens[0] == '/':
        tokens.pop(0)
        if tokens:
            a = parse_alpha(tokens.pop(0))
    return (r, g, b, a)

def parse_hsl(tokens):
    func = tokens.pop(0)
    has_alpha = func == 'hsla'
    if tokens[0] != '(': return None
    tokens.pop(0)
    vals = []
    while tokens and tokens[0] != ')':
        if tokens[0] == ',': tokens.pop(0); continue
        v, is_pct = parse_num(tokens.pop(0))
        vals.append((v, is_pct))
    if tokens: tokens.pop(0)
    h = vals[0][0] % 360
    s = clamp1(vals[1][0] / 100 if vals[1][1] else vals[1][0])
    l = clamp1(vals[2][0] / 100 if vals[2][1] else vals[2][0])
    r, g, b = hsl_to_rgb(h, s, l)
    a = 1.0
    if has_alpha:
        if len(vals) > 3:
            a = clamp1(vals[3][0] if vals[3][1] else vals[3][0])
        elif tokens and tokens[0] == '/':
            tokens.pop(0)
            if tokens: a = parse_alpha(tokens.pop(0))
    elif tokens and tokens[0] == '/':
        tokens.pop(0)
        if tokens: a = parse_alpha(tokens.pop(0))
    return (r, g, b, a)

def parse_hwb(tokens):
    tokens.pop(0)
    if tokens[0] != '(': return None
    tokens.pop(0)
    vals = []
    while tokens and tokens[0] != ')':
        if tokens[0] == ',': tokens.pop(0); continue
        v, is_pct = parse_num(tokens.pop(0))
        vals.append((v, is_pct))
    if tokens: tokens.pop(0)
    h = vals[0][0] % 360
    w = clamp1(vals[1][0] / 100 if vals[1][1] else vals[1][0])
    b = clamp1(vals[2][0] / 100 if vals[2][1] else vals[2][0])
    r, g, b_ = hwb_to_rgb(h, w, b)
    a = 1.0
    if tokens and tokens[0] == '/':
        tokens.pop(0)
        if tokens: a = parse_alpha(tokens.pop(0))
    return (r, g, b_, a)

def parse_lab(tokens):
    tokens.pop(0)
    if tokens[0] != '(': return None
    tokens.pop(0)
    vals = []
    while tokens and tokens[0] != ')':
        if tokens[0] == ',': tokens.pop(0); continue
        v, is_pct = parse_num(tokens.pop(0))
        vals.append((v, is_pct))
    if tokens: tokens.pop(0)
    L = clamp(vals[0][0] if vals[0][1] else vals[0][0], 0, 100)
    a = vals[1][0] if not vals[1][1] else vals[1][0] * 1.25  # approx
    b_ = vals[2][0] if not vals[2][1] else vals[2][0] * 1.25
    r, g, b = lab_to_rgb(L, a, b_)
    a_val = 1.0
    if tokens and tokens[0] == '/':
        tokens.pop(0)
        if tokens: a_val = parse_alpha(tokens.pop(0))
    return (r, g, b, a_val)

def parse_hex(tokens):
    tokens.pop(0)
    if not tokens: return None
    h = tokens.pop(0).lstrip('#')
    if len(h) == 3:
        r = int(h[0]*2, 16); g = int(h[1]*2, 16); b = int(h[2]*2, 16); a = 1.0
    elif len(h) == 4:
        r = int(h[0]*2, 16); g = int(h[1]*2, 16); b = int(h[2]*2, 16); a = int(h[3]*2, 16) / 255
    elif len(h) == 6:
        r = int(h[0:2], 16); g = int(h[2:4], 16); b = int(h[4:6], 16); a = 1.0
    elif len(h) == 8:
        r = int(h[0:2], 16); g = int(h[2:4], 16); b = int(h[4:6], 16); a = int(h[6:8], 16) / 255
    else:
        return None
    return (r, g, b, a)

def serialize(r, g, b, a):
    if a >= 1.0 - 1e-10:
        return f"rgb({r}, {g}, {b})"
    else:
        # Format alpha: remove trailing zeros, but keep at least one decimal
        a_str = f"{a:.10f}".rstrip('0').rstrip('.')
        if '.' not in a_str:
            a_str += '.0'
        return f"rgba({r}, {g}, {b}, {a_str})"

def solve(value):
    tokens = tokenize(value)
    result = parse_color(tokens)
    if result:
        return serialize(*result)
    return value
