import React, {
    useEffect,
    useMemo,
    useRef,
    useState
} from 'react';

import * as THREE from 'three';

import {
    Canvas,
    useFrame,
    useThree
} from '@react-three/fiber';

import {
    createIntelligenceGeometry
} from '../engine/geometry.js';

import {
    vertexShader,
    fragmentShader
} from '../engine/shaders.js';

const PROFILES = {
    idle: {
        speed: 0.09,
        energy: 0.06,
        mode: 0
    },
    listening: {
        speed: 0.18,
        energy: 0.30,
        mode: 1
    },
    thinking: {
        speed: 0.40,
        energy: 0.55,
        mode: 2
    },
    speaking: {
        speed: 0.15,
        energy: 0.24,
        mode: 3
    }
};

function ParticleField({
    state,
    amplitude,
    reducedMotion
}) {
    const group = useRef(null);
    const material = useRef(null);

    const { gl } = useThree();

    const geometry = useMemo(
        () => createIntelligenceGeometry(18000),
        []
    );

    const uniforms = useMemo(() => ({
        uTime: { value: 0 },
        uEnergy: { value: 0.06 },
        uMode: { value: 0 },
        uAmplitude: { value: 0 },
        uPixelRatio: { value: 1 }
    }), []);

    useEffect(() => {
        return () => geometry.dispose();
    }, [geometry]);

    useFrame((_, delta) => {
        if (!group.current || !material.current) return;

        const dt = Math.min(delta, 0.05);

        const profile =
            PROFILES[state] || PROFILES.idle;

        const u = material.current.uniforms;

        if (!reducedMotion) {
            u.uTime.value += dt;
            group.current.rotation.y +=
                dt * profile.speed;

            group.current.rotation.z =
                -0.18 +
                Math.sin(u.uTime.value * 0.16) * 0.07;
        }

        u.uEnergy.value = THREE.MathUtils.damp(
            u.uEnergy.value,
            profile.energy,
            3,
            dt
        );

        u.uMode.value = THREE.MathUtils.damp(
            u.uMode.value,
            profile.mode,
            2,
            dt
        );

        u.uAmplitude.value = THREE.MathUtils.damp(
            u.uAmplitude.value,
            Math.max(0, Math.min(amplitude || 0, 1)),
            8,
            dt
        );

        u.uPixelRatio.value = gl.getPixelRatio();
    });

    return (
        <group
            ref={group}
            rotation={[0.58, 0, -0.18]}
        >
            <points
                geometry={geometry}
                frustumCulled={false}
            >
                <shaderMaterial
                    ref={material}
                    uniforms={uniforms}
                    vertexShader={vertexShader}
                    fragmentShader={fragmentShader}
                    transparent
                    depthWrite={false}
                    blending={THREE.AdditiveBlending}
                    toneMapped={false}
                />
            </points>
        </group>
    );
}

class RenderBoundary extends React.Component {
    state = { failed: false };

    static getDerivedStateFromError() {
        return { failed: true };
    }

    render() {
        if (this.state.failed) {
            return (
                <div className="render-notice">
                    3D visualization unavailable.
                    Intelligence remains operational.
                </div>
            );
        }

        return this.props.children;
    }
}

export default function IntelligenceCore({
    state = 'idle',
    amplitude = 0
}) {
    const [reducedMotion, setReducedMotion] =
        useState(() =>
            window.matchMedia(
                '(prefers-reduced-motion: reduce)'
            ).matches
        );

    useEffect(() => {
        const media = window.matchMedia(
            '(prefers-reduced-motion: reduce)'
        );

        const update = event =>
            setReducedMotion(event.matches);

        media.addEventListener('change', update);

        return () =>
            media.removeEventListener('change', update);
    }, []);

    return (
        <div
            className="intelligence-core core-3d"
            data-state={state}
        >
            <RenderBoundary>
                <Canvas
                    camera={{
                        position: [0, 0, 5.5],
                        fov: 43,
                        near: 0.1,
                        far: 30
                    }}
                    dpr={[1, 1.25]}
                    gl={{
                        alpha: true,
                        antialias: false,
                        powerPreference: 'default',
                        stencil: false
                    }}
                    fallback={
                        <div className="render-notice">
                            WebGL unavailable
                        </div>
                    }
                >
                    <ParticleField
                        state={state}
                        amplitude={amplitude}
                        reducedMotion={reducedMotion}
                    />
                </Canvas>
            </RenderBoundary>

            <div className="core-wordmark">
                UNICRON
            </div>
        </div>
    );
}
