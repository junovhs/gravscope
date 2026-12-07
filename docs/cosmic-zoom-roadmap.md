# Roadmap Spec: Continuous Cosmic Zoom (Earth → Solar System → Local Group)

> **Status:** Planned future epic (Ishoo plan: `Continuous Cosmic Zoom`, queued for later — implementation not started).
> **Target surface:** `docs/fields/` (expanding the shipped Earth–Sun 3D real-data visualizer).

---

## Vision

Expand `docs/fields/` into a **high-performance (60 FPS), museum-grade continuous 3D zoom** from Earth's invisible physical fields and orbital satellites all the way through the Solar System, Kuiper Belt, active spacecraft fleet, Gaia DR4 Local Bubble, and Milky Way out to the **Local Group (~10 million light-years)**—built strictly on real, verifiable public datasets with automatic zero-backend updates.

---

## 1. Automatic Data Updates (Zero Backend Server)

### Live Client-Side Feeds (Graceful Snapshot Fallback)
- **USGS Earthquakes:** Real-time M4.5+ 30-day GeoJSON (`earthquake.usgs.gov`), falling back seamlessly to `data/earthquakes.json`.
- **NOAA SWPC Space Weather:** Real-time L1 solar wind (`rtsw_wind_1m.json`), IMF (`rtsw_mag_1m.json`), planetary $K_p$, and OVATION Prime auroral oval (`ovation_aurora_latest.json`), falling back to pre-baked snapshots.
- **Live Earth-Orbiting Satellites:** Fetch public **CelesTrak** GP/TLE orbital elements and propagate real-time 3D orbits in-browser using vendored **`satellite.js`** (SGP4/SDP4)—featuring ISS, Hubble Space Telescope, ESA Swarm trio, GOES-16/18, and GPS constellations with click-to-inspect telemetry.

### Scheduled GitHub Actions Refresh
- Add a daily/periodic GitHub Actions workflow (`.github/workflows/refresh-fields-data.yml`) that runs `scripts/build_fields_data.py` to refresh non-CORS or heavy static assets directly into `docs/fields/data/`:
  - Latest **NASA SDO AIA/HMI** full-disk solar imagery.
  - Latest **NASA PUNCH** polarized corona/heliosphere FITS mosaic.
  - Optional **GOES/Himawari** full-disk cloud snapshot.
  - **JPL Horizons / SPICE** daily ephemerides for planets, major moons, and active deep-space missions.
- Re-runs `python scripts/build_fields_data.py --verify-only` on every run so `provenance.json` SHA-256 receipts stay permanently verified.

---

## 2. Staged 60-FPS Zoom Tiers

Use **floating-origin coordinates** and **explicit, transparently labeled logarithmic/staged scale transitions** so every regime renders without floating-point jitter while clearly communicating true cosmic distances.

### Tier 1 · Earth & Orbital Shell (`1–15 R⊕`)
- Already shipped: real-data Earth + IGRF-14 magnetic cage, OVATION aurorae, NCEP GDAS winds, JPL OSCAR ocean currents, GEBCO/ETOPO1 drained seafloor + USGS quakes, and GOCO2025s gravity field.
- **New:** Live GPU-instanced orbital satellites (`satellite.js` + CelesTrak TLEs) with click-to-inspect orbital altitude, inclination, speed, and mission placard.

### Tier 2 · Full Solar System, Kuiper Belt & Active Fleet (`0.01–170 AU`)
- **All 8 Planets & Major Moons:** Click any planet to smoothly orbit and inspect its real public maps & physical fields (e.g., **Mars** MOLA topography & MAVEN crustal magnetism, **Moon** LROC & GRAIL gravity, **Jupiter** Juno & **Io** Loki Patera thermal link).
- **Instanced Small-Body Belts:** Main Asteroid Belt & **Kuiper Belt** rendered via `THREE.InstancedMesh` driven by real **Minor Planet Center (MPC)** orbital elements.
- **Active Deep-Space Fleet:** Real-time heliocentric positions and trajectories (from **JPL Horizons / SPICE** ephemerides) for **Voyager 1 & 2, New Horizons, Parker Solar Probe, Solar Orbiter, Juno, JWST, Euclid, and Nancy Grace Roman**, each clickable for live distance in AU and light-time readout.

### Tier 3 · Local Bubble & Milky Way (`10 ly – 100,000 ly`)
- **Gaia DR4 3D Starfield:** GPU-instanced nearby stars colored by real $B_P - R_P$ color index and scaled by absolute magnitude.
- **3D Local Bubble Dust Shell:** Real **O'Neill / Edenhofer** 3D interstellar dust cavity surrounding the Solar System.
- **Milky Way Disk & Portal:** Real Galactic structure map with a clickable **Galactic Center portal** linking directly into Gravscope's 8K Galactic Center Lightfield piece (`/lightfield/`).

### Tier 4 · Local Group (`~100 kly – 10 Mly`)
- **Real 3D Galaxy Positions:** Driven by **McConnachie Local Group** and **Cosmicflows-4** catalogs showing the Milky Way, **Andromeda (M31)**, **Triangulum (M33)**, Large & Small Magellanic Clouds, and Local Group dwarf galaxies in true 3D space.
- **Extragalactic Deep-Dive Portals:** Clickable galaxy markers linking directly to Gravscope's extragalactic spotlights and deep dives (`/case-studies.html`, `/deep-dives/`).

---

## 3. Performance & UX Guardrails
- **60 FPS Budget:** Dynamically mount and dispose heavy geometries/textures by active zoom decade (`Tier 1..4`) so VRAM and draw calls remain tightly bounded.
- **GPU Instancing:** Use `THREE.InstancedMesh` / custom instanced point shaders for satellites, Asteroid/Kuiper Belt bodies, and Gaia DR4 stars.
- **Scale & Data Honesty:** Always label whether the current view is `True 1:1 Scale` or `Logarithmic Scale`, show live distance (`km` / `R⊕` / `AU` / `ly` / `Mly`) and light-travel time, and distinguish live feeds from daily snapshots and static catalogs in `provenance.json`.
- **Gate 0 Aesthetic:** Maintain velvety deep-space obsidian `#03050a`, restrained luminous palettes, crisp vector arcs, and quiet museum-placard UI across every zoom decade.
