/**
 * Gravscope — Earth & Sun Invisible Physical Fields 3D (Phase 2: Continuous Earth -> Sun Zoom-Out)
 * Real public scientific data only; explicit, honest logarithmic/staged scale transitions.
 */
import * as THREE from './vendor/three.module.min.js';
import { IGRF14Model, latLonToVec3 } from './igrf.js';
import {
  EARTH_VERTEX_SHADER,
  EARTH_FRAGMENT_SHADER,
  ATMOSPHERE_VERTEX_SHADER,
  ATMOSPHERE_FRAGMENT_SHADER,
} from './shaders.js';
import { SphericalStreamlineLayer } from './flow.js';
import { HeliophysicsSystem, SUN_X, SUN_RADIUS } from './heliophysics.js';
import { TOUR_CHAPTERS } from './tour.js';

const EARTH_RADIUS_KM = 6371.0;
const SOLAR_RADIUS_KM = 696340.0;
const ONE_AU_KM = 149597870.7;

// ---------------------------------------------------------------------------
// State
// ---------------------------------------------------------------------------
const state = {
  layers: {
    magnetic: true,
    flow: false,
    tectonics: false,
    gravity: false,
  },
  flowMode: 'both',
  geoidRelief: false,
  solarChannel: 0, // 0 = AIA 171, 1 = AIA 304, 2 = HMI Mag
  autoRotate: true,
  drainTarget: 0,
  gravityTarget: 0,
  magTarget: 1,
  geoidTarget: 0,
  // Continuous cosmic scale progress: 0.0 (Earth close-up) -> 1.0 (Magnetic Sun)
  scaleProgress: 0.11,
  targetScale: 0.11,
  // Orbital angles around the current scale-interpolated focal point
  camTheta: 0.78,
  camPhi: 1.24,
  targetTheta: 0.78,
  targetPhi: 1.24,
  isDragging: false,
  lastPointerX: 0,
  lastPointerY: 0,
  activeRegime: 'earth',
  tourActive: false,
  tourIndex: 0,
};

// ---------------------------------------------------------------------------
// DOM References
// ---------------------------------------------------------------------------
const stageEl = document.getElementById('stage');
const loadingEl = document.getElementById('loading');
const loadingMsgEl = document.getElementById('loading-msg');
const scaleKmEl = document.getElementById('scale-km');
const scaleReEl = document.getElementById('scale-re');
const scaleHonestyEl = document.getElementById('scale-honesty');
const swBannerEl = document.getElementById('sw-telemetry');
const placardTitleEl = document.getElementById('placard-title');
const placardBodyEl = document.getElementById('placard-body');
const placardMetaEl = document.getElementById('placard-meta');
const drawerEl = document.getElementById('provenance-drawer');
const provenanceListEl = document.getElementById('provenance-list');
const scaleSliderEl = document.getElementById('scale-slider');
const earthDockEl = document.getElementById('earth-dock');
const sunDockEl = document.getElementById('sun-dock');

const PLACARDS = {
  magnetic: {
    title: 'Magnetic Shield & Polar Aurorae',
    body: 'Real IGRF-14 spherical harmonic field lines (degree 13, 2026 epoch) arch through space from Earth’s liquid iron core, while the rose-tinted depression over South America marks the South Atlantic Anomaly (22,030 nT). Glowing polar curtains trace real NOAA OVATION Prime auroral precipitation.',
    meta: 'IAGA / NOAA NCEI IGRF-14 · NOAA SWPC OVATION Prime',
  },
  flow: {
    title: 'Atmosphere & Ocean Flow',
    body: 'Solar heating and Earth’s rotation drive two coupled global fluid engines: crisp silver-cyan atmospheric wind streams from NOAA NCEP GDAS gliding over luminous turquoise-gold ocean surface currents from NASA JPL OSCAR.',
    meta: 'NOAA NCEP GDAS Winds · NASA JPL OSCAR Ocean Currents',
  },
  tectonics: {
    title: 'Ocean-Drained Earth & Tectonic Pulse',
    body: 'Draining the oceans using GEBCO and NOAA ETOPO1 bathymetry exposes the 65,000 km mid-ocean ridge spine and deep subduction trenches. Ember seams trace Peter Bird’s tectonic plates; glowing beacons mark 503 real USGS M4.5+ earthquakes from the past 30 days.',
    meta: 'GEBCO · NOAA ETOPO1 · USGS Earthquakes · PB2002 Plates',
  },
  gravity: {
    title: 'Hidden Gravity Field',
    body: 'Satellite measurements from ESA GOCE and NASA GRACE/GRACE-FO (GOCO2025s) reveal deep mass deficits—like the −105 m Indian Ocean Geoid Low (sapphire)—and mass excesses over Iceland, the Andes, and New Guinea (+79 m, amber-gold).',
    meta: 'ESA GOCE · NASA GRACE / GRACE-FO · GFZ ICGEM (GOCO2025s)',
  },
  magnetosphere: {
    title: 'Earth’s Magnetosphere & Bow Shock',
    body: 'Pulled back to tens of Earth radii, Earth’s magnetic field is sculpted into a sweeping teardrop cavity by supersonic solar wind. The dayside Shue-1998 magnetopause standoff is computed directly from real L1 NOAA SWPC measurements, deflecting incoming plasma around the bow shock.',
    meta: 'NOAA SWPC L1 (DSCOVR/ACE) · Shue et al. (1998) · IGRF-14',
  },
  heliosphere: {
    title: 'Inner Heliosphere & Solar Wind (1 AU)',
    body: 'Across the 150 million km (23,480 R⊕) gulf between Sun and Earth, NASA’s PUNCH constellation captures real polarized coronal streamers evolving into the solar wind. Spiral interplanetary magnetic field lines and propagating CME fronts connect solar eruptions directly to Earth’s shield.',
    meta: 'NASA PUNCH (Dec 2026 FITS) · ESA/NASA SOHO LASCO C3 · Parker Spiral IMF',
  },
  sun: {
    title: 'The Magnetic Sun',
    body: 'Every aurora on Earth begins here. Switch between real NASA SDO extreme-ultraviolet corona imagery (AIA 171 Å at 600,000 K and AIA 304 Å chromosphere) and the SDO HMI photospheric magnetogram showing opposing magnetic polarities that twist and snap to launch solar storms.',
    meta: 'NASA SDO AIA 171 Å / 304 Å · NASA SDO HMI Magnetogram · SOHO LASCO C3',
  },
  base: {
    title: 'Blue & Black Marble',
    body: 'Earth suspended in deep-space darkness: NASA Blue Marble Next Generation on the sunlit hemisphere transitioning across a soft Rayleigh twilight limb into NASA VIIRS Black Marble nighttime city lights.',
    meta: 'NASA Earth Observatory / GIBS · NOAA Suomi-NPP VIIRS',
  },
};

function updatePlacard(primaryKey) {
  let key = primaryKey;
  if (!key) {
    if (state.activeRegime === 'sun') key = 'sun';
    else if (state.activeRegime === 'heliosphere') key = 'heliosphere';
    else if (state.activeRegime === 'magnetosphere') key = 'magnetosphere';
    else {
      key = state.layers.gravity ? 'gravity' :
            state.layers.tectonics ? 'tectonics' :
            state.layers.flow ? 'flow' :
            state.layers.magnetic ? 'magnetic' : 'base';
    }
  }
  const p = PLACARDS[key] || PLACARDS.base;
  placardTitleEl.textContent = p.title;
  placardBodyEl.textContent = p.body;
  placardMetaEl.textContent = p.meta;
}

// ---------------------------------------------------------------------------
// Continuous Staged/Logarithmic Camera Choreography (s in [0, 1])
// ---------------------------------------------------------------------------
function evaluateCameraRig(s, theta, phi, aspect) {
  const aspectBoost = aspect < 1.0 ? Math.min(1.52, 1.05 / Math.max(0.55, aspect)) : 1.0;

  let focusX = 0;
  let dist = 3.1;
  let regime = 'earth';
  let honestyText = 'True 1:1 Earth scale';
  let primaryReadout = '';
  let secondaryReadout = '';

  if (s < 0.30) {
    // Regime 1: True 1:1 Earth & Near-Space (1.48 -> 9.2 R_E)
    const t = s / 0.30;
    dist = 1.48 * Math.pow(9.2 / 1.48, t);
    focusX = 0;
    regime = 'earth';
    const altKm = Math.max(0, Math.round((dist - 1.0) * EARTH_RADIUS_KM));
    primaryReadout = `${altKm.toLocaleString()} km altitude`;
    secondaryReadout = `${dist.toFixed(2)} R⊕ from Earth center`;
    honestyText = 'True 1:1 Earth scale';
  } else if (s < 0.58) {
    // Regime 2: True 1:1 Magnetosphere (9.2 -> 56 R_E), focus shifts slightly tailward (-X)
    const t = (s - 0.30) / 0.28;
    const smoothT = t * t * (3 - 2 * t);
    dist = 9.2 * Math.pow(56.0 / 9.2, t);
    focusX = -7.5 * Math.sin(smoothT * Math.PI);
    regime = 'magnetosphere';
    const distKm = Math.round(dist * EARTH_RADIUS_KM);
    primaryReadout = `${(distKm / 1000).toFixed(0)},000 km from Earth`;
    secondaryReadout = `${dist.toFixed(1)} R⊕ · Magnetosphere cavity`;
    honestyText = 'True 1:1 Magnetosphere scale';
  } else if (s < 0.84) {
    // Regime 3: Explicit Logarithmic Inner Heliosphere Bridge (Earth -> Sun)
    const t = (s - 0.58) / 0.26;
    const smoothT = t * t * (3 - 2 * t);
    focusX = THREE.MathUtils.lerp(0, SUN_X * 0.62, smoothT);
    dist = THREE.MathUtils.lerp(56.0, 128.0, Math.sin(smoothT * Math.PI * 0.72));
    regime = 'heliosphere';
    const auSpan = THREE.MathUtils.lerp(0.05, 1.0, smoothT);
    const mKm = (auSpan * ONE_AU_KM) / 1e6;
    primaryReadout = `${mKm.toFixed(1)} million km span (${auSpan.toFixed(2)} AU)`;
    secondaryReadout = `23,480 R⊕ Sun–Earth gap · Light time: 8m 19s`;
    honestyText = 'Logarithmic scale · Earth & Sun enlarged for visibility';
  } else {
    // Regime 4: True 1:1 Solar Scale around Magnetic Sun (110 -> 26 scene units = 11.5 -> 2.6 R_sun)
    const t = (s - 0.84) / 0.16;
    const smoothT = t * t * (3 - 2 * t);
    focusX = THREE.MathUtils.lerp(SUN_X * 0.62, SUN_X, smoothT);
    dist = THREE.MathUtils.lerp(105.0, SUN_RADIUS * 2.75, smoothT);
    regime = 'sun';
    const rSun = dist / SUN_RADIUS;
    const mKm = (rSun * SOLAR_RADIUS_KM) / 1e6;
    primaryReadout = `${mKm.toFixed(2)} million km from Sun center`;
    secondaryReadout = `${rSun.toFixed(2)} R☉ · 1 R☉ = 109 R⊕ (696,340 km)`;
    honestyText = 'True 1:1 Solar scale';
  }

  const effDist = dist * aspectBoost;
  const sinPhi = Math.sin(phi);
  const camPos = new THREE.Vector3(
    focusX + effDist * sinPhi * Math.cos(theta),
    effDist * Math.cos(phi),
    effDist * sinPhi * Math.sin(theta)
  );
  const lookAt = new THREE.Vector3(focusX, 0, 0);

  return { camPos, lookAt, regime, primaryReadout, secondaryReadout, honestyText };
}

// ---------------------------------------------------------------------------
// Three.js Scene Setup
// ---------------------------------------------------------------------------
const renderer = new THREE.WebGLRenderer({
  antialias: true,
  powerPreference: 'high-performance',
  alpha: false,
});
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setClearColor(0x03050a, 1);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.08;
stageEl.appendChild(renderer.domElement);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(42, window.innerWidth / window.innerHeight, 0.05, 1200);

const earthGroup = new THREE.Group();
scene.add(earthGroup);

// ---------------------------------------------------------------------------
// Subtle Museum-Grade Deep-Space Starfield
// ---------------------------------------------------------------------------
function buildStarfield() {
  const count = 3200;
  const pos = new Float32Array(count * 3);
  const col = new Float32Array(count * 3);
  let seed = 42191;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  const tints = [
    [0.82, 0.88, 1.0],
    [1.0, 0.96, 0.90],
    [1.0, 0.87, 0.72],
    [0.72, 0.84, 1.0],
  ];
  for (let i = 0; i < count; i++) {
    const u = rand() * 2 - 1;
    const phi = rand() * Math.PI * 2;
    const s = Math.sqrt(1 - u * u);
    const r = 420 + rand() * 340;
    pos[i * 3] = SUN_X * 0.45 + r * s * Math.cos(phi);
    pos[i * 3 + 1] = r * u;
    pos[i * 3 + 2] = r * s * Math.sin(phi);

    const tint = tints[Math.floor(rand() * tints.length)];
    const lum = 0.20 + Math.pow(rand(), 3.2) * 0.80;
    col[i * 3] = tint[0] * lum;
    col[i * 3 + 1] = tint[1] * lum;
    col[i * 3 + 2] = tint[2] * lum;
  }
  const geom = new THREE.BufferGeometry();
  geom.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geom.setAttribute('color', new THREE.BufferAttribute(col, 3));
  const mat = new THREE.PointsMaterial({
    size: 1.35,
    sizeAttenuation: false,
    vertexColors: true,
    transparent: true,
    opacity: 0.80,
    depthWrite: false,
  });
  return new THREE.Points(geom, mat);
}
scene.add(buildStarfield());

// ---------------------------------------------------------------------------
// Asset Loaders
// ---------------------------------------------------------------------------
const texLoader = new THREE.TextureLoader();
function loadTexture(path, isColor = true) {
  return new Promise((resolve, reject) => {
    texLoader.load(
      path,
      (tex) => {
        tex.wrapS = THREE.RepeatWrapping;
        tex.wrapT = THREE.ClampToEdgeWrapping;
        tex.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
        if (isColor) tex.colorSpace = THREE.SRGBColorSpace;
        resolve(tex);
      },
      undefined,
      reject
    );
  });
}

async function loadJSON(path) {
  const res = await fetch(path);
  if (!res.ok) throw new Error(`Failed to load ${path}: HTTP ${res.status}`);
  return res.json();
}

// ---------------------------------------------------------------------------
// Earth Layer Builders
// ---------------------------------------------------------------------------
function buildMagneticCage(igrfJson) {
  const model = new IGRF14Model(igrfJson);
  const cageLines = model.generateFieldCage();
  const group = new THREE.Group();

  const positions = [];
  const colors = [];
  const phases = [];

  for (let li = 0; li < cageLines.length; li++) {
    const { L, pts } = cageLines[li];
    const lineSeed = (li * 0.37) % 1.0;
    for (let i = 0; i < pts.length - 1; i++) {
      const a = pts[i];
      const b = pts[i + 1];
      positions.push(a[0], a[1], a[2], b[0], b[1], b[2]);

      const tA = i / (pts.length - 1);
      const tB = (i + 1) / (pts.length - 1);
      const bNormA = Math.min(1.0, Math.log10(Math.max(50, a[3])) / 4.8);
      const bNormB = Math.min(1.0, Math.log10(Math.max(50, b[3])) / 4.8);

      const shellDim = L > 4.0 ? 0.42 : L > 2.8 ? 0.68 : 0.92;
      const colFor = (bn) => [
        (0.24 + 0.38 * bn) * shellDim,
        (0.54 + 0.42 * bn) * shellDim,
        (0.95 + 0.05 * bn) * shellDim,
      ];
      const cA = colFor(bNormA);
      const cB = colFor(bNormB);
      colors.push(cA[0], cA[1], cA[2], cB[0], cB[1], cB[2]);
      phases.push(tA + lineSeed, tB + lineSeed);
    }
  }

  const geom = new THREE.BufferGeometry();
  geom.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geom.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  geom.setAttribute('aPhase', new THREE.Float32BufferAttribute(phases, 1));

  const mat = new THREE.ShaderMaterial({
    uniforms: {
      uTime: { value: 0 },
      uOpacity: { value: 0.78 },
    },
    vertexShader: /* glsl */ `
      attribute float aPhase;
      varying vec3 vColor;
      varying float vPhase;
      void main() {
        vColor = color;
        vPhase = aPhase;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uTime;
      uniform float uOpacity;
      varying vec3 vColor;
      varying float vPhase;
      void main() {
        float wave = 0.76 + 0.24 * sin((vPhase * 6.28318 * 2.0) - uTime * 1.45);
        gl_FragColor = vec4(vColor * wave * 1.18, uOpacity * wave);
      }
    `,
    vertexColors: true,
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });

  const lineSegments = new THREE.LineSegments(geom, mat);
  group.add(lineSegments);
  group.userData.material = mat;
  return group;
}

function buildAuroraOvals(ovationJson) {
  const pts = ovationJson.points || [];
  const w = 720, h = 360;
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, w, h);

  for (let i = 0; i < pts.length; i++) {
    const [lon, lat, prob] = pts[i];
    const x = ((lon + 180) / 360) * w;
    const y = ((90 - lat) / 180) * h;
    const intensity = Math.min(1.0, Math.pow(prob / 55.0, 0.78));
    const rad = 3.2 + intensity * 4.5;
    const grad = ctx.createRadialGradient(x, y, 0, x, y, rad);
    grad.addColorStop(0, `rgba(255,255,255,${(intensity * 0.42).toFixed(3)})`);
    grad.addColorStop(1, 'rgba(255,255,255,0)');
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.arc(x, y, rad, 0, Math.PI * 2);
    ctx.fill();
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  tex.minFilter = THREE.LinearFilter;
  tex.magFilter = THREE.LinearFilter;

  const group = new THREE.Group();
  const makeShell = (radius, colA, colB, opacity) => {
    const mat = new THREE.ShaderMaterial({
      uniforms: {
        uAuroraMap: { value: tex },
        uTime: { value: 0 },
        uColA: { value: new THREE.Color(...colA) },
        uColB: { value: new THREE.Color(...colB) },
        uOpacity: { value: opacity },
      },
      vertexShader: /* glsl */ `
        varying vec2 vUv;
        void main() {
          vUv = uv;
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }
      `,
      fragmentShader: /* glsl */ `
        uniform sampler2D uAuroraMap;
        uniform float uTime;
        uniform vec3 uColA;
        uniform vec3 uColB;
        uniform float uOpacity;
        varying vec2 vUv;
        void main() {
          float a = texture2D(uAuroraMap, vUv).a;
          if (a < 0.015) discard;
          float shimmer = 0.82 + 0.18 * sin(vUv.x * 48.0 - uTime * 1.4 + sin(vUv.y * 24.0) * 2.0);
          float strength = smoothstep(0.02, 0.85, a) * shimmer;
          vec3 col = mix(uColA, uColB, smoothstep(0.15, 0.78, a));
          gl_FragColor = vec4(col * 1.35, strength * uOpacity);
        }
      `,
      transparent: true,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      side: THREE.DoubleSide,
    });
    const mesh = new THREE.Mesh(new THREE.SphereGeometry(radius, 72, 48), mat);
    mesh.userData.material = mat;
    return mesh;
  };

  const lower = makeShell(1.014, [0.08, 0.88, 0.56], [0.42, 1.0, 0.78], 0.92);
  const upper = makeShell(1.028, [0.32, 0.22, 0.86], [0.72, 0.36, 0.96], 0.52);
  group.add(lower, upper);
  group.userData.materials = [lower.userData.material, upper.userData.material];
  return group;
}

function buildTectonicPlates(platesJson) {
  const positions = [];
  for (const seg of platesJson.lines || []) {
    for (let i = 0; i < seg.length - 1; i++) {
      const [lonA, latA] = seg[i];
      const [lonB, latB] = seg[i + 1];
      if (Math.abs(lonA - lonB) > 90) continue;
      const a = latLonToVec3(latA, lonA, 1.003);
      const b = latLonToVec3(latB, lonB, 1.003);
      positions.push(a[0], a[1], a[2], b[0], b[1], b[2]);
    }
  }
  const geom = new THREE.BufferGeometry();
  geom.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  const mat = new THREE.LineBasicMaterial({
    color: 0xff7b42,
    transparent: true,
    opacity: 0.48,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });
  return new THREE.LineSegments(geom, mat);
}

function buildEarthquakes(eqJson) {
  const events = eqJson.events || [];
  const positions = new Float32Array(events.length * 3);
  const colors = new Float32Array(events.length * 3);
  const sizes = new Float32Array(events.length);

  for (let i = 0; i < events.length; i++) {
    const [lon, lat, depthKm, mag] = events[i];
    const [x, y, z] = latLonToVec3(lat, lon, 1.006);
    positions[i * 3] = x;
    positions[i * 3 + 1] = y;
    positions[i * 3 + 2] = z;

    const depthT = Math.min(1.0, Math.max(0, depthKm / 450.0));
    colors[i * 3] = 1.0 - depthT * 0.22;
    colors[i * 3 + 1] = 0.72 * (1.0 - depthT * 0.72);
    colors[i * 3 + 2] = 0.26 + depthT * 0.68;

    sizes[i] = Math.max(3.5, Math.pow(mag - 3.6, 1.85) * 4.2);
  }

  const geom = new THREE.BufferGeometry();
  geom.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  geom.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  geom.setAttribute('aSize', new THREE.BufferAttribute(sizes, 1));

  const mat = new THREE.ShaderMaterial({
    uniforms: {
      uTime: { value: 0 },
      uPixelRatio: { value: Math.min(window.devicePixelRatio || 1, 2) },
    },
    vertexShader: /* glsl */ `
      attribute float aSize;
      varying vec3 vColor;
      uniform float uTime;
      uniform float uPixelRatio;
      void main() {
        vColor = color;
        vec4 mvPosition = modelViewMatrix * vec4(position, 1.0);
        float pulse = aSize > 11.0 ? (1.0 + 0.22 * sin(uTime * 2.8 + position.x * 12.0)) : 1.0;
        gl_PointSize = clamp(aSize * pulse * uPixelRatio * (3.2 / max(0.5, -mvPosition.z)), 1.5, 28.0);
        gl_Position = projectionMatrix * mvPosition;
      }
    `,
    fragmentShader: /* glsl */ `
      varying vec3 vColor;
      void main() {
        vec2 c = gl_PointCoord - 0.5;
        float d = length(c) * 2.0;
        if (d > 1.0) discard;
        float core = exp(-d * d * 5.2);
        float halo = smoothstep(1.0, 0.3, d) * 0.45;
        gl_FragColor = vec4(vColor * (core * 1.4 + halo), core + halo * 0.6);
      }
    `,
    vertexColors: true,
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });

  const pts = new THREE.Points(geom, mat);
  pts.userData.material = mat;
  return pts;
}

// ---------------------------------------------------------------------------
// Provenance Drawer Renderer
// ---------------------------------------------------------------------------
function renderProvenance(prov) {
  provenanceListEl.innerHTML = '';
  const cadenceLabel = {
    static: 'Static Model',
    snapshot: 'Archived Snapshot',
    live_with_snapshot: 'Live / Snapshot',
  };
  for (const ds of prov.datasets || []) {
    const li = document.createElement('li');
    li.className = 'prov-item';
    li.innerHTML = `
      <div class="prov-head">
        <strong>${ds.name}</strong>
        <span class="prov-badge ${ds.cadence}">${cadenceLabel[ds.cadence] || ds.cadence}</span>
      </div>
      <div class="prov-meta">${ds.agency} · Epoch: <code>${ds.epoch}</code> · ${ds.resolution}</div>
      <div class="prov-qty">${ds.physical_quantity}</div>
      <div class="prov-foot">
        <span>${ds.credit}</span>
        <a href="${ds.source_url}" target="_blank" rel="noreferrer">Source ↗</a>
      </div>
    `;
    provenanceListEl.appendChild(li);
  }
}

// ---------------------------------------------------------------------------
// Main Initialization
// ---------------------------------------------------------------------------
async function init() {
  try {
    loadingMsgEl.textContent = 'Loading NASA, ESA, NOAA, USGS & PUNCH real-data assets…';
    const [
      dayMap,
      nightMap,
      bathyMap,
      elevMap,
      gravityMap,
      magMap,
      aia171Map,
      aia304Map,
      hmiMagMap,
      lascoMap,
      punchMap,
      igrfJson,
      auroraJson,
      windJson,
      oceanJson,
      eqJson,
      platesJson,
      spaceWeather,
      provenance,
    ] = await Promise.all([
      loadTexture('data/earth_day.webp', true),
      loadTexture('data/earth_night.webp', true),
      loadTexture('data/earth_bathymetry.webp', true),
      loadTexture('data/earth_elevation.png', false),
      loadTexture('data/earth_gravity.png', false),
      loadTexture('data/earth_mag_intensity.png', false),
      loadTexture('data/sun_aia_171.webp', true),
      loadTexture('data/sun_aia_304.webp', true),
      loadTexture('data/sun_hmi_mag.webp', false),
      loadTexture('data/sun_lasco_c3.webp', true),
      loadTexture('data/punch_heliosphere.webp', true),
      loadJSON('data/igrf14.json'),
      loadJSON('data/aurora_ovation.json'),
      loadJSON('data/wind_gdas.json'),
      loadJSON('data/ocean_oscar.json'),
      loadJSON('data/earthquakes.json'),
      loadJSON('data/tectonic_plates.json'),
      loadJSON('data/space_weather.json'),
      loadJSON('data/provenance.json'),
    ]);

    loadingMsgEl.textContent = 'Integrating IGRF-14 field lines & Shue-98 magnetosphere…';

    // Physically aligned sunward direction (+X toward the 3D Sun at SUN_X)
    const sunDir = new THREE.Vector3(1.0, 0.08, 0.0).normalize();

    // Earth Surface Mesh
    const earthMat = new THREE.ShaderMaterial({
      uniforms: {
        uDayMap: { value: dayMap },
        uNightMap: { value: nightMap },
        uBathyMap: { value: bathyMap },
        uElevMap: { value: elevMap },
        uGravityMap: { value: gravityMap },
        uMagMap: { value: magMap },
        uSunDir: { value: sunDir },
        uDrainAmount: { value: 0.0 },
        uGravityAmount: { value: 0.0 },
        uMagAmount: { value: 1.0 },
        uGeoidExaggeration: { value: 0.0 },
        uTime: { value: 0.0 },
      },
      vertexShader: EARTH_VERTEX_SHADER,
      fragmentShader: EARTH_FRAGMENT_SHADER,
    });
    const earthMesh = new THREE.Mesh(new THREE.SphereGeometry(1.0, 96, 64), earthMat);
    earthGroup.add(earthMesh);

    // Rayleigh Atmospheric Limb Halo
    const atmoMat = new THREE.ShaderMaterial({
      uniforms: {
        uSunDir: { value: sunDir },
        uOpacity: { value: 0.92 },
      },
      vertexShader: ATMOSPHERE_VERTEX_SHADER,
      fragmentShader: ATMOSPHERE_FRAGMENT_SHADER,
      side: THREE.BackSide,
      transparent: true,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    });
    const atmoMesh = new THREE.Mesh(new THREE.SphereGeometry(1.065, 64, 48), atmoMat);
    earthGroup.add(atmoMesh);

    // Layer 1: IGRF-14 Magnetic Cage + Smooth OVATION Aurorae
    const magneticGroup = new THREE.Group();
    const fieldCage = buildMagneticCage(igrfJson);
    const auroraOvals = buildAuroraOvals(auroraJson);
    magneticGroup.add(fieldCage, auroraOvals);
    earthGroup.add(magneticGroup);

    // Layer 2: Atmosphere Winds + Ocean Currents
    const windFlow = new SphericalStreamlineLayer(windJson, {
      radius: 1.018,
      particleCount: 1450,
      trailLength: 18,
      speedScale: 0.34,
      minSpeed: 1.4,
      opacity: 0.92,
      palette: (t) => [0.68 + 0.32 * t, 0.88 + 0.12 * t, 1.0],
    });
    const oceanFlow = new SphericalStreamlineLayer(oceanJson, {
      radius: 1.006,
      particleCount: 1450,
      trailLength: 18,
      speedScale: 3.4,
      minSpeed: 0.06,
      opacity: 0.95,
      palette: (t) => [
        0.16 + 0.84 * Math.pow(t, 1.25),
        0.82 + 0.18 * t,
        0.92 - 0.38 * t,
      ],
    });
    windFlow.mesh.visible = false;
    oceanFlow.mesh.visible = false;
    earthGroup.add(windFlow.mesh, oceanFlow.mesh);

    // Layer 3: Tectonic Plates + USGS Earthquakes
    const tectonicsGroup = new THREE.Group();
    const plateLines = buildTectonicPlates(platesJson);
    const quakesPoints = buildEarthquakes(eqJson);
    tectonicsGroup.add(plateLines, quakesPoints);
    tectonicsGroup.visible = false;
    earthGroup.add(tectonicsGroup);

    // Heliophysics System (Shue-98 Magnetosphere + PUNCH Heliosphere + SDO Magnetic Sun)
    const helioSystem = new HeliophysicsSystem(
      scene,
      { aia171: aia171Map, aia304: aia304Map, hmiMag: hmiMagMap, lasco: lascoMap, punch: punchMap },
      spaceWeather
    );

    if (spaceWeather) {
      swBannerEl.textContent = `L1 Solar Wind ${spaceWeather.solar_wind_speed_kms} km/s · IMF Bz ${spaceWeather.imf_bz_nt} nT · Kp ${spaceWeather.kp_index} · Magnetopause ${spaceWeather.shue98_magnetopause_re} R⊕`;
    }
    renderProvenance(provenance);
    updatePlacard('magnetic');

    // -----------------------------------------------------------------------
    // UI Wiring
    // -----------------------------------------------------------------------
    const syncLayerUI = () => {
      magneticGroup.visible = state.layers.magnetic;
      state.magTarget = state.layers.magnetic ? 1.0 : 0.0;

      windFlow.mesh.visible = state.layers.flow && (state.flowMode === 'both' || state.flowMode === 'wind');
      oceanFlow.mesh.visible = state.layers.flow && (state.flowMode === 'both' || state.flowMode === 'ocean');

      tectonicsGroup.visible = state.layers.tectonics;
      state.drainTarget = state.layers.tectonics ? 1.0 : 0.0;

      state.gravityTarget = state.layers.gravity ? 1.0 : 0.0;
      state.geoidTarget = state.layers.gravity && state.geoidRelief ? 1.0 : 0.0;

      document.querySelectorAll('[data-layer]').forEach((btn) => {
        btn.setAttribute('aria-pressed', String(Boolean(state.layers[btn.dataset.layer])));
      });
      document.getElementById('flow-sub').hidden = !state.layers.flow;
      document.getElementById('gravity-sub').hidden = !state.layers.gravity;
    };

    const jumpToScale = (s, theta, phi) => {
      state.targetScale = Math.max(0, Math.min(1, s));
      if (theta !== undefined) state.targetTheta = theta;
      if (phi !== undefined) state.targetPhi = phi;
      scaleSliderEl.value = String(Math.round(state.targetScale * 1000));
    };

    document.querySelectorAll('[data-layer]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const key = btn.dataset.layer;
        state.layers[key] = !state.layers[key];
        syncLayerUI();
        // If user clicks an Earth layer while zoomed out to Sun, glide smoothly back to Earth
        if (state.layers[key] && state.targetScale > 0.25) {
          jumpToScale(0.11);
        }
        updatePlacard(state.layers[key] ? key : null);
        if (state.layers[key]) {
          if (key === 'magnetic') {
            state.targetTheta = 0.78;
            state.targetPhi = 1.24;
          } else if (key === 'gravity') {
            state.targetTheta = -1.35;
            state.targetPhi = 1.48;
          } else if (key === 'tectonics') {
            state.targetTheta = 2.45;
            state.targetPhi = 1.38;
          }
        }
      });
    });

    document.querySelectorAll('[data-flow-mode]').forEach((btn) => {
      btn.addEventListener('click', () => {
        state.flowMode = btn.dataset.flowMode;
        document.querySelectorAll('[data-flow-mode]').forEach((b) =>
          b.setAttribute('aria-pressed', String(b.dataset.flowMode === state.flowMode))
        );
        syncLayerUI();
      });
    });

    const geoidBtn = document.getElementById('toggle-geoid-relief');
    geoidBtn.addEventListener('click', () => {
      state.geoidRelief = !state.geoidRelief;
      geoidBtn.setAttribute('aria-pressed', String(state.geoidRelief));
      syncLayerUI();
    });

    // Solar Channel buttons (AIA 171 / AIA 304 / HMI Mag)
    document.querySelectorAll('[data-solar-ch]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const ch = Number(btn.dataset.solarCh);
        state.solarChannel = ch;
        helioSystem.setSolarChannel(ch);
        document.querySelectorAll('[data-solar-ch]').forEach((b) =>
          b.setAttribute('aria-pressed', String(Number(b.dataset.solarCh) === ch))
        );
      });
    });

    // Cosmic Scale Rail stops
    const SCALE_STOPS = {
      earth: { s: 0.11, theta: 0.78, phi: 1.24 },
      magnetosphere: { s: 0.44, theta: 1.25, phi: 1.28 },
      heliosphere: { s: 0.72, theta: 1.48, phi: 1.16 },
      sun: { s: 0.96, theta: 2.85, phi: 1.42 },
    };
    document.querySelectorAll('[data-scale-stop]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const stop = SCALE_STOPS[btn.dataset.scaleStop];
        if (stop) jumpToScale(stop.s, stop.theta, stop.phi);
      });
    });
    scaleSliderEl.addEventListener('input', () => {
      state.targetScale = Number(scaleSliderEl.value) / 1000;
    });

    const rotateBtn = document.getElementById('toggle-rotate');
    rotateBtn.addEventListener('click', () => {
      state.autoRotate = !state.autoRotate;
      rotateBtn.setAttribute('aria-pressed', String(state.autoRotate));
    });

    // -----------------------------------------------------------------------
    // Guided 6-Chapter Narrative Tour ("From Solar Flare to Aurora")
    // -----------------------------------------------------------------------
    const tourBtn = document.getElementById('start-tour');
    const tourKickerEl = document.getElementById('tour-kicker');
    const tourNavEl = document.getElementById('tour-nav');
    const tourDotsEl = document.getElementById('tour-dots');
    const tourPrevBtn = document.getElementById('tour-prev');
    const tourNextBtn = document.getElementById('tour-next');
    const tourExitBtn = document.getElementById('tour-exit');

    const applyTourChapter = (idx) => {
      state.tourIndex = Math.max(0, Math.min(TOUR_CHAPTERS.length - 1, idx));
      const ch = TOUR_CHAPTERS[state.tourIndex];
      jumpToScale(ch.scale, ch.theta, ch.phi);

      state.solarChannel = ch.solarChannel;
      helioSystem.setSolarChannel(ch.solarChannel);
      document.querySelectorAll('[data-solar-ch]').forEach((b) =>
        b.setAttribute('aria-pressed', String(Number(b.dataset.solarCh) === ch.solarChannel))
      );

      Object.assign(state.layers, ch.layers);
      syncLayerUI();

      tourKickerEl.textContent = ch.kicker;
      tourKickerEl.hidden = false;
      placardTitleEl.textContent = ch.title;
      placardBodyEl.textContent = ch.body;
      placardMetaEl.textContent = ch.meta;
      tourNavEl.hidden = false;

      tourPrevBtn.disabled = state.tourIndex === 0;
      tourNextBtn.textContent = state.tourIndex === TOUR_CHAPTERS.length - 1 ? 'Explore Free' : 'Next →';
      tourDotsEl.innerHTML = TOUR_CHAPTERS.map((_, i) =>
        `<span class="tour-dot${i === state.tourIndex ? ' active' : ''}"></span>`
      ).join('');
    };

    const endTour = () => {
      state.tourActive = false;
      tourBtn.setAttribute('aria-pressed', 'false');
      tourKickerEl.hidden = true;
      tourNavEl.hidden = true;
      updatePlacard(null);
    };

    tourBtn.addEventListener('click', () => {
      if (state.tourActive) {
        endTour();
      } else {
        state.tourActive = true;
        tourBtn.setAttribute('aria-pressed', 'true');
        applyTourChapter(0);
      }
    });
    tourPrevBtn.addEventListener('click', () => applyTourChapter(state.tourIndex - 1));
    tourNextBtn.addEventListener('click', () => {
      if (state.tourIndex >= TOUR_CHAPTERS.length - 1) {
        endTour();
      } else {
        applyTourChapter(state.tourIndex + 1);
      }
    });
    tourExitBtn.addEventListener('click', endTour);
    window.addEventListener('keydown', (e) => {
      if (!state.tourActive) return;
      if (e.key === 'ArrowRight') applyTourChapter(state.tourIndex + 1);
      else if (e.key === 'ArrowLeft') applyTourChapter(state.tourIndex - 1);
      else if (e.key === 'Escape') endTour();
    });

    document.getElementById('open-provenance').addEventListener('click', () => {
      drawerEl.hidden = false;
      drawerEl.setAttribute('aria-hidden', 'false');
    });
    document.getElementById('close-provenance').addEventListener('click', () => {
      drawerEl.hidden = true;
      drawerEl.setAttribute('aria-hidden', 'true');
    });
    drawerEl.addEventListener('click', (e) => {
      if (e.target === drawerEl) {
        drawerEl.hidden = true;
        drawerEl.setAttribute('aria-hidden', 'true');
      }
    });

    // -----------------------------------------------------------------------
    // Pointer Orbit & Continuous Wheel Zoom-Out
    // -----------------------------------------------------------------------
    const dom = renderer.domElement;
    dom.addEventListener('pointerdown', (e) => {
      state.isDragging = true;
      state.lastPointerX = e.clientX;
      state.lastPointerY = e.clientY;
      dom.setPointerCapture(e.pointerId);
    });
    dom.addEventListener('pointermove', (e) => {
      if (!state.isDragging) return;
      const dx = e.clientX - state.lastPointerX;
      const dy = e.clientY - state.lastPointerY;
      state.lastPointerX = e.clientX;
      state.lastPointerY = e.clientY;
      state.targetTheta -= dx * 0.0052;
      state.targetPhi = Math.max(0.16, Math.min(Math.PI - 0.16, state.targetPhi - dy * 0.0052));
    });
    const endDrag = () => { state.isDragging = false; };
    dom.addEventListener('pointerup', endDrag);
    dom.addEventListener('pointercancel', endDrag);

    // Scrolling out smoothly zooms continuously from Earth -> Magnetosphere -> Heliosphere -> Sun!
    dom.addEventListener('wheel', (e) => {
      e.preventDefault();
      state.targetScale = Math.max(0, Math.min(1, state.targetScale + e.deltaY * 0.00038));
      scaleSliderEl.value = String(Math.round(state.targetScale * 1000));
    }, { passive: false });

    window.addEventListener('resize', () => {
      camera.aspect = window.innerWidth / window.innerHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(window.innerWidth, window.innerHeight);
    });

    syncLayerUI();
    loadingEl.classList.add('hidden');
    setTimeout(() => { loadingEl.hidden = true; }, 450);

    // -----------------------------------------------------------------------
    // Render Loop
    // -----------------------------------------------------------------------
    let lastTime = performance.now();
    function animate(now) {
      requestAnimationFrame(animate);
      const dt = Math.min(0.05, (now - lastTime) / 1000);
      lastTime = now;
      const elapsed = now * 0.001;

      if (state.autoRotate && !state.isDragging) {
        // Gentle orbital drift, slower in heliosphere overview so Sun-Earth bridge stays framed
        const driftRate = state.activeRegime === 'heliosphere' ? 0.008 : 0.036;
        state.targetTheta += dt * driftRate;
      }

      const ease = 1 - Math.exp(-dt * 5.2);
      state.camTheta += (state.targetTheta - state.camTheta) * ease;
      state.camPhi += (state.targetPhi - state.camPhi) * ease;
      state.scaleProgress += (state.targetScale - state.scaleProgress) * ease;

      const rig = evaluateCameraRig(state.scaleProgress, state.camTheta, state.camPhi, camera.aspect);
      camera.position.copy(rig.camPos);
      camera.lookAt(rig.lookAt);

      // Regime transitions: update active scale stop highlight, dock context, and placard
      if (rig.regime !== state.activeRegime) {
        state.activeRegime = rig.regime;
        document.querySelectorAll('[data-scale-stop]').forEach((b) =>
          b.setAttribute('aria-pressed', String(b.dataset.scaleStop === rig.regime))
        );
        const isSun = rig.regime === 'sun';
        earthDockEl.hidden = isSun;
        sunDockEl.hidden = !isSun;
        if (!state.tourActive) updatePlacard(null);
      }

      // Smooth Earth shader uniforms
      const u = earthMat.uniforms;
      u.uTime.value = elapsed;
      u.uDrainAmount.value += (state.drainTarget - u.uDrainAmount.value) * ease;
      u.uGravityAmount.value += (state.gravityTarget - u.uGravityAmount.value) * ease;
      u.uMagAmount.value += (state.magTarget - u.uMagAmount.value) * ease;
      u.uGeoidExaggeration.value += (state.geoidTarget - u.uGeoidExaggeration.value) * ease;

      fieldCage.userData.material.uniforms.uTime.value = elapsed;
      for (const m of auroraOvals.userData.materials) m.uniforms.uTime.value = elapsed;
      quakesPoints.userData.material.uniforms.uTime.value = elapsed;

      if (windFlow.mesh.visible && state.scaleProgress < 0.45) windFlow.update(dt);
      if (oceanFlow.mesh.visible && state.scaleProgress < 0.45) oceanFlow.update(dt);

      // Update Magnetosphere, Heliosphere (PUNCH/LASCO/CME), and Magnetic Sun (SDO)
      helioSystem.update(dt, elapsed, state.scaleProgress, camera);

      // Live honest scale readout
      scaleKmEl.textContent = rig.primaryReadout;
      scaleReEl.textContent = rig.secondaryReadout;
      scaleHonestyEl.textContent = rig.honestyText;

      renderer.render(scene, camera);
    }
    requestAnimationFrame(animate);
  } catch (err) {
    console.error(err);
    loadingMsgEl.textContent = `Could not initialize 3D Earth–Sun system: ${err.message}`;
  }
}

init();
