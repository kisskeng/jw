package com.jw.thaipop;

/** GLSL ES 2.0 sources. Positions are screen pixels with y pointing down; colours are premultiplied. */
final class Shaders {
    private Shaders() { }

    static final String QUAD_VS = "uniform vec2 uRes; attribute vec2 aPos; attribute vec2 aUv; varying vec2 vUv; varying vec2 vPx;"
            + "void main() { vUv = aUv; vPx = aPos;"
            + " gl_Position = vec4(aPos.x / uRes.x * 2.0 - 1.0, 1.0 - aPos.y / uRes.y * 2.0, 0.0, 1.0); }";

    /** Sky: gradient, a sun made of paper rings, and a crescent moon. uSun and uMoon are x, y, radius. */
    static final String SKY_FS = "precision highp float; varying vec2 vUv; varying vec2 vPx;"
            + "uniform vec3 uTop; uniform vec3 uLow; uniform vec3 uSun; uniform vec3 uMoon; uniform vec3 uSunColor; uniform float uDim;"
            + "float disc(vec2 c, float r) { return smoothstep(r + 1.5, r - 1.5, distance(vPx, c)); }"
            + "void main() { float y = clamp(vUv.y / 0.66, 0.0, 1.0); vec3 c = mix(uTop, uLow, y * y * (3.0 - 2.0 * y) * 0.6 + y * 0.4);"
            + " float g = distance(vPx, uSun.xy) / uSun.z;"
            + " c = mix(c, uSunColor, 0.32 * exp(-g * 0.42));"
            + " c = mix(c, uSunColor, 0.16 * disc(uSun.xy, uSun.z * 2.5)); c = mix(c, uSunColor, 0.22 * disc(uSun.xy, uSun.z * 1.7));"
            + " c = mix(c, mix(uSunColor, vec3(1.0), 0.35), disc(uSun.xy, uSun.z));"
            + " float m = distance(vPx, uMoon.xy) / uMoon.z; vec3 mc = vec3(1.0, 0.95, 0.80);"
            + " c = mix(c, mc, 0.22 * exp(-m * 0.7)); c = mix(c, mc, 0.07 * disc(uMoon.xy, uMoon.z * 2.2));"
            + " c = mix(c, mc, disc(uMoon.xy, uMoon.z) * (1.0 - disc(uMoon.xy + uMoon.z * vec2(0.46, -0.20), uMoon.z * 0.86)));"
            + " gl_FragColor = vec4(c * uDim, 1.0); }";

    /** A paper layer: light of the hour (uTint) and distance haze. */
    static final String PAPER_FS = "precision highp float; varying vec2 vUv; uniform sampler2D uTex;"
            + "uniform vec3 uTint; uniform vec3 uHaze; uniform float uFog; uniform float uAlpha;"
            + "void main() { vec4 t = texture2D(uTex, vUv); vec3 c = mix(t.rgb * uTint, uHaze * t.a, uFog);"
            + " gl_FragColor = vec4(c, t.a) * uAlpha; }";

    static final String BLOB_FS = "precision highp float; varying vec2 vUv; uniform float uAlpha;"
            + "void main() { float a = smoothstep(1.0, 0.15, length(vUv * 2.0 - 1.0)) * uAlpha; gl_FragColor = vec4(vec3(0.05, 0.08, 0.16) * a, a); }";

    static final String POINT_VS = "uniform vec2 uRes; attribute vec4 aPoint; attribute vec4 aColor;"
            + "varying vec4 vColor; varying float vKind; varying vec2 vRot; varying float vThin;"
            + "void main() { vColor = aColor; vKind = floor(aPoint.w); float r = fract(aPoint.w) * 6.28318;"
            + " vRot = vec2(cos(r), sin(r)); vThin = 0.35 + 0.65 * abs(cos(r * 2.0 + 0.6)); gl_PointSize = aPoint.z;"
            + " gl_Position = vec4(aPoint.x / uRes.x * 2.0 - 1.0, 1.0 - aPoint.y / uRes.y * 2.0, 0.0, 1.0); }";

    /** Kinds: 0 petal, 1 glow, 2 four-point star, 3 heart, 4 ring, 5 jasmine flower, 6 soft light. */
    static final String POINT_FS = "precision highp float; varying vec4 vColor; varying float vKind; varying vec2 vRot; varying float vThin;"
            + "void main() { vec2 p = gl_PointCoord * 2.0 - 1.0; float r = length(p); if (r > 1.0) discard;"
            + " vec2 q = vec2(p.x * vRot.x - p.y * vRot.y, p.x * vRot.y + p.y * vRot.x); float a; vec3 c = vColor.rgb;"
            + " if (vKind < 0.5) { float w = 0.52 * vThin * (1.0 - 0.45 * q.y); float e = length(vec2(q.x / w, q.y / 0.92));"
            + "  a = smoothstep(1.0, 0.86, e); c *= 0.86 + 0.14 * smoothstep(-0.2, 0.3, q.x / w); }"
            + " else if (vKind < 1.5) { float f = 1.0 - r; a = f * f * f * 0.8 + smoothstep(0.24, 0.06, r) * 0.6; }"
            + " else if (vKind < 2.5) { float f = 1.0 - r; a = min(1.0, f * f * 0.055 / (abs(q.x * q.y) + 0.012) + smoothstep(0.25, 0.0, r)); }"
            + " else if (vKind < 3.5) { vec2 h = vec2(p.x * 1.25, -p.y * 1.2 + 0.12); float k = h.x * h.x + h.y * h.y - 0.42;"
            + "  float v = k * k * k - h.x * h.x * h.y * h.y * h.y; a = smoothstep(0.012, -0.012, v); c += 0.12 * vColor.a * smoothstep(0.35, 0.0, distance(p, vec2(-0.3, -0.3))); }"
            + " else if (vKind < 4.5) { a = smoothstep(0.80, 0.90, r) * smoothstep(1.0, 0.92, r); }"
            + " else if (vKind < 5.5) { float t = atan(q.y, q.x); float e = 0.50 + 0.42 * abs(cos(t * 2.5)); a = smoothstep(e, e - 0.10, r);"
            + "  c = mix(c, vec3(1.0, 0.82, 0.34) * vColor.a, smoothstep(0.30, 0.16, r)); }"
            + " else { a = 1.0 - r; a = a * a * 0.8; }"
            + " gl_FragColor = vec4(c, vColor.a) * a; }";
}
