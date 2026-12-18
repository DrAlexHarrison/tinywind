import tree, color, url
import re


def solve(value):
    html, W, H = value[0], value[1], value[2]
    doc = tree.parse(html)
    canvas = [['ffffff'] * W for _ in range(H)]

    def split_declarations(text):
        """Split CSS declarations on top-level semicolons only."""
        parts = []
        buf = []
        quote = None
        escaped = False
        depth = 0
        i = 0
        n = len(text)

        while i < n:
            ch = text[i]

            if quote is not None:
                buf.append(ch)
                if escaped:
                    escaped = False
                elif ch == '\\':
                    escaped = True
                elif ch == quote:
                    quote = None
                i += 1
                continue

            if ch == '/' and i + 1 < n and text[i + 1] == '*':
                i += 2
                while i + 1 < n and not (
                    text[i] == '*' and text[i + 1] == '/'
                ):
                    i += 1
                if i + 1 < n:
                    i += 2
                else:
                    i = n
                buf.append(' ')
                continue

            if ch in ('"', "'"):
                quote = ch
                buf.append(ch)
                i += 1
                continue

            if ch == '(':
                depth += 1
                buf.append(ch)
                i += 1
                continue

            if ch == ')':
                if depth:
                    depth -= 1
                buf.append(ch)
                i += 1
                continue

            if ch == ';' and depth == 0:
                declaration = ''.join(buf).strip()
                if declaration:
                    parts.append(declaration)
                buf = []
                i += 1
                continue

            buf.append(ch)
            i += 1

        declaration = ''.join(buf).strip()
        if declaration:
            parts.append(declaration)
        return parts

    def split_css_tokens(text):
        """Split a CSS value into top-level whitespace-separated tokens."""
        tokens = []
        buf = []
        quote = None
        escaped = False
        depth = 0

        for ch in text or '':
            if quote is not None:
                buf.append(ch)
                if escaped:
                    escaped = False
                elif ch == '\\':
                    escaped = True
                elif ch == quote:
                    quote = None
                continue

            if ch in ('"', "'"):
                quote = ch
                buf.append(ch)
                continue

            if ch == '(':
                depth += 1
                buf.append(ch)
                continue

            if ch == ')':
                if depth:
                    depth -= 1
                buf.append(ch)
                continue

            if ch.isspace() and depth == 0:
                if buf:
                    tokens.append(''.join(buf))
                    buf = []
                continue

            buf.append(ch)

        if buf:
            tokens.append(''.join(buf))
        return tokens

    def parse_len(value):
        """Return an integer pixel length, or None when not specified."""
        if value is None:
            return None
        text = value.strip()
        if not text or text.lower() == 'auto':
            return None

        match = re.fullmatch(r'([+-]?\d+)\s*(px)?', text, re.I)
        if not match:
            return None

        number = int(match.group(1))
        unit = match.group(2)
        if unit is None and number != 0:
            return None
        return number

    border_styles = {
        'none', 'hidden', 'dotted', 'dashed', 'solid', 'double',
        'groove', 'ridge', 'inset', 'outset'
    }

    def parse_border_width(value):
        if value is None:
            return None
        text = value.strip().lower()
        if not text:
            return None
        if text == 'thin':
            return 1
        if text == 'medium':
            return 3
        if text == 'thick':
            return 5
        number = parse_len(text)
        if number is None:
            return None
        return max(0, number)

    def expand_border(value):
        """Expand a uniform border shorthand into width/style/color."""
        tokens = split_css_tokens(value)
        if not tokens:
            return None

        width = 'medium'
        style = 'none'
        border_color = 'currentcolor'
        got_width = got_style = got_color = False

        for token in tokens:
            lowered = token.strip().lower()

            if not got_style and lowered in border_styles:
                style = lowered
                got_style = True
                continue

            if not got_width and parse_border_width(token) is not None:
                width = token
                got_width = True
                continue

            if not got_color:
                border_color = token
                got_color = True
                continue

            return None

        return width, style, border_color

    def parse_styles(style):
        styles = {}
        important = set()

        def assign(prop, value, priority):
            if prop in important and not priority:
                return
            if priority:
                important.add(prop)
            styles[prop] = value

        for declaration in split_declarations(style or ''):
            if ':' not in declaration:
                continue
            name, val = declaration.split(':', 1)
            name = name.strip().lower()
            if not name:
                continue
            val, priority = re.subn(r'\s*!\s*important\s*$', '', val, flags=re.I)
            val = val.strip()
            if name == 'border':
                expanded = expand_border(val)
                if expanded is not None:
                    width, border_style, border_color = expanded
                    assign('border-width', width, priority)
                    assign('border-style', border_style, priority)
                    assign('border-color', border_color, priority)
                continue
            if name == 'background-color' and val.lower() != 'transparent':
                # An invalid later declaration must leave the earlier one in place.
                if parse_bg(val) is None:
                    continue
            assign(name, val, priority)
        return styles

    def parse_bg(value):
        if not value:
            return None

        text = value.strip()
        if not text or text.lower() in ('transparent', 'none'):
            return None

        result = None
        try:
            result = color.solve(text)
        except Exception:
            result = None

        if not result and text.lower() != text:
            try:
                result = color.solve(text.lower())
            except Exception:
                result = None

        if not result:
            return None

        result = str(result).strip()
        lowered = result.lower()

        if lowered in ('', 'transparent', 'none'):
            return None

        rgb_match = re.fullmatch(r'rgba?\((.*)\)', lowered, re.S)
        if rgb_match:
            inside = rgb_match.group(1).strip()
            if ',' in inside:
                fields = [field.strip() for field in inside.split(',')]
            else:
                fields = [field for field in re.split(r'[\s/]+', inside) if field]

            if len(fields) < 3:
                return None

            numbers = []
            for field in fields[:3]:
                try:
                    if field.endswith('%'):
                        number = int(round(float(field[:-1]) * 255 / 100))
                    else:
                        number = int(float(field))
                except Exception:
                    return None
                numbers.append(max(0, min(255, number)))

            return '%02x%02x%02x' % tuple(numbers)

        if lowered.startswith('#'):
            hex_value = lowered[1:]
            if re.fullmatch(r'[0-9a-f]{3}', hex_value):
                hex_value = ''.join(c * 2 for c in hex_value)
            elif re.fullmatch(r'[0-9a-f]{4}', hex_value):
                hex_value = ''.join(c * 2 for c in hex_value)
                hex_value = hex_value[:6]
            elif re.fullmatch(r'[0-9a-f]{8}', hex_value):
                hex_value = hex_value[:6]

            if re.fullmatch(r'[0-9a-f]{6}', hex_value):
                return hex_value
            return None

        if re.fullmatch(r'[0-9a-f]{6}', lowered):
            return lowered
        if re.fullmatch(r'[0-9a-f]{3}', lowered):
            return ''.join(c * 2 for c in lowered)
        return None

    def parse_border_color(value):
        text = (value or '').strip()
        lowered = text.lower()
        if not text or lowered == 'currentcolor':
            return '000000'
        if lowered in ('transparent', 'none'):
            return None
        return parse_bg(text)

    def fill_rect(left, top, width, height, fill):
        if fill is None or width <= 0 or height <= 0:
            return

        x0 = max(0, left)
        x1 = min(W, left + width)
        y0 = max(0, top)
        y1 = min(H, top + height)

        if x0 >= x1 or y0 >= y1:
            return

        row_fill = [fill] * (x1 - x0)
        for yy in range(y0, y1):
            canvas[yy][x0:x1] = row_fill

    def draw_border(left, top, width, height, thickness, fill):
        if fill is None or thickness <= 0 or width <= 0 or height <= 0:
            return

        fill_rect(left, top, width, thickness, fill)
        fill_rect(
            left, top + height - thickness, width, thickness, fill
        )

        middle_height = height - thickness * 2
        if middle_height > 0:
            fill_rect(left, top + thickness, thickness, middle_height, fill)
            fill_rect(
                left + width - thickness,
                top + thickness,
                thickness,
                middle_height,
                fill
            )

    def layout(node, x, y, available_w, available_h):
        if not isinstance(node, dict):
            return

        tag = (node.get('tag') or '').lower()
        if tag in ('head', 'style', 'script'):
            return

        attrs = node.get('attrs') or {}
        styles = parse_styles(attrs.get('style', ''))

        style_tokens = split_css_tokens(styles.get('border-style', ''))
        border_style = style_tokens[0].lower() if style_tokens else 'none'

        raw_border_width = parse_border_width(
            styles.get('border-width')
        )
        if raw_border_width is None:
            raw_border_width = 3

        if border_style in border_styles and border_style not in (
            'none', 'hidden'
        ):
            border_width = raw_border_width
        else:
            border_width = 0

        border_color = parse_border_color(
            styles.get('border-color', 'currentcolor')
        )

        padding = parse_len(styles.get('padding'))
        if padding is None or padding < 0:
            padding = 0

        margin = parse_len(styles.get('margin'))
        if margin is None:
            margin = 0

        width_spec = parse_len(styles.get('width'))
        height_spec = parse_len(styles.get('height'))
        box_sizing = (styles.get('box-sizing') or '').strip().lower()

        if width_spec is None:
            content_w = max(0, available_w)
        else:
            content_w = max(0, width_spec)
            if box_sizing == 'border-box':
                content_w = max(
                    0,
                    width_spec - padding * 2 - border_width * 2
                )

        if height_spec is None:
            content_h = max(0, available_h)
        else:
            content_h = max(0, height_spec)
            if box_sizing == 'border-box':
                content_h = max(
                    0,
                    height_spec - padding * 2 - border_width * 2
                )

        outer_x = x + margin
        outer_y = y + margin

        padding_box_x = outer_x + border_width
        padding_box_y = outer_y + border_width
        padding_box_w = content_w + padding * 2
        padding_box_h = content_h + padding * 2

        background = parse_bg(styles.get('background-color', ''))
        if background is not None:
            fill_rect(
                padding_box_x,
                padding_box_y,
                padding_box_w,
                padding_box_h,
                background
            )

        outer_w = padding_box_w + border_width * 2
        outer_h = padding_box_h + border_width * 2
        if border_width > 0 and border_color is not None:
            draw_border(
                outer_x,
                outer_y,
                outer_w,
                outer_h,
                border_width,
                border_color
            )

        content_x = padding_box_x + padding
        content_y = padding_box_y + padding

        for child in node.get('children') or []:
            if isinstance(child, dict):
                layout(child, content_x, content_y, content_w, content_h)

    body = None
    for child in doc.get('children') or []:
        if isinstance(child, dict) and (child.get('tag') or '').lower() == 'body':
            body = child
            break
    if body is None:
        body = doc

    layout(body, 0, 0, W, H)
    return canvas


def links(html, base):
    doc = tree.parse(html)
    res = []

    def walk(node):
        if not isinstance(node, dict):
            return
        if node.get('tag') == 'a':
            href = node.get('attrs', {}).get('href', '')
            if href:
                res.append(url.solve([href, base]))
        for child in node.get('children', []):
            walk(child)

    walk(doc)
    return res
