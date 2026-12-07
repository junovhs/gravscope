/**
 * Real-data spherical streamline animator for:
 *  - NOAA NCEP GDAS global atmospheric winds (wind_gdas.json)
 *  - NASA JPL OSCAR global ocean surface currents (ocean_oscar.json)
 *
 * Uses bilinear interpolation on the real (u, v) velocity grids to advect
 * thousands of smooth, tapered vector trails on the 3D sphere at 60fps.
 */
import * as THREE from './vendor/three.module.min.js';
import { latLonToVec3 } from './igrf.js';

class VectorGrid {
  constructor(data) {
    this.nx = data.nx;
    this.ny = data.ny;
    this.lonMin = data.lon_min;
    this.lonMax = data.lon_max;
    this.latMin = data.lat_min;
    this.latMax = data.lat_max;
    this.scale = data.scale;
    this.maxSpeed = data.max_speed || 1.0;
    this.u = data.u;
    this.v = data.v;
  }

  sample(latDeg, lonDeg) {
    if (latDeg < this.latMin || latDeg > this.latMax) return [0, 0, 0];
    let lon = ((lonDeg + 180) % 360 + 360) % 360 - 180;
    const fx = ((lon - this.lonMin) / (this.lonMax - this.lonMin)) * (this.nx - 1);
    const fy = ((latDeg - this.latMin) / (this.latMax - this.latMin)) * (this.ny - 1);

    const x0 = Math.max(0, Math.min(this.nx - 1, Math.floor(fx)));
    const y0 = Math.max(0, Math.min(this.ny - 1, Math.floor(fy)));
    const x1 = (x0 + 1) % this.nx;
    const y1 = Math.min(this.ny - 1, y0 + 1);
    const tx = fx - x0;
    const ty = fy - y0;

    const idx00 = y0 * this.nx + x0;
    const idx10 = y0 * this.nx + x1;
    const idx01 = y1 * this.nx + x0;
    const idx11 = y1 * this.nx + x1;

    const u0 = this.u[idx00] * (1 - tx) + this.u[idx10] * tx;
    const u1 = this.u[idx01] * (1 - tx) + this.u[idx11] * tx;
    const v0 = this.v[idx00] * (1 - tx) + this.v[idx10] * tx;
    const v1 = this.v[idx01] * (1 - tx) + this.v[idx11] * tx;

    const u = (u0 * (1 - ty) + u1 * ty) * this.scale;
    const v = (v0 * (1 - ty) + v1 * ty) * this.scale;
    return [u, v, Math.hypot(u, v)];
  }
}

export class SphericalStreamlineLayer {
  constructor(gridData, options) {
    this.grid = new VectorGrid(gridData);
    this.radius = options.radius || 1.012;
    this.particleCount = options.particleCount || 950;
    this.trailLength = options.trailLength || 10;
    this.speedScale = options.speedScale || 0.25;
    this.minSpeed = options.minSpeed || 0.05;
    this.palette = options.palette; // (normSpeed) => [r, g, b]

    // Pre-collect valid non-zero seed cells so ocean particles spawn strictly in water!
    this.validSeeds = [];
    for (let j = 0; j < this.grid.ny; j++) {
      const lat = this.grid.latMin + (j / (this.grid.ny - 1)) * (this.grid.latMax - this.grid.latMin);
      for (let i = 0; i < this.grid.nx; i++) {
        const idx = j * this.grid.nx + i;
        const sp = Math.hypot(this.grid.u[idx], this.grid.v[idx]) * this.grid.scale;
        if (sp >= this.minSpeed) {
          const lon = this.grid.lonMin + (i / (this.grid.nx - 1)) * (this.grid.lonMax - this.grid.lonMin);
          this.validSeeds.push([lat, lon]);
        }
      }
    }

    // Each particle has a trail of `trailLength` vertices -> (trailLength - 1) line segments
    this.segmentsPerParticle = this.trailLength - 1;
    const totalVertices = this.particleCount * this.segmentsPerParticle * 2;
    this.positions = new Float32Array(totalVertices * 3);
    this.colors = new Float32Array(totalVertices * 3);

    this.particles = [];
    for (let p = 0; p < this.particleCount; p++) {
      const particle = {
        lat: 0,
        lon: 0,
        age: Math.floor(Math.random() * 80),
        maxAge: 55 + Math.floor(Math.random() * 65),
        trail: new Float32Array(this.trailLength * 3),
        speeds: new Float32Array(this.trailLength),
      };
      this._respawn(particle);
      this.particles.push(particle);
    }

    const geom = new THREE.BufferGeometry();
    geom.setAttribute('position', new THREE.BufferAttribute(this.positions, 3));
    geom.setAttribute('color', new THREE.BufferAttribute(this.colors, 3));

    const mat = new THREE.LineBasicMaterial({
      vertexColors: true,
      transparent: true,
      opacity: options.opacity ?? 0.85,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    });

    this.mesh = new THREE.LineSegments(geom, mat);
    this.mesh.frustumCulled = false;

    // Warm up trails so frame 0 already shows graceful streamlines
    for (let w = 0; w < this.trailLength; w++) {
      this.update(0.016);
    }
  }

  _respawn(p) {
    if (this.validSeeds.length > 0) {
      const pick = this.validSeeds[Math.floor(Math.random() * this.validSeeds.length)];
      p.lat = pick[0] + (Math.random() - 0.5) * 2.2;
      p.lon = pick[1] + (Math.random() - 0.5) * 2.2;
    } else {
      p.lat = (Math.random() - 0.5) * 140;
      p.lon = (Math.random() - 0.5) * 360;
    }
    p.age = 0;
    const [x, y, z] = latLonToVec3(p.lat, p.lon, this.radius);
    for (let k = 0; k < this.trailLength; k++) {
      p.trail[k * 3] = x;
      p.trail[k * 3 + 1] = y;
      p.trail[k * 3 + 2] = z;
      p.speeds[k] = 0;
    }
  }

  update(dt) {
    const step = Math.min(dt, 0.05) * this.speedScale;
    const posArr = this.positions;
    const colArr = this.colors;
    const segs = this.segmentsPerParticle;
    const maxSp = this.grid.maxSpeed;

    for (let i = 0; i < this.particleCount; i++) {
      const p = this.particles[i];
      p.age++;
      const [u, v, speed] = this.grid.sample(p.lat, p.lon);

      if (p.age > p.maxAge || speed < this.minSpeed * 0.45 || Math.abs(p.lat) > 84) {
        this._respawn(p);
      } else {
        const cosLat = Math.max(0.18, Math.cos((p.lat * Math.PI) / 180));
        p.lon += (u / cosLat) * step;
        p.lat += v * step;
        if (p.lon > 180) p.lon -= 360;
        if (p.lon < -180) p.lon += 360;

        // Shift trail back
        for (let k = this.trailLength - 1; k > 0; k--) {
          p.trail[k * 3] = p.trail[(k - 1) * 3];
          p.trail[k * 3 + 1] = p.trail[(k - 1) * 3 + 1];
          p.trail[k * 3 + 2] = p.trail[(k - 1) * 3 + 2];
          p.speeds[k] = p.speeds[k - 1];
        }
        const [nx, ny, nz] = latLonToVec3(p.lat, p.lon, this.radius);
        p.trail[0] = nx;
        p.trail[1] = ny;
        p.trail[2] = nz;
        p.speeds[0] = speed;
      }

      // Smooth fade-in and fade-out over particle life
      const lifeFade = Math.min(1.0, p.age / 10.0) * Math.min(1.0, (p.maxAge - p.age) / 14.0);
      const baseVertex = i * segs * 2;

      for (let s = 0; s < segs; s++) {
        const vi = (baseVertex + s * 2) * 3;
        const a = s * 3;
        const b = (s + 1) * 3;

        posArr[vi] = p.trail[a];
        posArr[vi + 1] = p.trail[a + 1];
        posArr[vi + 2] = p.trail[a + 2];
        posArr[vi + 3] = p.trail[b];
        posArr[vi + 4] = p.trail[b + 1];
        posArr[vi + 5] = p.trail[b + 2];

        const normSp = Math.min(1.0, p.speeds[s] / (maxSp * 0.65));
        const [cr, cg, cb] = this.palette(normSp);
        const taperA = Math.pow(1.0 - s / segs, 1.35) * lifeFade;
        const taperB = Math.pow(1.0 - (s + 1) / segs, 1.35) * lifeFade;

        colArr[vi] = cr * taperA;
        colArr[vi + 1] = cg * taperA;
        colArr[vi + 2] = cb * taperA;
        colArr[vi + 3] = cr * taperB;
        colArr[vi + 4] = cg * taperB;
        colArr[vi + 5] = cb * taperB;
      }
    }

    this.mesh.geometry.attributes.position.needsUpdate = true;
    this.mesh.geometry.attributes.color.needsUpdate = true;
  }
}
