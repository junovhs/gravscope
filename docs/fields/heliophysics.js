/**
 * Heliophysics 3D Module for Gravscope:
 *  1. Earth's Shue et al. (1998) teardrop magnetopause & bow shock driven by
 *     real NOAA SWPC L1 solar wind (space_weather.json), plus deflecting solar wind streams.
 *  2. Inner Heliosphere bridge (6-180 R_sun) with real Dec 2026 NASA PUNCH polarized
 *     corona mosaic (punch_heliosphere.webp), SOHO LASCO C3 outer corona, Parker spiral
 *     IMF field lines, and propagating CME plasma wave.
 *  3. Magnetic Sun with real NASA SDO AIA 171 A, AIA 304 A, and HMI magnetogram channels
 *     plus 3D coronal magnetic loops.
 *
 * Coordinate convention:
 *   Earth at origin (0, 0, 0), radius = 1.0 (= 1 R_E)
 *   Sunward axis = +X; Sun placed at (SUN_X, 0, 0) with radius SUN_RADIUS
 */
import * as THREE from './vendor/three.module.min.js';

export const SUN_X = 115.0;
export const SUN_RADIUS = 9.5;

/**
 * Shue et al. (1998) magnetopause radius r(theta) in Earth radii,
 * where theta = 0 is subsolar (+X) and theta = PI is antisolar magnetotail (-X).
 */
function shueRadius(theta, r0, alpha) {
  const denom = Math.max(0.06, 1.0 + Math.cos(theta));
  return r0 * Math.pow(2.0 / denom, alpha);
}

/**
 * Build an axially-symmetric 3D teardrop shell (magnetopause or bow shock)
 * oriented with subsolar nose at +X and tail stretching toward -X.
 */
function buildTeardropShell(r0, alpha, maxTailX, segTheta, segPhi, colorA, colorB, opacity) {
  const positions = [];
  const uvs = [];
  const indices = [];

  for (let i = 0; i <= segTheta; i++) {
    // theta from 0 (subsolar nose) to 0.94*PI (open magnetotail)
    const u = i / segTheta;
    const theta = u * Math.PI * 0.91;
    let r = shueRadius(theta, r0, alpha);
    let x = r * Math.cos(theta);
    let rho = r * Math.sin(theta);

    // Clamp tail length smoothly for clean visual termination
    if (x < -maxTailX) {
      x = -maxTailX;
    }
    rho = Math.min(rho, r0 * 2.35);

    for (let j = 0; j <= segPhi; j++) {
      const v = j / segPhi;
      const phi = v * Math.PI * 2.0;
      positions.push(x, rho * Math.sin(phi), rho * Math.cos(phi));
      uvs.push(u, v);
    }
  }

  const stride = segPhi + 1;
  for (let i = 0; i < segTheta; i++) {
    for (let j = 0; j < segPhi; j++) {
      const a = i * stride + j;
      const b = (i + 1) * stride + j;
      const c = (i + 1) * stride + (j + 1);
      const d = i * stride + (j + 1);
      indices.push(a, b, d, b, c, d);
    }
  }

  const geom = new THREE.BufferGeometry();
  geom.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geom.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  geom.setIndex(indices);
  geom.computeVertexNormals();

  const mat = new THREE.ShaderMaterial({
    uniforms: {
      uColorA: { value: new THREE.Color(...colorA) },
      uColorB: { value: new THREE.Color(...colorB) },
      uOpacity: { value: opacity },
      uTime: { value: 0 },
      uVis: { value: 0 },
    },
    vertexShader: /* glsl */ `
      varying vec2 vUv;
      varying vec3 vNormalWorld;
      varying vec3 vPosWorld;
      void main() {
        vUv = uv;
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vPosWorld = wp.xyz;
        vNormalWorld = normalize(mat3(modelMatrix) * normal);
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform vec3 uColorA;
      uniform vec3 uColorB;
      uniform float uOpacity;
      uniform float uTime;
      uniform float uVis;
      varying vec2 vUv;
      varying vec3 vNormalWorld;
      varying vec3 vPosWorld;
      void main() {
        if (uVis < 0.005) discard;
        vec3 N = normalize(vNormalWorld);
        vec3 V = normalize(cameraPosition - vPosWorld);
        float fresnel = pow(1.0 - abs(dot(N, V)), 2.2);
        // Traveling magnetosheath plasma ripple from subsolar nose -> tail
        float ripple = 0.84 + 0.16 * sin(vUv.x * 26.0 - uTime * 2.4);
        // Fade cleanly at the far end of the magnetotail
        float tailFade = 1.0 - smoothstep(0.68, 1.0, vUv.x);
        // Nose compression highlight
        float noseBoost = 1.0 + 0.65 * (1.0 - smoothstep(0.0, 0.28, vUv.x));
        vec3 col = mix(uColorA, uColorB, smoothstep(0.05, 0.75, vUv.x)) * ripple * noseBoost;
        float alpha = (0.12 + 0.88 * fresnel) * tailFade * uOpacity * uVis;
        gl_FragColor = vec4(col, alpha);
      }
    `,
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    side: THREE.DoubleSide,
  });

  const mesh = new THREE.Mesh(geom, mat);
  mesh.userData.material = mat;
  return mesh;
}

/**
 * Build stretched magnetotail & compressed dayside dipole field lines
 * so the magnetosphere visually reads as a living magnetic cavity.
 */
function buildMagnetotailLines(r0) {
  const positions = [];
  const colors = [];

  // Compressed dayside + stretched nightside teardrop loops in 8 meridian planes
  const planes = 10;
  for (let p = 0; p < planes; p++) {
    const phi = (p / planes) * Math.PI * 2.0;
    const cosP = Math.cos(phi);
    const sinP = Math.sin(phi);

    // Three nested tail lobes per meridian
    const lobeScales = [0.62, 0.85, 1.12];
    for (const sc of lobeScales) {
      const steps = 44;
      const pts = [];
      for (let i = 0; i <= steps; i++) {
        const t = i / steps; // 0 = north pole -> 1 = south pole
        const angle = (t - 0.5) * Math.PI; // -PI/2 .. +PI/2
        const cosA = Math.cos(angle);
        const sinA = Math.sin(angle);
        // Stretch strongly toward -X (magnetotail), compress on +X (dayside)
        const baseL = r0 * 0.72 * sc;
        const x = cosP > 0
          ? Math.min(r0 * 0.88, baseL * Math.pow(cosA, 2.0) * cosP * 0.72)
          : baseL * Math.pow(cosA, 1.35) * cosP * 2.65;
        const y = baseL * Math.pow(cosA, 1.6) * sinA * (cosP < 0 ? 1.15 : 0.78);
        const z = baseL * Math.pow(cosA, 1.8) * sinP * (cosP < 0 ? 1.05 : 0.75);
        pts.push([x, y, z]);
      }
      for (let i = 0; i < pts.length - 1; i++) {
        const a = pts[i], b = pts[i + 1];
        positions.push(a[0], a[1], a[2], b[0], b[1], b[2]);
        const isTail = cosP < 0;
        const dim = sc > 1.0 ? 0.36 : 0.58;
        const c = isTail ? [0.34 * dim, 0.56 * dim, 0.98 * dim] : [0.42 * dim, 0.82 * dim, 1.0 * dim];
        colors.push(c[0], c[1], c[2], c[0], c[1], c[2]);
      }
    }
  }

  const geom = new THREE.BufferGeometry();
  geom.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geom.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  const mat = new THREE.LineBasicMaterial({
    vertexColors: true,
    transparent: true,
    opacity: 0.0,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });
  const lines = new THREE.LineSegments(geom, mat);
  lines.userData.material = mat;
  return lines;
}

/**
 * Animated solar wind plasma stream flowing from +X (Sun) toward -X (past Earth),
 * smoothly deflecting around the Shue-98 bow shock!
 */
class SolarWindStream {
  constructor(r0, windSpeedKms) {
    this.bowR0 = r0 * 1.28;
    this.speedFactor = Math.max(0.6, Math.min(2.2, (windSpeedKms || 450) / 450));
    this.count = 680;
    this.positions = new Float32Array(this.count * 2 * 3);
    this.colors = new Float32Array(this.count * 2 * 3);
    this.particles = [];

    for (let i = 0; i < this.count; i++) {
      this.particles.push(this._spawn(true));
    }

    const geom = new THREE.BufferGeometry();
    geom.setAttribute('position', new THREE.BufferAttribute(this.positions, 3));
    geom.setAttribute('color', new THREE.BufferAttribute(this.colors, 3));
    this.material = new THREE.LineBasicMaterial({
      vertexColors: true,
      transparent: true,
      opacity: 0.0,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    });
    this.mesh = new THREE.LineSegments(geom, this.material);
    this.mesh.frustumCulled = false;
  }

  _spawn(randomX = false) {
    const rad = Math.pow(Math.random(), 0.55) * 34.0;
    const ang = Math.random() * Math.PI * 2.0;
    return {
      x: randomX ? -55 + Math.random() * 145 : 62 + Math.random() * 28,
      y: rad * Math.sin(ang),
      z: rad * Math.cos(ang),
      vx: -(18 + Math.random() * 10) * this.speedFactor,
      vy: 0,
      vz: 0,
    };
  }

  update(dt, visibility) {
    this.material.opacity = visibility * 0.72;
    if (visibility < 0.01) return;

    const pos = this.positions;
    const col = this.colors;
    const bowR = this.bowR0;

    for (let i = 0; i < this.count; i++) {
      const p = this.particles[i];
      const prevX = p.x, prevY = p.y, prevZ = p.z;

      // Parabolic bow shock standoff boundary: x_bow(rho) = bowR - rho^2 / (3.4 * bowR)
      const rho = Math.hypot(p.y, p.z);
      const xBow = bowR - (rho * rho) / (3.2 * bowR);
      let shockHeat = 0.0;

      if (p.x < xBow + 4.0 && p.x > -48.0) {
        const distInside = (xBow + 3.0) - p.x;
        if (distInside > 0 && rho < bowR * 2.2) {
          const push = Math.min(26.0, distInside * 2.6) / Math.max(rho, 1.5);
          p.vy += (p.y * push - p.vy * 1.4) * dt;
          p.vz += (p.z * push - p.vz * 1.4) * dt;
          shockHeat = Math.min(1.0, distInside / 12.0);
        }
      } else {
        p.vy *= 0.96;
        p.vz *= 0.96;
      }

      p.x += p.vx * dt;
      p.y += p.vy * dt;
      p.z += p.vz * dt;

      if (p.x < -58.0) {
        this.particles[i] = this._spawn(false);
        continue;
      }

      const vi = i * 6;
      // Elongated streak along velocity
      const dx = (p.x - prevX) * 2.8;
      const dy = (p.y - prevY) * 2.8;
      const dz = (p.z - prevZ) * 2.8;

      pos[vi] = p.x;
      pos[vi + 1] = p.y;
      pos[vi + 2] = p.z;
      pos[vi + 3] = p.x - dx;
      pos[vi + 4] = p.y - dy;
      pos[vi + 5] = p.z - dz;

      // Golden-amber solar wind heating to pale cyan-white as it compresses at the bow shock
      const r = 0.98 - shockHeat * 0.25;
      const g = 0.72 + shockHeat * 0.24;
      const b = 0.34 + shockHeat * 0.66;
      col[vi] = r;
      col[vi + 1] = g;
      col[vi + 2] = b;
      col[vi + 3] = r * 0.12;
      col[vi + 4] = g * 0.12;
      col[vi + 5] = b * 0.12;
    }

    this.mesh.geometry.attributes.position.needsUpdate = true;
    this.mesh.geometry.attributes.color.needsUpdate = true;
  }
}

/**
 * Build Parker Spiral interplanetary magnetic field lines & propagating CME wave
 * spanning the inner heliosphere from the Sun (SUN_X, 0, 0) out past Earth (0, 0, 0).
 */
function buildHeliosphereBridge(punchTex, lascoTex) {
  const group = new THREE.Group();
  group.position.set(SUN_X, 0, 0);

  // 1. Real NASA PUNCH Polarized Corona & Inner Heliosphere radial plane
  const punchMat = new THREE.ShaderMaterial({
    uniforms: {
      uMap: { value: punchTex },
      uOpacity: { value: 0.0 },
    },
    vertexShader: /* glsl */ `
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: /* glsl */ `
      uniform sampler2D uMap;
      uniform float uOpacity;
      varying vec2 vUv;
      void main() {
        if (uOpacity < 0.005) discard;
        vec2 c = vUv - 0.5;
        float r = length(c) * 2.0;
        if (r > 1.0) discard;
        vec3 col = texture2D(uMap, vUv).rgb;
        float lum = dot(col, vec3(0.299, 0.587, 0.114));
        // Smooth radial feather at inner solar edge and outer boundary
        float edge = smoothstep(1.0, 0.52, r) * smoothstep(0.06, 0.18, r);
        gl_FragColor = vec4(col * 1.15, edge * smoothstep(0.05, 0.55, lum) * uOpacity);
      }
    `,
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    side: THREE.DoubleSide,
  });
  const punchPlane = new THREE.Mesh(new THREE.PlaneGeometry(175, 175), punchMat);
  punchPlane.rotation.x = -Math.PI * 0.42; // Tilted slightly into ecliptic plane
  group.add(punchPlane);

  // 2. Real ESA/NASA SOHO LASCO C3 outer corona halo around the Sun (billboard-like ecliptic/facing)
  const lascoMat = new THREE.ShaderMaterial({
    uniforms: {
      uMap: { value: lascoTex },
      uOpacity: { value: 0.0 },
    },
    vertexShader: /* glsl */ `
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: /* glsl */ `
      uniform sampler2D uMap;
      uniform float uOpacity;
      varying vec2 vUv;
      void main() {
        if (uOpacity < 0.005) discard;
        vec2 c = vUv - 0.5;
        float r = length(c) * 2.0;
        if (r > 1.0 || r < 0.16) discard;
        vec3 col = texture2D(uMap, vUv).rgb;
        // Convert LASCO blue coronagraph into subtle pearlescent gold-ice streamers
        float lum = max(col.b, dot(col, vec3(0.3, 0.5, 0.2)));
        float feather = smoothstep(1.0, 0.42, r) * smoothstep(0.16, 0.28, r);
        vec3 tinted = mix(vec3(0.35, 0.58, 0.92), vec3(1.0, 0.86, 0.62), smoothstep(0.3, 0.85, lum));
        gl_FragColor = vec4(tinted * lum * 1.2, feather * smoothstep(0.12, 0.6, lum) * uOpacity);
      }
    `,
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    side: THREE.DoubleSide,
  });
  const lascoPlane = new THREE.Mesh(new THREE.PlaneGeometry(62, 62), lascoMat);
  group.add(lascoPlane);

  // 3. Parker Spiral Interplanetary Magnetic Field (IMF) lines in the ecliptic plane
  const spiralPositions = [];
  const spiralColors = [];
  const arms = 12;
  const maxR = SUN_X * 1.15;
  for (let a = 0; a < arms; a++) {
    const phi0 = (a / arms) * Math.PI * 2.0;
    const isAway = a % 2 === 0;
    const steps = 70;
    for (let i = 0; i < steps; i++) {
      const t0 = i / steps;
      const t1 = (i + 1) / steps;
      const r0 = SUN_RADIUS * 1.15 + t0 * (maxR - SUN_RADIUS * 1.15);
      const r1 = SUN_RADIUS * 1.15 + t1 * (maxR - SUN_RADIUS * 1.15);
      // Parker spiral angle ~45 deg at 1 AU (r = SUN_X)
      const ang0 = phi0 - (r0 / SUN_X) * 0.95;
      const ang1 = phi0 - (r1 / SUN_X) * 0.95;
      const y0 = Math.sin(phi0 * 2.0) * r0 * 0.045;
      const y1 = Math.sin(phi0 * 2.0) * r1 * 0.045;

      spiralPositions.push(
        r0 * Math.cos(ang0), y0, r0 * Math.sin(ang0),
        r1 * Math.cos(ang1), y1, r1 * Math.sin(ang1)
      );
      const fade0 = Math.sin(t0 * Math.PI) * 0.72;
      const fade1 = Math.sin(t1 * Math.PI) * 0.72;
      const c = isAway ? [0.98, 0.74, 0.36] : [0.42, 0.76, 0.98];
      spiralColors.push(
        c[0] * fade0, c[1] * fade0, c[2] * fade0,
        c[0] * fade1, c[1] * fade1, c[2] * fade1
      );
    }
  }
  const spGeom = new THREE.BufferGeometry();
  spGeom.setAttribute('position', new THREE.Float32BufferAttribute(spiralPositions, 3));
  spGeom.setAttribute('color', new THREE.Float32BufferAttribute(spiralColors, 3));
  const spMat = new THREE.LineBasicMaterial({
    vertexColors: true,
    transparent: true,
    opacity: 0.0,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });
  const spiralLines = new THREE.LineSegments(spGeom, spMat);
  group.add(spiralLines);

  // 4. Propagating Earth-directed CME plasma front arc sweeping from Sun -> Earth
  const cmeGeom = new THREE.SphereGeometry(1.0, 36, 24, Math.PI * 0.72, Math.PI * 0.56, Math.PI * 0.28, Math.PI * 0.44);
  const cmeMat = new THREE.ShaderMaterial({
    uniforms: {
      uOpacity: { value: 0.0 },
      uProgress: { value: 0.0 },
    },
    vertexShader: /* glsl */ `
      varying vec2 vUv;
      varying vec3 vNormal;
      void main() {
        vUv = uv;
        vNormal = normalize(normalMatrix * normal);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uOpacity;
      uniform float uProgress;
      varying vec2 vUv;
      varying vec3 vNormal;
      void main() {
        if (uOpacity < 0.005) discard;
        float edgeU = sin(vUv.x * 3.14159);
        float edgeV = sin(vUv.y * 3.14159);
        float mask = pow(edgeU * edgeV, 1.4);
        float fade = sin(uProgress * 3.14159);
        vec3 col = mix(vec3(1.0, 0.62, 0.22), vec3(0.95, 0.88, 0.68), mask);
        gl_FragColor = vec4(col, mask * fade * uOpacity * 0.52);
      }
    `,
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    side: THREE.DoubleSide,
  });
  const cmeArc = new THREE.Mesh(cmeGeom, cmeMat);
  group.add(cmeArc);

  // 5. Explicit 1 AU Sun-Earth connection guide line (delicate dotted/faint gold hairline)
  const guidePts = [];
  for (let i = 0; i <= 48; i++) {
    const t = i / 48;
    guidePts.push(-t * SUN_X, -Math.sin(t * Math.PI) * 1.8, 0);
  }
  const gGeom = new THREE.BufferGeometry();
  gGeom.setAttribute('position', new THREE.Float32BufferAttribute(guidePts, 3));
  const gMat = new THREE.LineBasicMaterial({
    color: 0xf2c879,
    transparent: true,
    opacity: 0.0,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });
  const guideLine = new THREE.Line(gGeom, gMat);
  group.add(guideLine);

  return { group, punchMat, lascoMat, lascoPlane, spMat, spiralLines, cmeArc, cmeMat, gMat };
}

/**
 * Build the 3D Magnetic Sun at (SUN_X, 0, 0) using real NASA SDO AIA 171 A,
 * AIA 304 A, and HMI photospheric magnetogram full-disk imagery + coronal loops.
 */
function buildMagneticSun(aia171Tex, aia304Tex, hmiMagTex) {
  const group = new THREE.Group();
  group.position.set(SUN_X, 0, 0);

  // SDO full-disk images are solar-disk orthographic projections (disk radius ~0.415 of image width).
  // We map the sphere's view-aligned / hemisphere normal smoothly into the real SDO full-disk texture!
  const sunMat = new THREE.ShaderMaterial({
    uniforms: {
      uTex171: { value: aia171Tex },
      uTex304: { value: aia304Tex },
      uTexHmi: { value: hmiMagTex },
      uChannel: { value: 0 }, // 0 = AIA 171, 1 = AIA 304, 2 = HMI Mag
      uTime: { value: 0 },
      uSunVis: { value: 0 },
    },
    vertexShader: /* glsl */ `
      varying vec3 vNormalView;
      varying vec3 vNormalWorld;
      varying vec3 vPosWorld;
      void main() {
        vNormalView = normalize(normalMatrix * normal);
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vPosWorld = wp.xyz;
        vNormalWorld = normalize(mat3(modelMatrix) * normal);
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform sampler2D uTex171;
      uniform sampler2D uTex304;
      uniform sampler2D uTexHmi;
      uniform int uChannel;
      uniform float uTime;
      uniform float uSunVis;
      varying vec3 vNormalView;
      varying vec3 vNormalWorld;
      varying vec3 vPosWorld;

      // Exact orthographic full-disk projection matching NASA SDO's real full-disk solar imagery
      vec3 sampleSdoDisk(sampler2D tex, vec3 nv) {
        // Gentle apparent solar rotation drift across the disk
        float drift = sin(uTime * 0.04) * 0.015;
        vec2 diskUv = vec2(0.5 + (nv.x + drift) * 0.405, 0.5 + nv.y * 0.405);
        return texture2D(tex, clamp(diskUv, 0.07, 0.93)).rgb;
      }

      void main() {
        if (uSunVis < 0.005) discard;
        vec3 N = normalize(vNormalWorld);
        vec3 V = normalize(cameraPosition - vPosWorld);
        float limb = pow(1.0 - max(dot(N, V), 0.0), 2.8);

        vec3 col;
        vec3 limbCol;
        if (uChannel == 0) {
          col = sampleSdoDisk(uTex171, vNormalView) * 1.15;
          limbCol = vec3(1.0, 0.78, 0.34);
        } else if (uChannel == 1) {
          col = sampleSdoDisk(uTex304, vNormalView) * 1.18;
          limbCol = vec3(1.0, 0.36, 0.14);
        } else {
          vec3 raw = sampleSdoDisk(uTexHmi, vNormalView);
          float pol = (raw.r - 0.5) * 2.0;
          vec3 negCol = vec3(0.18, 0.52, 0.98);
          vec3 posCol = vec3(1.0, 0.76, 0.34);
          vec3 neutralCol = vec3(0.08, 0.10, 0.14);
          col = pol > 0.0
            ? mix(neutralCol, posCol, smoothstep(0.06, 0.65, pol))
            : mix(neutralCol, negCol, smoothstep(0.06, 0.65, -pol));
          limbCol = vec3(0.42, 0.68, 0.96);
        }

        col += limbCol * limb * 0.65;
        gl_FragColor = vec4(col, uSunVis);
      }
    `,
    transparent: true,
  });

  const sunMesh = new THREE.Mesh(new THREE.SphereGeometry(SUN_RADIUS, 72, 48), sunMat);
  group.add(sunMesh);

  // Velvety smooth radial billboard corona halo (zero hard outer ring edge!)
  const coronaMat = new THREE.ShaderMaterial({
    uniforms: {
      uColor: { value: new THREE.Color(1.0, 0.72, 0.28) },
      uOpacity: { value: 0.0 },
    },
    vertexShader: /* glsl */ `
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: /* glsl */ `
      uniform vec3 uColor;
      uniform float uOpacity;
      varying vec2 vUv;
      void main() {
        if (uOpacity < 0.005) discard;
        vec2 c = (vUv - 0.5) * 2.0;
        float r = length(c);
        if (r > 1.0) discard;
        // Smooth exponential corona falloff starting softly from the solar limb (r ~ 0.36)
        float glow = exp(-pow(max(0.0, r - 0.34), 1.45) * 4.8) * smoothstep(1.0, 0.55, r);
        float innerMask = smoothstep(0.30, 0.42, r);
        gl_FragColor = vec4(uColor * 1.15, glow * innerMask * 0.62 * uOpacity);
      }
    `,
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    side: THREE.DoubleSide,
  });
  const coronaHalo = new THREE.Mesh(new THREE.PlaneGeometry(SUN_RADIUS * 5.2, SUN_RADIUS * 5.2), coronaMat);
  group.add(coronaHalo);

  // 3D Active-Region Coronal Magnetic Loop Arches around the solar limb
  const loopPositions = [];
  const loopColors = [];
  const loopSpecs = [
    { lat: 18, lon: 165, span: 16, height: 2.6 },
    { lat: 21, lon: 172, span: 12, height: 1.9 },
    { lat: -15, lon: 195, span: 18, height: 2.9 },
    { lat: -19, lon: 150, span: 14, height: 2.1 },
    { lat: 12, lon: 215, span: 20, height: 3.1 },
    { lat: -10, lon: 130, span: 15, height: 2.3 },
    { lat: 24, lon: 110, span: 14, height: 2.0 },
    { lat: -22, lon: 240, span: 17, height: 2.6 },
  ];
  const sph = (latD, lonD, r) => {
    const la = (latD * Math.PI) / 180;
    const lo = (lonD * Math.PI) / 180;
    return [r * Math.cos(la) * Math.cos(lo), r * Math.sin(la), r * Math.cos(la) * Math.sin(lo)];
  };
  for (const { lat, lon, span, height } of loopSpecs) {
    const steps = 28;
    for (let i = 0; i < steps; i++) {
      const t0 = i / steps;
      const t1 = (i + 1) / steps;
      const r0 = SUN_RADIUS + Math.sin(t0 * Math.PI) * height;
      const r1 = SUN_RADIUS + Math.sin(t1 * Math.PI) * height;
      const a = sph(lat + (t0 - 0.5) * span * 0.35, lon + (t0 - 0.5) * span, r0);
      const b = sph(lat + (t1 - 0.5) * span * 0.35, lon + (t1 - 0.5) * span, r1);
      loopPositions.push(a[0], a[1], a[2], b[0], b[1], b[2]);
      const glow0 = 0.25 + 0.75 * Math.sin(t0 * Math.PI);
      const glow1 = 0.25 + 0.75 * Math.sin(t1 * Math.PI);
      loopColors.push(1.0 * glow0, 0.78 * glow0, 0.36 * glow0, 1.0 * glow1, 0.78 * glow1, 0.36 * glow1);
    }
  }
  const lGeom = new THREE.BufferGeometry();
  lGeom.setAttribute('position', new THREE.Float32BufferAttribute(loopPositions, 3));
  lGeom.setAttribute('color', new THREE.Float32BufferAttribute(loopColors, 3));
  const lMat = new THREE.LineBasicMaterial({
    vertexColors: true,
    transparent: true,
    opacity: 0.78,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });
  group.add(new THREE.LineSegments(lGeom, lMat));

  return { group, sunMat, coronaMat, coronaHalo, loopMat: lMat };
}

/**
 * Complete Heliophysics Controller managing the continuous Earth -> Magnetosphere ->
 * Inner Heliosphere -> Magnetic Sun 3D transition.
 */
export class HeliophysicsSystem {
  constructor(scene, textures, spaceWeather) {
    const r0 = spaceWeather?.shue98_magnetopause_re || 11.2;
    const windSpeed = spaceWeather?.solar_wind_speed_kms || 460;
    this.r0 = r0;
    this.windSpeed = windSpeed;

    // Magnetosphere group anchored at Earth (0, 0, 0)
    this.magnetoGroup = new THREE.Group();
    this.magnetopause = buildTeardropShell(r0, 0.58, 56, 48, 48, [0.32, 0.78, 1.0], [0.22, 0.36, 0.88], 0.42);
    this.bowShock = buildTeardropShell(r0 * 1.28, 0.72, 62, 42, 42, [0.98, 0.78, 0.42], [0.45, 0.62, 0.95], 0.22);
    this.tailLines = buildMagnetotailLines(r0);
    this.solarWind = new SolarWindStream(r0, windSpeed);

    this.magnetoGroup.add(this.magnetopause, this.bowShock, this.tailLines, this.solarWind.mesh);
    scene.add(this.magnetoGroup);

    // Heliosphere bridge (PUNCH + LASCO + Parker Spiral + CME)
    this.helio = buildHeliosphereBridge(textures.punch, textures.lasco);
    scene.add(this.helio.group);

    // Magnetic Sun (SDO AIA 171, AIA 304, HMI Magnetogram)
    this.sun = buildMagneticSun(textures.aia171, textures.aia304, textures.hmiMag);
    scene.add(this.sun.group);
  }

  setSolarChannel(channelIndex) {
    this.sun.sunMat.uniforms.uChannel.value = channelIndex;
    const coronaColors = [
      [1.0, 0.74, 0.28], // AIA 171 gold
      [1.0, 0.38, 0.16], // AIA 304 fiery orange-red
      [0.45, 0.74, 1.0], // HMI magnetogram cool electric blue
    ];
    this.sun.coronaMat.uniforms.uColor.value.setRGB(...(coronaColors[channelIndex] || coronaColors[0]));
  }

  update(dt, elapsed, scaleProgress, camera) {
    // Visibility envelopes for each cosmic regime:
    // Magnetosphere fades in smoothly from s = 0.22 -> 0.42, stays visible through heliosphere, softens near Sun
    const magVis = THREE.MathUtils.smoothstep(scaleProgress, 0.20, 0.38) *
                   (1.0 - THREE.MathUtils.smoothstep(scaleProgress, 0.80, 0.94));
    // Heliosphere (PUNCH + Parker spiral + CME) blooms from s = 0.48 -> 0.68
    const helioVis = THREE.MathUtils.smoothstep(scaleProgress, 0.46, 0.66);
    // LASCO C3 coronagraph strongest around Sun & inner heliosphere
    const lascoVis = THREE.MathUtils.smoothstep(scaleProgress, 0.54, 0.78);

    this.magnetopause.userData.material.uniforms.uVis.value = magVis;
    this.magnetopause.userData.material.uniforms.uTime.value = elapsed;
    this.bowShock.userData.material.uniforms.uVis.value = magVis;
    this.bowShock.userData.material.uniforms.uTime.value = elapsed;
    this.tailLines.userData.material.opacity = magVis * 0.62;
    this.solarWind.update(dt, magVis);

    // Heliosphere bridge updates
    this.helio.punchMat.uniforms.uOpacity.value = helioVis * 0.58;
    this.helio.lascoMat.uniforms.uOpacity.value = lascoVis * 0.62;
    this.helio.lascoPlane.lookAt(camera.position);
    this.helio.spMat.opacity = helioVis * (1.0 - THREE.MathUtils.smoothstep(scaleProgress, 0.88, 0.98)) * 0.46;
    this.helio.spiralLines.rotation.y = elapsed * 0.025;
    this.helio.gMat.opacity = helioVis * (1.0 - THREE.MathUtils.smoothstep(scaleProgress, 0.82, 0.94)) * 0.38;

    // Propagating CME plasma front sweeping from Sun -> Earth every 14 seconds
    const cmeProg = (elapsed * 0.075) % 1.0;
    const cmeRad = SUN_RADIUS * 1.4 + cmeProg * (SUN_X - SUN_RADIUS * 1.6);
    this.helio.cmeArc.scale.setScalar(cmeRad);
    this.helio.cmeMat.uniforms.uProgress.value = cmeProg;
    this.helio.cmeMat.uniforms.uOpacity.value = helioVis * (1.0 - THREE.MathUtils.smoothstep(scaleProgress, 0.86, 0.96));

    // Sun emerges smoothly once we zoom out past Earth's immediate neighborhood (no bleeding into 1:1 Earth view)
    const sunVis = THREE.MathUtils.smoothstep(scaleProgress, 0.34, 0.56);
    this.sun.group.visible = sunVis > 0.005;
    this.sun.sunMat.uniforms.uTime.value = elapsed;
    this.sun.sunMat.uniforms.uSunVis.value = sunVis;
    this.sun.coronaMat.uniforms.uOpacity.value = sunVis;
    this.sun.coronaHalo.lookAt(camera.position);
    this.sun.loopMat.opacity = sunVis * 0.72;
  }
}
