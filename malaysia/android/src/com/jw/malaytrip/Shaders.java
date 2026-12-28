package com.jw.malaytrip;

/** GLSL ES 2.0 sources. Positions are screen pixels with y pointing down; colours are premultiplied. */
final class Shaders {
    private Shaders() { }

    static final String QUAD_VS = "uniform vec2 uRes; attribute vec2 aPos; attribute vec2 aUv; varying vec2 vUv; varying vec2 vPx;"
            + "void main() { vUv = aUv; vPx = aPos;"
            + " gl_Position = vec4(aPos.x / uRes.x * 2.0 - 1.0, 1.0 - aPos.y / uRes.y * 2.0, 0.0, 1.0); }";

    /** Sky: gradient, soft sun, moon, and a rainbow by day. uSun and uMoon are x, y, radius. */
    static final String SKY_FS = "precision highp float; varying vec2 vUv; varying vec2 vPx;"
            + "uniform vec2 uRes; uniform vec3 uTop; uniform vec3 uLow; uniform vec3 uSun; uniform vec3 uMoon; uniform vec3 uSunColor; uniform float uRainbow;"
            + "vec3 hue(float t) { return clamp(vec3(1.5 - abs(4.0 * t - 3.6), 1.5 - abs(4.0 * t - 2.1), 1.5 - abs(4.0 * t - 0.8)), 0.0, 1.0); }"
            + "void main() { float y = clamp(vUv.y / 0.72, 0.0, 1.0); vec3 c = mix(uTop, uLow, y * y * (3.0 - 2.0 * y) * 0.55 + y * 0.45);"
            + " float g = distance(vPx, uSun.xy) / uSun.z; c = mix(c, uSunColor, 0.62 * exp(-g * 0.42)); c = mix(c, vec3(1.0, 0.98, 0.90), smoothstep(1.03, 0.94, g));"
            + " float m = distance(vPx, uMoon.xy) / uMoon.z; vec3 mc = vec3(1.0, 0.96, 0.86); c = mix(c, mc, 0.30 * exp(-m * 0.55));"
            + " c = mix(c, mc * (0.93 + 0.07 * sin(vPx.x * 0.11) * sin(vPx.y * 0.09)), smoothstep(1.03, 0.95, m));"
            + " if (uRainbow > 0.01) { float k = min(uRes.x, uRes.y); float t = (distance(vPx, vec2(uRes.x * 0.5, uRes.y * 0.5 + k * 0.52)) / k - 0.84) / 0.085;"
            + "  if (t > 0.0 && t < 1.0) c = mix(c, hue(t), uRainbow * smoothstep(0.0, 0.2, t) * smoothstep(1.0, 0.8, t)); }"
            + " gl_FragColor = vec4(c, 1.0); }";

    /** A picture: light of the hour (uTint), distance haze, a soft left edge where two places meet, or light: uAdd 1 only adds, uLamp covers what it lights. */
    static final String PICTURE_FS = "precision highp float; varying vec2 vUv; uniform sampler2D uTex; uniform vec3 uTint; uniform vec3 uHaze;"
            + "uniform float uFog; uniform float uAlpha; uniform float uAdd; uniform float uLamp; uniform float uSoft;"
            + "void main() { vec4 t = texture2D(uTex, vUv); vec3 c = mix(t.rgb * uTint, uHaze * t.a, uFog);"
            + " float edge = uSoft > 0.0 ? smoothstep(0.0, 1.0, vUv.x / max(uSoft, 0.001)) : 1.0;"
            + " float a = mix(t.a * (1.0 - uAdd), min(1.0, max(c.r, max(c.g, c.b)) * 0.92), uLamp);"
            + " gl_FragColor = vec4(c, a) * uAlpha * edge; }";

    /** aPoint: x, y, size, kind + turn. Kinds: 0 soft dot, 1 hibiscus, 2 sparkle, 3 heart, 4 puff, 5 note, 6 petal. */
    static final String POINT_VS = "uniform vec2 uRes; attribute vec4 aPoint; attribute vec4 aColor; varying vec4 vColor; varying vec2 vRot; varying vec3 vCell;"
            + "void main() { vColor = aColor; float k = floor(aPoint.w); float r = fract(aPoint.w) * 6.28318; vRot = vec2(cos(r), sin(r));"
            + " vCell = k < 0.5 ? vec3(720.0, 170.0, 60.0) : k < 1.5 ? vec3(460.0, 170.0, 60.0) : k < 2.5 ? vec3(590.0, 170.0, 60.0)"
            + "  : k < 3.5 ? vec3(330.0, 170.0, 60.0) : k < 4.5 ? vec3(850.0, 175.0, 70.0) : k < 5.5 ? vec3(330.0, 310.0, 66.0) : vec3(460.0, 310.0, 60.0);"
            + " gl_PointSize = aPoint.z; gl_Position = vec4(aPoint.x / uRes.x * 2.0 - 1.0, 1.0 - aPoint.y / uRes.y * 2.0, 0.0, 1.0); }";

    static final String POINT_FS = "precision highp float; varying vec4 vColor; varying vec2 vRot; varying vec3 vCell; uniform sampler2D uTex;"
            + "void main() { vec2 p = gl_PointCoord * 2.0 - 1.0; vec2 q = vec2(p.x * vRot.x - p.y * vRot.y, p.x * vRot.y + p.y * vRot.x);"
            + " if (max(abs(q.x), abs(q.y)) > 1.0) discard;"
            + " gl_FragColor = texture2D(uTex, (vCell.xy + q * vCell.z) / vec2(1024.0, 512.0)) * vColor; }";
}
