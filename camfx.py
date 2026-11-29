"""Animated / solid Neon Border for the facecam layer in FRAMEJOY_CLIPING."""
import re

BORDER_COLORS = {
    'cyan':   (0, 255, 255),
    'pink':   (255, 20, 147),
    'purple': (180, 0, 255),
    'green':  (0, 255, 120),
    'orange': (255, 140, 0),
    'white':  (255, 255, 255),
}

BORDER_KEYS = ('cam_border', 'cam_border_shape', 'cam_border_style', 'cam_border_color')
BORDER_DEFAULTS = {
    'cam_border': False,
    'cam_border_shape': 'square',  # 'square' | 'circle'
    'cam_border_style': 'glow',    # 'glow' (soft rotating) | 'solid'
    'cam_border_color': 'cyan',
}
HEX_COLOR = re.compile(r'^#[0-9a-fA-F]{6}$')


def _parse_color(color_value):
    val = str(color_value or 'cyan').strip()
    low = val.lower()
    if low in BORDER_COLORS:
        return BORDER_COLORS[low]
    if HEX_COLOR.match(val):
        return int(val[1:3], 16), int(val[3:5], 16), int(val[5:7], 16)
    raise ValueError(f'cam_border_color must be a hex colour (#RRGGBB) or one of: {", ".join(BORDER_COLORS)}.')


def border_settings(body):
    """Validate and return neon-border settings dict."""
    raw_enabled = body.get('cam_border', False)
    if isinstance(raw_enabled, bool):
        enabled = raw_enabled
    else:
        enabled = str(raw_enabled or '').strip().lower() in ('1', 'true', 'yes', 'on')

    shape = str(body.get('cam_border_shape') or 'square').strip().lower()
    if shape not in ('square', 'circle'):
        raise ValueError('cam_border_shape must be square or circle.')

    style = str(body.get('cam_border_style') or 'glow').strip().lower()
    if style not in ('glow', 'solid'):
        raise ValueError('cam_border_style must be glow or solid.')

    color = str(body.get('cam_border_color') or 'cyan').strip()
    _parse_color(color)

    return {
        'cam_border': enabled,
        'cam_border_shape': shape,
        'cam_border_style': style,
        'cam_border_color': color,
    }


def neon_border_filter(w, h, shape, style, color_name):
    """
    Return an ffmpeg ',format=rgba,geq=...' filtergraph string that draws a neon border
    around the facecam frame.
    - shape: 'square' or 'circle'
    - style: 'glow' (soft glow + rotating neon light round & round) or 'solid' (solid color)
    """
    r, g, b = _parse_color(color_name)
    thickness = max(6, min(w, h) // 32)
    border_w = int(thickness * 2.2) if style == 'glow' else thickness

    if shape == 'circle':
        dist_expr = "hypot(X-W/2,Y-H/2)"
        d_expr = f"(min(W,H)/2-{dist_expr})"
        in_border = f"gte({d_expr},0)*lte({d_expr},{border_w})"
        alpha_out = f"if(lte({dist_expr},min(W,H)/2),255,0)"
    else:
        d_expr = "min(min(X,W-1-X),min(Y,H-1-Y))"
        in_border = f"lte({d_expr},{border_w})"
        alpha_out = "255"

    if style == 'glow':
        falloff = f"(1-{d_expr}/{border_w})"
        rot = "pow(0.5+0.5*cos(atan2(Y-H/2,X-W/2)-3.5*T),4)"
        mix = f"({falloff}*(0.30+0.70*{rot}))"
        r_expr = f"if({in_border},lerp(r(X,Y),{r},{mix}),r(X,Y))"
        g_expr = f"if({in_border},lerp(g(X,Y),{g},{mix}),g(X,Y))"
        b_expr = f"if({in_border},lerp(b(X,Y),{b},{mix}),b(X,Y))"
    else:
        r_expr = f"if({in_border},{r},r(X,Y))"
        g_expr = f"if({in_border},{g},g(X,Y))"
        b_expr = f"if({in_border},{b},b(X,Y))"

    return f",format=rgba,geq=r='{r_expr}':g='{g_expr}':b='{b_expr}':a='{alpha_out}'"
