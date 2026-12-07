/**
 * 6-Chapter Museum Guided Story Tour: "From Solar Flare to Aurora"
 * Smoothly choreographs cosmic scale, orbital camera angles, SDO solar channels,
 * and Earth's invisible field layers using 100% real public scientific data.
 */

export const TOUR_CHAPTERS = [
  {
    kicker: 'Chapter 1 of 6 · The Magnetic Sun',
    title: 'Twisted Polarity on the Solar Surface',
    body: 'Every aurora on Earth starts 150 million km away on the Sun. Here, NASA’s SDO HMI magnetogram reveals opposite magnetic polarities—amber and sapphire—shearing and tangling inside active sunspot groups until their magnetic field lines snap.',
    meta: 'NASA SDO HMI Photospheric Magnetogram · True 1:1 Solar Scale',
    scale: 0.96,
    theta: 2.82,
    phi: 1.42,
    solarChannel: 2, // HMI Magnetogram
    layers: { magnetic: true, flow: false, tectonics: false, gravity: false },
  },
  {
    kicker: 'Chapter 2 of 6 · The Eruptive Corona',
    title: '600,000 K Plasma Loops & Solar Eruptions',
    body: 'Switching to NASA SDO AIA 171 Å extreme ultraviolet light exposes glowing arches of 600,000 K plasma tracing those magnetic fields. When magnetic reconnection releases that stored tension, a flare flashes and a billion-ton cloud of magnetized plasma erupts into space.',
    meta: 'NASA SDO AIA 171 Å · ESA/NASA SOHO LASCO C3 Outer Corona',
    scale: 0.94,
    theta: 2.55,
    phi: 1.32,
    solarChannel: 0, // AIA 171
    layers: { magnetic: true, flow: false, tectonics: false, gravity: false },
  },
  {
    kicker: 'Chapter 3 of 6 · Across 150 Million Kilometers',
    title: 'Riding the Solar Wind Across 1 AU',
    body: 'Zooming out onto our explicit logarithmic bridge, NASA’s PUNCH constellation reveals real polarized streamers of the Sun’s outer corona accelerating into the solar wind. Carried along the rotating Parker spiral, a coronal mass ejection crosses 23,480 Earth radii in 1 to 3 days.',
    meta: 'NASA PUNCH (Dec 2026 FITS) · Logarithmic 1 AU Bridge (149.6M km)',
    scale: 0.72,
    theta: 1.48,
    phi: 1.12,
    solarChannel: 0,
    layers: { magnetic: true, flow: false, tectonics: false, gravity: false },
  },
  {
    kicker: 'Chapter 4 of 6 · Impact at the Bow Shock',
    title: 'Earth’s Magnetic Shield Deflects the Storm',
    body: 'Arriving at over 500 km/s, the solar wind slams into Earth’s magnetic field. Real NOAA SWPC L1 spacecraft measurements set the Shue-1998 magnetopause standoff at ~12 Earth radii, compressing the sunlit shield and stretching the nightside into a vast teardrop magnetotail.',
    meta: 'NOAA SWPC L1 (DSCOVR/ACE) · Shue et al. (1998) · True 1:1 Magnetosphere Scale',
    scale: 0.44,
    theta: 1.32,
    phi: 1.24,
    solarChannel: 0,
    layers: { magnetic: true, flow: false, tectonics: false, gravity: false },
  },
  {
    kicker: 'Chapter 5 of 6 · Funneling to the Poles',
    title: 'How a Solar Storm Becomes an Aurora',
    body: 'Energy tapped from the solar wind surges down Earth’s real IGRF-14 magnetic field lines toward both magnetic poles. Where those electrons collide with upper-atmosphere oxygen at 100–250 km altitude, the sky ignites into the emerald-and-violet ovals mapped here by NOAA OVATION Prime.',
    meta: 'IAGA / NOAA NCEI IGRF-14 · NOAA SWPC OVATION Prime · True 1:1 Earth Scale',
    scale: 0.10,
    theta: 0.95,
    phi: 0.62, // High northern polar view of the auroral oval!
    solarChannel: 0,
    layers: { magnetic: true, flow: false, tectonics: false, gravity: false },
  },
  {
    kicker: 'Chapter 6 of 6 · The Living Planet Beneath',
    title: 'One Connected Physical Engine',
    body: 'Beneath that invisible magnetic shield, solar energy drives global atmospheric winds (NOAA GDAS) and ocean currents (NASA OSCAR) over a restless seafloor and uneven gravity field. Exit the tour anytime to toggle every layer and explore freely from crust to corona.',
    meta: 'NOAA NCEP GDAS · NASA JPL OSCAR · GEBCO · USGS · ESA GOCE & NASA GRACE',
    scale: 0.11,
    theta: 0.55,
    phi: 1.24,
    solarChannel: 0,
    layers: { magnetic: false, flow: true, tectonics: false, gravity: false },
  },
];
