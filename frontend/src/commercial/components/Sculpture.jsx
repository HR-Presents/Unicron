import React, { useMemo, useRef } from 'react';
import * as THREE from 'three';
import { Canvas, useFrame } from '@react-three/fiber';
import { Environment, Lightformer } from '@react-three/drei';

function Intelligence({ mode = 'idle', amplitude = 0 }) {
  const group = useRef();
  const sculpture = useRef();
  const particles = useRef();

  const geometry = useMemo(() => {
    return new THREE.TorusKnotGeometry(
      1.05, 0.29, 320, 32, 2, 3
    );
  }, []);

  const dust = useMemo(() => {
    const positions = new Float32Array(3600 * 3);

    for (let i = 0; i < 3600; i++) {
      const a = i * 2.399963;
      const r = 1.65 + Math.random() * 0.8;
      const h = (Math.random() - 0.5) * 0.7;

      positions[i * 3] = Math.cos(a) * r;
      positions[i * 3 + 1] = h;
      positions[i * 3 + 2] = Math.sin(a) * r;
    }

    return positions;
  }, []);

  useFrame(({ clock }, delta) => {
    if (!group.current) return;

    const t = clock.elapsedTime;
    const speed = mode === 'thinking' ? 0.4 : 0.12;
    const reduced = window.matchMedia(
      '(prefers-reduced-motion: reduce)'
    ).matches;

    if (reduced) return;

    group.current.rotation.y += delta * speed;
    group.current.rotation.x =
      0.24 + Math.sin(t * 0.35) * 0.12;

    const scale = 1 + amplitude * 0.15;

    sculpture.current.scale.lerp(
      new THREE.Vector3(scale, scale, scale),
      0.08
    );

    particles.current.rotation.y -= delta * 0.08;
    particles.current.rotation.z =
      Math.sin(t * 0.2) * 0.12;
  });

  return (
    <group ref={group}>
      <mesh ref={sculpture} geometry={geometry}>
        <meshPhysicalMaterial
          color="#aab9d3"
          metalness={0.92}
          roughness={0.23}
          clearcoat={1}
          clearcoatRoughness={0.15}
          envMapIntensity={1.7}
        />
      </mesh>

      <points ref={particles}>
        <bufferGeometry>
          <bufferAttribute
            attach="attributes-position"
            args={[dust, 3]}
          />
        </bufferGeometry>
        <pointsMaterial
          color="#a9c4ef"
          size={0.009}
          transparent
          opacity={0.6}
          depthWrite={false}
          sizeAttenuation
        />
      </points>
    </group>
  );
}

export default function Sculpture(props) {
  return (
    <Canvas
      camera={{
        position: [0, 0.4, 6.8],
        fov: 40
      }}
      dpr={[1, 1.25]}
      gl={{
        alpha: true,
        antialias: true,
        powerPreference: 'default'
      }}
      fallback={<p>WebGL is unavailable.</p>}
    >
      <ambientLight intensity={0.35} />

      <directionalLight
        position={[3, 4, 5]}
        intensity={3}
        color="#e3edff"
      />

      <directionalLight
        position={[-4, -2, 2]}
        intensity={1.5}
        color="#6989c4"
      />

      <Environment resolution={128} frames={1}>
        <Lightformer
          position={[0, 4, 0]}
          rotation={[Math.PI / 2, 0, 0]}
          scale={[8, 3, 1]}
          intensity={4}
        />

        <Lightformer
          position={[-4, 0, 2]}
          rotation={[0, Math.PI / 2, 0]}
          scale={[2, 7, 1]}
          intensity={3}
          color="#b4caff"
        />

        <Lightformer
          position={[4, 1, -2]}
          scale={[2, 5, 1]}
          intensity={2}
        />
      </Environment>

      <Intelligence {...props} />
    </Canvas>
  );
}
