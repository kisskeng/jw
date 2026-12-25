package com.jw.snowglobe;

/** GLSL ES 2.0 sources. All positions are screen pixels with y pointing down; colours are premultiplied. */
final class Shaders {
    private Shaders() { }

    static final String QUAD_VS = "uniform vec2 uRes; attribute vec2 aPos; attribute vec2 aUv; varying vec2 vUv;"
            + "void main() { vUv = aUv;"
            + " gl_Position = vec4(aPos.x / uRes.x * 2.0 - 1.0, 1.0 - aPos.y / uRes.y * 2.0, 0.0, 1.0); }";

    private static final String HEAD = "precision highp float; varying vec2 vUv; uniform float uTime;"
            + "uniform float uDim; uniform vec3 uTint; uniform vec3 uAurora; uniform sampler2D uTex;";

    /** Slow curtains of light; every frequency is a multiple of 0.01 so the clock can wrap at 200*pi. */
    private static final String AURORA = "float aurora(vec2 p) {"
            + " float w = p.x * 5.0 + sin(p.x * 3.0 - uTime * 0.17) * 1.4 + uTime * 0.12;"
            + " float a = 0.5 + 0.5 * sin(w); float b = 0.5 + 0.5 * sin(p.x * 11.0 - uTime * 0.21 + p.y * 3.0);"
            + " return a * a * (0.55 + 0.45 * b); }";

    static final String BACKGROUND_FS = HEAD + AURORA
            + "void main() { vec3 c = texture2D(uTex, vUv).rgb;"
            + " vec2 q = (vUv - vec2(0.5, 0.22)) / vec2(0.30, 0.24);"
            + " float sky = smoothstep(1.0, 0.0, dot(q, q));"
            + " c = c * uTint + uAurora * aurora(vUv) * sky * 0.8;"
            + " gl_FragColor = vec4(c * uDim, 1.0); }";

    /** uMask: r = children, g = sky, b = inside of the glass. The children keep their natural colour. */
    static final String GLOBE_FS = HEAD + AURORA + "uniform sampler2D uMask;"
            + "void main() { vec4 g = texture2D(uTex, vUv); vec3 m = texture2D(uMask, vUv).rgb;"
            + " float free = 1.0 - m.r;"
            + " vec3 c = g.rgb * mix(vec3(1.0), uTint, free);"
            + " c += uAurora * aurora(vUv + vec2(0.0, 0.3)) * m.g * free * 0.55;"
            + " float s = (vUv.x * 0.8 + vUv.y * 0.45) - (fract(uTime * 0.0159154943) * 5.0 - 1.0);"
            + " c += vec3(0.95, 0.97, 1.0) * exp(-s * s * 90.0) * 0.13 * m.b * free;"
            + " gl_FragColor = vec4(c * uDim, g.a); }";

    /** Soft dark ellipse that seats the globe on the snow. */
    static final String SHADOW_FS = HEAD
            + "void main() { vec2 q = vUv * 2.0 - 1.0; float a = smoothstep(1.0, 0.1, length(q));"
            + " gl_FragColor = vec4(uTint * a * 0.62, a * 0.62); }";

    static final String SPRITE_FS = HEAD
            + "void main() { float a = texture2D(uTex, vUv).a * uDim; gl_FragColor = vec4(uTint * a, a); }";

    static final String POINT_VS = "uniform vec2 uRes; attribute vec4 aPoint; attribute vec4 aColor;"
            + "varying vec4 vColor; varying float vKind; varying vec2 vRot; varying vec2 vAt; varying float vSize;"
            + "void main() { vColor = aColor; vKind = floor(aPoint.w); float r = fract(aPoint.w) * 6.28318;"
            + " vRot = vec2(cos(r), sin(r)); vAt = aPoint.xy; vSize = aPoint.z; gl_PointSize = aPoint.z;"
            + " gl_Position = vec4(aPoint.x / uRes.x * 2.0 - 1.0, 1.0 - aPoint.y / uRes.y * 2.0, 0.0, 1.0); }";

    /** Kinds: 0 snow, 1 glow, 2 four-point star, 3 snowflake, 4 ring. */
    static final String POINT_FS = "precision highp float;"
            + "varying vec4 vColor; varying float vKind; varying vec2 vRot; varying vec2 vAt; varying float vSize;"
            + "uniform float uClip; uniform sampler2D uMask; uniform vec3 uToU; uniform vec3 uToV;"
            + "void main() { vec2 p = gl_PointCoord * 2.0 - 1.0; float r = length(p); if (r > 1.0) discard;"
            + " vec2 q = vec2(p.x * vRot.x - p.y * vRot.y, p.x * vRot.y + p.y * vRot.x); float a;"
            + " if (vKind < 0.5) { a = smoothstep(1.0, 0.15, r); }"
            + " else if (vKind < 1.5) { float f = 1.0 - r; a = f * f * f * 0.8 + smoothstep(0.22, 0.05, r) * 0.5; }"
            + " else if (vKind < 2.5) { float f = 1.0 - r;"
            + "  a = min(1.0, f * f * 0.055 / (abs(q.x * q.y) + 0.012) + smoothstep(0.25, 0.0, r)); }"
            + " else if (vKind < 3.5) { float k = 1.0471976; float t = atan(q.y, q.x);"
            + "  t = abs(mod(t + k * 0.5, k) - k * 0.5); vec2 h = r * vec2(cos(t), sin(t));"
            + "  float w = 2.2 / vSize; float arm = smoothstep(0.045 + w, 0.045 - w, h.y);"
            + "  float d1 = abs((h.x - 0.40) - h.y * 0.8); float d2 = abs((h.x - 0.64) - h.y * 0.8);"
            + "  float twig = max(smoothstep(0.05 + w, 0.05 - w, d1) * step(h.y, 0.26),"
            + "   smoothstep(0.045 + w, 0.045 - w, d2) * step(h.y, 0.17));"
            + "  a = max(arm, twig) * smoothstep(1.0, 0.9, r); }"
            + " else { a = smoothstep(0.80, 0.90, r) * smoothstep(1.0, 0.92, r); }"
            + " if (uClip > 0.5) { vec3 at = vec3(vAt + p * vSize * 0.5, 1.0);"
            + "  vec3 m = texture2D(uMask, vec2(dot(uToU, at), dot(uToV, at))).rgb;"
            + "  a *= smoothstep(0.5, 1.0, m.b) * (1.0 - 0.8 * m.r); }"
            + " gl_FragColor = vColor * a; }";
}
