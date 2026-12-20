import * as THREE from 'three';

export function createIntelligenceGeometry(
    count = 18000
) {
    const positions = new Float32Array(count * 3);
    const seeds = new Float32Array(count);
    const sizes = new Float32Array(count);

    const golden = Math.PI * (3 - Math.sqrt(5));

    for (let i = 0; i < count; i++) {
        const u = i * golden;
        const v = i * 0.0174532925;

        const seed =
            Math.abs(Math.sin(i * 127.1) * 43758.5453) % 1;

        const major =
            1.25 +
            0.13 * Math.sin(u * 3.0);

        const minor =
            0.42 +
            0.13 * Math.sin(u * 2.0 + v);

        const radius =
            major + minor * Math.cos(v);

        const x = radius * Math.cos(u);
        const y = minor * Math.sin(v);
        const z = radius * Math.sin(u);

        const twist = u + v * 0.25;

        positions[i * 3] =
            x + Math.sin(twist) * seed * 0.09;

        positions[i * 3 + 1] =
            y +
            Math.sin(u * 2.0) * 0.22 +
            Math.cos(twist) * seed * 0.09;

        positions[i * 3 + 2] =
            z + Math.cos(twist) * seed * 0.09;

        seeds[i] = seed;
        sizes[i] = 0.55 + seed * 1.4;
    }

    const geometry = new THREE.BufferGeometry();

    geometry.setAttribute(
        'position',
        new THREE.BufferAttribute(positions, 3)
    );

    geometry.setAttribute(
        'aSeed',
        new THREE.BufferAttribute(seeds, 1)
    );

    geometry.setAttribute(
        'aSize',
        new THREE.BufferAttribute(sizes, 1)
    );

    geometry.computeBoundingSphere();

    return geometry;
}
