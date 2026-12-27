package com.jw.blockarena;

/** GLSL ES 2.0 sources. Colours are premultiplied where they are blended. */
final class Shaders {
    private Shaders() { }

    private static final String HEAD = "precision highp float;\n";
    /** Keeps strong light soft instead of clipping it, then dims for the night. */
    private static final String TONE = "uniform float uDim;"
            + "vec3 tone(vec3 c) { c = c * (1.0 + c * 0.16) / (1.0 + c * 0.75) * 1.16; return clamp(c, 0.0, 1.0) * uDim; }\n";

    static final String SKY_VS = "attribute vec2 aPos; varying vec2 vPos; void main() { vPos = aPos; gl_Position = vec4(aPos, 0.0, 1.0); }";
    static final String SKY_FS = HEAD + TONE + "varying vec2 vPos; uniform vec3 uT[14]; uniform vec3 uSun; uniform mat4 uEye; uniform vec3 uLens; uniform float uNight;"
            + "void main() { vec3 d = normalize((uEye * vec4(vPos.x * uLens.x, vPos.y * uLens.y, -1.0, 0.0)).xyz);"
            + " float h = clamp(d.y * 1.55 + 0.02, 0.0, 1.0); vec3 c = mix(uT[1], uT[0], sqrt(h) * 0.35 + h * 0.65);"
            + " float s = max(dot(d, normalize(vec3(uSun.x, uSun.y * 0.45, -abs(uSun.z) - 0.55))), 0.0);"
            + " c += uT[11] * (0.30 * pow(s, 10.0) + 0.22 * pow(s, 90.0)) * (1.0 - 0.6 * uNight);"
            + " gl_FragColor = vec4(c * uDim, 1.0); }";

    static final String ARENA_VS = "uniform mat4 uView; attribute vec3 aPos; attribute vec3 aNormal; attribute vec2 aUv; attribute vec2 aLocal; attribute vec2 aSize; attribute float aKind;"
            + "varying vec3 vPos; varying vec3 vNormal; varying vec2 vUv; varying vec2 vLocal; varying vec2 vSize; varying float vKind;"
            + "void main() { vPos = aPos; vNormal = aNormal; vUv = aUv; vLocal = aLocal; vSize = aSize; vKind = aKind; gl_Position = uView * vec4(aPos, 1.0); }";

    /**
     * Tiled blocks lit by the baked light. With WAVE, the new look (uN, uNew) spreads as a ring of radius uWave.
     * Kinds: 0 block, 1 accent, 3 floor, 4 and 5 glowing edges.
     */
    static String arena(boolean wave) {
        return HEAD + TONE + "varying vec3 vPos; varying vec3 vNormal; varying vec2 vUv; varying vec2 vLocal; varying vec2 vSize; varying float vKind;"
                + "uniform sampler2D uLight; uniform vec3 uT[14]; uniform vec3 uCam; uniform float uNight; uniform float uTime;"
                + (wave ? "uniform sampler2D uNew; uniform vec3 uN[14]; uniform float uWave;" : "")
                + "float hash(vec2 p) { return fract(sin(dot(p, vec2(12.99, 78.23))) * 437.58); }"
                + "vec3 look(vec3 t0, vec3 t1, vec3 block, vec3 accent, vec3 ink, vec3 fog, vec3 g0, vec3 g1, vec3 light, float dist, vec3 v) {"
                + " vec3 l = light * light * 3.0;"
                + " if (vKind > 3.5) { vec3 g = vKind < 4.5 ? g0 : g1; return mix(g * (1.25 + 0.15 * sin(uTime * 1.6 + vPos.x + vPos.z)), fog, 0.25 * smoothstep(14.0, 50.0, dist)); }"
                + " float big = vKind > 2.5 ? 2.0 : 1.0; vec2 q = vLocal / big; vec2 cell = floor(q); vec2 f = abs(fract(q) - 0.5); vec2 e = (0.5 - f) * big;"
                + " vec3 c = vKind > 0.5 && vKind < 1.5 ? accent : block;"
                + " c *= 0.965 + 0.06 * hash(cell + floor(vNormal.xz * 7.0));"
                + " float aa = 0.0016 * dist / max(0.25, abs(dot(v, vNormal))); float d = min(e.x, e.y);"
                + " float lines = (1.0 - smoothstep(0.012, 0.012 + aa, d)) * 0.42;"
                + " float far = max(e.x, e.y); float plus = (1.0 - smoothstep(0.024, 0.024 + aa, d)) * (1.0 - smoothstep(0.15, 0.15 + aa, far));"
                + " c = mix(c, ink, max(lines, plus * 0.78) * clamp(14.0 / dist, 0.15, 1.0));"
                + " vec2 b = min(vLocal, vSize - vLocal); float rim = 1.0 - smoothstep(0.02, 0.05 + aa, min(b.x, b.y)); if (vKind < 2.5) c += rim * 0.16;"
                + " c = c * l + ink * uNight * (lines * 0.30 + plus * 0.34) * clamp(10.0 / dist, 0.0, 1.0); float fres = pow(1.0 - max(dot(v, vNormal), 0.0), 4.0);"
                + " vec3 r = reflect(-v, vNormal); c += mix(t1, t0, clamp(r.y * 1.4, 0.0, 1.0)) * fres * (vKind > 2.5 ? 0.30 : 0.10) * min(1.0, dot(l, vec3(0.5)));"
                + " return mix(c, fog, 1.0 - exp(-max(0.0, dist - 9.0) * 0.017)); }"
                + "void main() { vec3 v = uCam - vPos; float dist = length(v); v /= dist; vec3 l = texture2D(uLight, vUv).rgb;"
                + (wave ? " float w = distance(vPos, vec3(0.0, 0.0, 1.0)) - uWave; vec3 c;"
                + " if (w < 0.0) c = look(uN[0], uN[1], uN[2], uN[3], uN[4], uN[5], uN[6], uN[7], texture2D(uNew, vUv).rgb, dist, v);"
                + " else c = look(uT[0], uT[1], uT[2], uT[3], uT[4], uT[5], uT[6], uT[7], l, dist, v);"
                + " c += uN[6] * (0.9 * exp(-abs(w) * 3.0) + 0.7 * smoothstep(0.10, 0.0, abs(w)));"
                : " vec3 c = look(uT[0], uT[1], uT[2], uT[3], uT[4], uT[5], uT[6], uT[7], l, dist, v);")
                + " gl_FragColor = vec4(tone(c), 1.0); }";
    }

    /** Crystals: flat facets, a three-colour ramp, and a studio reflected in them. uAlpha < 1 for reflections in the floor. */
    static final String CRYSTAL_VS = "uniform mat4 uView; uniform mat4 uModel; uniform float uGrow; attribute vec3 aPos; attribute vec3 aNormal; attribute vec2 aShade;"
            + "varying vec3 vPos; varying vec3 vNormal; varying vec2 vShade; varying float vHigh;"
            + "void main() { vec4 p = uModel * vec4(aPos + aNormal * uGrow, 1.0); vPos = p.xyz; vNormal = (uModel * vec4(aNormal, 0.0)).xyz; vShade = aShade; vHigh = p.y; gl_Position = uView * p; }";
    static final String CRYSTAL_FS = HEAD + TONE + "varying vec3 vPos; varying vec3 vNormal; varying vec2 vShade; varying float vHigh;"
            + "uniform vec3 uT[14]; uniform vec3 uCam; uniform vec3 uSun; uniform float uTime; uniform float uAlpha; uniform float uGrow; uniform float uFlash; uniform float uFar; uniform float uSpin;"
            + "void main() { if (uGrow > 0.0) { gl_FragColor = vec4(uT[8] * 0.35 * uDim, 1.0); return; }"
            + " vec3 v = uCam - vPos; float dist = length(v); v /= dist; vec3 n = normalize(vNormal); vec3 r = reflect(-v, n);"
            + " float light = max(dot(n, uSun), 0.0); float fres = pow(1.0 - max(dot(n, v), 0.0), 2.5);"
            + " float a = atan(r.x, r.z) + uSpin; float studio = 0.30 + 0.30 * r.y + 0.34 * smoothstep(0.25, 0.75, sin(a * 2.0 + r.y * 3.0)) + 0.50 * smoothstep(0.86, 0.95, dot(r, normalize(vec3(-0.45, 0.72, 0.55))));"
            + " float k = (0.06 + 0.46 * light + 0.66 * studio) * vShade.x + 0.14 * vShade.y;"
            + " vec3 c = mix(uT[8], uT[9], smoothstep(0.05, 0.62, k)); c = mix(c, uT[10], smoothstep(0.62, 1.10, k));"
            + " c += uT[9] * (0.18 + 0.08 * sin(uTime * 1.3 + vPos.x * 1.7)) * vShade.y + uT[10] * fres * 0.38;"
            + " float glint = pow(max(0.0, sin(dot(n, vec3(7.0, 11.0, 5.0)) * 3.0 + uTime * 0.9)), 40.0); c += uT[10] * glint * 0.55 + uT[10] * uFlash * (0.25 + 0.75 * vShade.y);"
            + " c = mix(c, uT[5], uFar * (1.0 - exp(-max(0.0, dist - 9.0) * 0.012)));"
            + " float al = uAlpha * (uAlpha < 1.0 ? clamp(1.0 - vHigh * 0.55 * -1.0, 0.0, 1.0) : 1.0); gl_FragColor = vec4(tone(c) * al, al); }";

    /** Cartoon figures: stepped light, rim light, an ink line (uGrow > 0) and a glowing face from the atlas. */
    static final String TOON_VS = "uniform mat4 uView; uniform mat4 uBone[6]; uniform float uGrow; attribute vec3 aPos; attribute vec3 aNormal; attribute vec3 aColour; attribute float aBone; attribute vec2 aUv;"
            + "varying vec3 vPos; varying vec3 vNormal; varying vec3 vColour; varying vec2 vUv;"
            + "void main() { mat4 m = uBone[int(aBone + 0.5)]; vec4 p = m * vec4(aPos + aNormal * (aUv.x < 0.0 ? uGrow : -uGrow), 1.0); vPos = p.xyz; vNormal = (m * vec4(aNormal, 0.0)).xyz;"
            + " vColour = aColour; vUv = aUv; gl_Position = uView * p; }";
    static final String TOON_FS = HEAD + TONE + "varying vec3 vPos; varying vec3 vNormal; varying vec3 vColour; varying vec2 vUv;"
            + "uniform sampler2D uFaces; uniform vec3 uT[14]; uniform vec3 uCam; uniform vec3 uSun; uniform float uGrow; uniform float uFace; uniform float uAlpha; uniform float uFlash;"
            + "void main() { if (uGrow > 0.0) { gl_FragColor = vec4((vColour * 0.10 + vec3(0.02, 0.015, 0.05)) * uDim, 1.0); return; }"
            + " vec3 n = normalize(vNormal); vec3 v = normalize(uCam - vPos); float l = dot(n, uSun);"
            + " float ramp = 0.45 * smoothstep(-0.06, 0.02, l) + 0.35 * smoothstep(0.38, 0.46, l); float rim = smoothstep(0.55, 0.75, 1.0 - max(dot(n, v), 0.0)) * smoothstep(-0.3, 0.5, n.y + 0.2);"
            + " vec3 c = vColour * (uT[12] * (0.92 + 0.26 * n.y) + uT[11] * ramp * 1.05) + uT[1] * rim * 0.30;"
            + " c += smoothstep(0.93, 0.95, dot(reflect(-uSun, n), v)) * uT[11] * 0.35;"
            + " if (vUv.x >= 0.0) { bool own = vUv.x > 1.5; vec4 f = texture2D(uFaces, vec2((own ? vUv.x : vUv.x + uFace) / 16.0, vUv.y));"
            + "  c = own ? mix(c, f.rgb / max(f.a, 0.01) * (uT[12] + uT[11] * 0.45), f.a) : vec3(0.05, 0.06, 0.12) * (1.0 - f.a) + f.rgb * 1.25; }"
            + " c += uFlash; float al = uAlpha * (uAlpha < 1.0 ? clamp(1.0 + vPos.y * 0.55, 0.0, 1.0) : 1.0); gl_FragColor = vec4(tone(c) * al, al); }";

    /** Light effects and pictures on quads. Modes: 0 picture, 1 beam, 2 ring, 3 glow, 4 shadow, 5 cloud, 6 slanting light. */
    static final String QUAD_VS = "uniform mat4 uView; attribute vec3 aPos; attribute vec3 aUv; attribute vec4 aColour; varying vec3 vUv; varying vec4 vColour;"
            + "void main() { vUv = aUv; vColour = aColour; gl_Position = uView * vec4(aPos, 1.0); }";
    static final String QUAD_FS = HEAD + "varying vec3 vUv; varying vec4 vColour; uniform sampler2D uArt; uniform float uDim;"
            + "void main() { float m = floor(vUv.z + 0.5); vec2 p = vUv.xy; vec4 c = vColour; float r = length(p);"
            + " if (m < 0.5 || (m > 4.5 && m < 5.5)) { c = texture2D(uArt, p) * vColour; }"
            + " else if (m < 1.5) { float x = abs(p.x); float ends = smoothstep(0.0, 0.10, p.y) * smoothstep(1.0, 0.94, p.y); c *= (0.55 * exp(-x * x * 7.0) + 0.9 * exp(-x * x * 60.0)) * ends * smoothstep(1.0, 0.7, x); }"
            + " else if (m < 2.5) { c *= smoothstep(0.62, 0.92, r) * smoothstep(1.0, 0.94, r); }"
            + " else if (m < 3.5) { float f = max(0.0, 1.0 - r); c *= f * f * 0.75 + 0.5 * f * f * f * f; }"
            + " else if (m < 4.5) { c *= smoothstep(1.0, 0.25, r); }"
            + " else { float x = 1.0 - abs(p.x); c *= x * x * smoothstep(0.0, 0.3, p.y) * smoothstep(1.0, 0.3, p.y); }"
            + " gl_FragColor = vec4(c.rgb * uDim, c.a); }";

    static final String POINT_VS = "uniform mat4 uView; uniform float uPixels; attribute vec4 aPoint; attribute float aKind; attribute vec4 aColour; varying vec4 vColour; varying float vKind; varying vec2 vRot;"
            + "void main() { vColour = aColour; vKind = floor(aKind); float r = fract(aKind) * 6.28318; vRot = vec2(cos(r), sin(r)); gl_Position = uView * vec4(aPoint.xyz, 1.0);"
            + " gl_PointSize = clamp(aPoint.w * uPixels / max(gl_Position.w, 0.05), 1.0, 220.0); }";
    /** Kinds: 0 glow, 1 four-point star, 2 block, 3 confetti, 4 shard. */
    static final String POINT_FS = HEAD + "varying vec4 vColour; varying float vKind; varying vec2 vRot; uniform float uDim;"
            + "void main() { vec2 p = gl_PointCoord * 2.0 - 1.0; float r = length(p); if (r > 1.0) discard; vec2 q = vec2(p.x * vRot.x - p.y * vRot.y, p.x * vRot.y + p.y * vRot.x); float a; vec3 c = vColour.rgb;"
            + " if (vKind < 0.5) { float f = 1.0 - r; a = f * f * f * 0.8 + smoothstep(0.24, 0.06, r) * 0.6; }"
            + " else if (vKind < 1.5) { float f = 1.0 - r; a = min(1.0, f * f * 0.055 / (abs(p.x * p.y) + 0.012) + smoothstep(0.25, 0.0, r)); }"
            + " else if (vKind < 2.5) { vec2 e = abs(q); float m = max(e.x, e.y); if (m > 0.66) discard; a = 1.0; c = m > 0.50 ? c * 0.16 : c * (0.82 + 0.35 * step(q.y, -0.12)); }"
            + " else if (vKind < 3.5) { vec2 e = abs(q); a = step(e.x, 0.62) * step(e.y, 0.34); c *= 0.8 + 0.4 * abs(vRot.x); }"
            + " else { vec2 e = abs(q); a = smoothstep(1.0, 0.86, e.x * 2.6 + e.y * 1.05); c *= 0.75 + 0.5 * step(0.0, q.x); }"
            + " gl_FragColor = vec4(c * uDim, vColour.a) * a; }";
}
