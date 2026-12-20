export const vertexShader = `
uniform float uTime;
uniform float uEnergy;
uniform float uMode;
uniform float uAmplitude;
uniform float uPixelRatio;

attribute float aSeed;
attribute float aSize;

varying float vAlpha;
varying float vDepth;
varying float vSeed;

void main() {
    vec3 p = position;

    float t = uTime;
    float energy = uEnergy + uAmplitude * 0.7;

    float wave = sin(
        p.y * 4.0 +
        p.x * 2.0 +
        t * 1.4 +
        aSeed * 6.283
    );

    float ripple = cos(
        length(p) * 5.0 -
        t * 2.0 +
        aSeed * 3.0
    );

    p *= 1.0 + wave * (0.025 + energy * 0.12);

    p.y += ripple * (0.025 + energy * 0.08);

    float twist =
        p.y * (0.12 + uMode * 0.15) +
        sin(t * 0.25) * 0.15;

    float c = cos(twist);
    float s = sin(twist);

    p.xz = mat2(c, -s, s, c) * p.xz;

    vec4 mv = modelViewMatrix * vec4(p, 1.0);

    gl_Position = projectionMatrix * mv;

    gl_PointSize = clamp(
        aSize * uPixelRatio * 5.0 /
        max(1.0, -mv.z),
        0.65,
        5.0
    );

    vDepth = clamp(
        (6.0 + mv.z) / 3.0,
        0.0,
        1.0
    );

    vAlpha = 0.22 + vDepth * 0.65;
    vSeed = aSeed;
}
`;

export const fragmentShader = `
varying float vAlpha;
varying float vDepth;
varying float vSeed;

void main() {
    vec2 uv = gl_PointCoord - vec2(0.5);
    float d = length(uv);

    if (d > 0.5) discard;

    float edge = 1.0 - smoothstep(
        0.08, 0.5, d
    );

    vec3 silver = vec3(0.83, 0.88, 0.96);
    vec3 glacial = vec3(0.38, 0.53, 0.78);

    vec3 color = mix(
        glacial,
        silver,
        clamp(vDepth + vSeed * 0.2, 0.0, 1.0)
    );

    gl_FragColor = vec4(
        color,
        edge * vAlpha
    );
}
`;
