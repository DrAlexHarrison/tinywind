import tree, color, url

def solve(value):
    html, W, H = value[0], value[1], value[2]
    doc = tree.parse(html)
    canvas = [['ffffff'] * W for _ in range(H)]

    def parse_len(v, default=0):
        if not v: return default
        v = v.strip()
        if v.endswith('px'): return int(v[:-2])
        return default

    def parse_bg(v):
        if not v: return None
        res = color.solve(v)
        if res.startswith('rgb'):
            nums = list(map(int, res[res.find('(')+1:res.find(')')].split(',')))
            return '%02x%02x%02x' % tuple(nums[:3])
        if res.startswith('#'):
            h = res[1:]
            if len(h) == 3: h = ''.join(c*2 for c in h)
            return h.lower()
        return res.lower()

    def layout(node, x, y, clip_w, clip_h):
        if not isinstance(node, dict): return
        tag = node.get('tag', '')
        if tag in ('head', 'style', 'script'): return
        style = node.get('attrs', {}).get('style', '')
        styles = {}
        for part in style.split(';'):
            if ':' in part:
                k, v = part.split(':', 1)
                styles[k.strip()] = v.strip()

        w = parse_len(styles.get('width', 'auto'))
        h = parse_len(styles.get('height', 'auto'))
        if w == 0 and tag != 'body': w = clip_w
        if h == 0 and tag != 'body': h = clip_h

        pad = parse_len(styles.get('padding', '0'))
        border = parse_len(styles.get('border', '0'))
        margin = parse_len(styles.get('margin', '0'))

        bx, by = x + margin, y + margin
        cx, cy = bx + border, by + border
        ix, iy = cx + pad, cy + pad
        iw = max(0, w - border*2 - pad*2)
        ih = max(0, h - border*2 - pad*2)

        bg = parse_bg(styles.get('background-color', ''))
        border_col = parse_bg(styles.get('border-color', ''))

        for yy in range(h):
            ry = y + yy
            if 0 <= ry < H:
                for xx in range(w):
                    rx = x + xx
                    if 0 <= rx < W:
                        if xx < margin or xx >= w - margin or yy < margin or yy >= h - margin:
                            if margin and bg: canvas[ry][rx] = bg
                        elif xx < margin + border or xx >= w - margin - border or yy < margin + border or yy >= h - margin - border:
                            if border_col: canvas[ry][rx] = border_col
                            elif bg: canvas[ry][rx] = bg
                        elif xx < margin + border + pad or xx >= w - margin - border - pad or yy < margin + border + pad or yy >= h - margin - border - pad:
                            if bg: canvas[ry][rx] = bg
                        else:
                            if bg: canvas[ry][rx] = bg

        for child in node.get('children', []):
            if isinstance(child, dict):
                layout(child, ix, iy, iw, ih)

    body = None
    for child in doc.get('children', []):
        if isinstance(child, dict) and child.get('tag') == 'body':
            body = child
            break
    if not body:
        body = doc

    layout(body, 0, 0, W, H)
    return canvas

def links(html, base):
    doc = tree.parse(html)
    res = []
    def walk(node):
        if not isinstance(node, dict): return
        if node.get('tag') == 'a':
            href = node.get('attrs', {}).get('href', '')
            if href:
                res.append(url.solve([href, base]))
        for child in node.get('children', []):
            walk(child)
    walk(doc)
    return res
