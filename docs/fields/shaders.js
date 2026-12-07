/**
 * Museum-grade GLSL shaders for Earth surface, day/night terminator,
 * ocean-drained GEBCO/ETOPO1 seafloor, GOCO2025s hidden gravity veil,
 * IGRF-14 South Atlantic Anomaly overlay, and Rayleigh atmosphere limb.
 */

export const EARTH_VERTEX_SHADER = /* glsl */ `
  uniform sampler2D uGravityMap;
  uniform float uGravityAmount;
  uniform float uGeoidExaggeration;

  varying vec2 vUv;
  varying vec3 vNormalWorld;
  varying vec3 vPositionWorld;
  varying vec3 vNormalLocal;

  void main() {
    vUv = uv;
    vNormalLocal = normal;

    // Subtle, scientifically honest optional radial geoid relief when Gravity layer is active
    float geoidNorm = texture2D(uGravityMap, uv).r; // 0..1 mapped from -110m..+90m
    float geoidCentered = (geoidNorm - 0.55) * 2.0; // ~ -1..+1
    vec3 displaced = position + normal * (geoidCentered * 0.032 * uGravityAmount * uGeoidExaggeration);

    vec4 worldPos = modelMatrix * vec4(displaced, 1.0);
    vPositionWorld = worldPos.xyz;
    vNormalWorld = normalize(mat3(modelMatrix) * normal);

    gl_Position = projectionMatrix * viewMatrix * worldPos;
  }
`;

export const EARTH_FRAGMENT_SHADER = /* glsl */ `
  uniform sampler2D uDayMap;
  uniform sampler2D uNightMap;
  uniform sampler2D uBathyMap;
  uniform sampler2D uElevMap;
  uniform sampler2D uGravityMap;
  uniform sampler2D uMagMap;

  uniform vec3 uSunDir;
  uniform float uDrainAmount;
  uniform float uGravityAmount;
  uniform float uMagAmount;
  uniform float uTime;

  varying vec2 vUv;
  varying vec3 vNormalWorld;
  varying vec3 vPositionWorld;
  varying vec3 vNormalLocal;

  // Restrained, museum-grade diverging palette for real GOCO2025s gravity anomalies
  // Deficit (-1): deep sapphire-indigo -> Neutral (0): transparent slate -> Excess (+1): luminous amber-gold
  vec3 gravityPalette(float t) {
    vec3 lowCol = vec3(0.18, 0.38, 0.92);
    vec3 midCol = vec3(0.06, 0.09, 0.16);
    vec3 highCol = vec3(0.98, 0.72, 0.30);
    if (t < 0.5) {
      return mix(lowCol, midCol, smoothstep(0.0, 0.5, t));
    }
    return mix(midCol, highCol, smoothstep(0.5, 1.0, t));
  }

  void main() {
    vec3 N = normalize(vNormalWorld);
    vec3 V = normalize(cameraPosition - vPositionWorld);
    vec3 L = normalize(uSunDir);

    float ndotl = dot(N, L);
    float dayFactor = smoothstep(-0.18, 0.24, ndotl);
    float twilight = smoothstep(-0.24, 0.04, ndotl) * (1.0 - smoothstep(0.04, 0.28, ndotl));

    vec3 dayCol = texture2D(uDayMap, vUv).rgb;
    vec3 nightCol = texture2D(uNightMap, vUv).rgb;
    vec3 bathyCol = texture2D(uBathyMap, vUv).rgb;
    vec3 elevSample = texture2D(uElevMap, vUv).rgb; // R=elev, G=oceanDepth, B=slope

    float oceanDepth = elevSample.g;
    float slope = elevSample.b;
    float isOcean = smoothstep(0.015, 0.07, oceanDepth);

    // Subtle ocean specular glint on sunlit water (fades out when oceans are drained)
    vec3 H = normalize(L + V);
    float spec = pow(max(dot(N, H), 0.0), 42.0) * isOcean * (1.0 - uDrainAmount) * dayFactor * 0.28;

    // Day-side surface with velvety contrast + twilight indigo/amber scatter
    vec3 litDay = dayCol * (0.14 + 0.94 * max(ndotl, 0.0)) + vec3(0.75, 0.88, 1.0) * spec;
    // Night-side VIIRS Black Marble city lights in warm amber-gold
    vec3 cityGlow = pow(nightCol, vec3(1.18)) * vec3(1.18, 0.96, 0.72) * 1.45;
    vec3 darkEarth = dayCol * 0.045 + cityGlow * (1.0 - 0.65 * uDrainAmount);

    vec3 baseColor = mix(darkEarth, litDay, dayFactor);
    baseColor += vec3(0.28, 0.14, 0.08) * twilight * 0.35;

    // -----------------------------------------------------------------------
    // Ocean-Drained Earth (GEBCO + ETOPO1 bathymetry & mid-ocean ridges)
    // -----------------------------------------------------------------------
    if (uDrainAmount > 0.001) {
      // Sculpt seafloor: deep abyssal trenches in rich cobalt-obsidian, ridges in crisp pale cyan-silver
      float ridge = pow(slope, 0.72);
      vec3 abyss = mix(vec3(0.02, 0.05, 0.12), vec3(0.07, 0.18, 0.32), 1.0 - oceanDepth);
      vec3 drainedSea = mix(abyss, bathyCol * vec3(0.58, 0.80, 0.98), 0.58);
      drainedSea += vec3(0.32, 0.78, 0.96) * ridge * 0.85 * isOcean;

      // Darken continents into matte slate relief so the drained seafloor is the star
      vec3 drainedLand = mix(dayCol * 0.32, vec3(0.14, 0.16, 0.20) + slope * 0.24, 0.62);
      vec3 drainedTotal = mix(drainedLand, drainedSea, isOcean);
      float softLight = 0.44 + 0.66 * max(ndotl, 0.0);
      drainedTotal *= softLight;

      baseColor = mix(baseColor, drainedTotal, uDrainAmount);
    }

    // -----------------------------------------------------------------------
    // Hidden Gravity Field Veil (ESA GOCE + NASA GRACE GOCO2025s)
    // -----------------------------------------------------------------------
    if (uGravityAmount > 0.001) {
      vec3 gravSample = texture2D(uGravityMap, vUv).rgb; // R=geoid, G=free-air anomaly, B=|anom|
      float geoidT = gravSample.r;
      float anomT = gravSample.g;
      float anomMag = gravSample.b;

      // Smooth regional veil respecting satellite gravity resolution hierarchy
      float combinedT = mix(geoidT, anomT, 0.38);
      vec3 gCol = gravityPalette(combinedT);
      float veilStrength = (0.30 + 0.54 * smoothstep(0.06, 0.68, abs(combinedT - 0.5) * 2.0 + anomMag * 0.40)) * uGravityAmount;

      baseColor = mix(baseColor, gCol * (0.68 + 0.42 * max(ndotl, 0.0)), veilStrength);
    }

    // -----------------------------------------------------------------------
    // IGRF-14 Surface Magnetic Intensity & South Atlantic Anomaly (SAA)
    // -----------------------------------------------------------------------
    if (uMagAmount > 0.001) {
      vec3 magSample = texture2D(uMagMap, vUv).rgb; // R=|B|, G=SAA weakness mask
      float saa = smoothstep(0.06, 0.92, magSample.g);
      if (saa > 0.01) {
        float pulse = 0.88 + 0.12 * sin(uTime * 1.6);
        vec3 saaCol = mix(vec3(0.55, 0.14, 0.32), vec3(0.98, 0.32, 0.52), saa);
        baseColor = mix(baseColor, saaCol, saa * 0.46 * uMagAmount * pulse);
      }
    }

    // Subtle atmospheric Fresnel rim on the planet surface itself
    float fresnel = pow(1.0 - max(dot(N, V), 0.0), 3.4);
    vec3 rimCol = mix(vec3(0.08, 0.22, 0.52), vec3(0.36, 0.68, 1.0), dayFactor);
    baseColor += rimCol * fresnel * (0.48 - 0.18 * uDrainAmount);

    gl_FragColor = vec4(baseColor, 1.0);
  }
`;

export const ATMOSPHERE_VERTEX_SHADER = /* glsl */ `
  varying vec3 vNormalWorld;
  varying vec3 vPositionWorld;
  void main() {
    vec4 wp = modelMatrix * vec4(position, 1.0);
    vPositionWorld = wp.xyz;
    vNormalWorld = normalize(mat3(modelMatrix) * normal);
    gl_Position = projectionMatrix * viewMatrix * wp;
  }
`;

export const ATMOSPHERE_FRAGMENT_SHADER = /* glsl */ `
  uniform vec3 uSunDir;
  uniform float uOpacity;
  varying vec3 vNormalWorld;
  varying vec3 vPositionWorld;

  void main() {
    vec3 N = normalize(vNormalWorld);
    vec3 V = normalize(cameraPosition - vPositionWorld);
    vec3 L = normalize(uSunDir);

    // Back-side halo intensity peaks softly just outside the limb
    float rim = pow(clamp(0.68 - dot(N, V), 0.0, 1.0), 3.6);
    float sunSide = smoothstep(-0.35, 0.45, dot(N, L));
    vec3 dayGlow = vec3(0.34, 0.68, 1.0);
    vec3 nightGlow = vec3(0.06, 0.16, 0.38);
    vec3 col = mix(nightGlow, dayGlow, sunSide);

    gl_FragColor = vec4(col * 1.15, rim * (0.28 + 0.65 * sunSide) * uOpacity);
  }
`;
