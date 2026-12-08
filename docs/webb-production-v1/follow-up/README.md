# Four-object Webb follow-up

[View the inspection strips and evidence on the site](https://junovhs.github.io/gravscope/webb-production-v1/follow-up/).

[Download the four-page inspection report (PDF)](Gravscope-four-object-follow-up.pdf).

Two targets are already published ring systems. Neither of the other two has evidence here for a separately higher-redshift arc or ring. The remaining cases are unconfirmed, not rejected by appearance.

Individual calibrated NIRCam science bands and weights were obtained from the DAWN/GriZli mosaics at 0.05″ per pixel. An individual-band image is not a detector-native exposure. Coverage and tile provenance are recorded below. Each native panel is independently stretched for inspection, not direct color comparison. The residual is a core-scaled difference after approximate Gaussian PSF matching; it is not a full foreground model, lens fit or redshift map.

## Rank #47 · Published collisional ring · UDS 35606 / 35616

The 1.00″–1.30″ annulus is 0.46 mag bluer in F150W−F444W than the host core (0.97 vs 1.43 AB), but is redder than the Bullet (0.78). Annular flux includes other light. Published ring Hα has velocities +91.8 ± 6.6 and −66.8 ± 11.1 km/s relative to the host, not a separately higher-redshift ring.

The cutout center is 0.144″ from Khoram et al.’s Bullet, at z ≈ 1.61. SIMBAD identifies the central UDS galaxy; NED lists UDS:[SWM2014] 35616 at z = 1.61. ASTRODEEP PRIMER-UDS IDs 88797 and 88996 report zspec 1.608 and 1.610. Their matching photo-z values are not independent. DAWN has a grade-3 z = 1.6062 spectrum near the center. The exact system and imaging are published.

[Khoram et al. Table 1 and Figure 1](https://arxiv.org/html/2509.12308#S2) · [Resolved Hα kinematics](https://arxiv.org/html/2509.12308#S4.SS1) · [ASTRODEEP PRIMER-UDS](https://vizier.cfa.harvard.edu/viz-bin/VizieR?-source=J/A+A/691/A240/primerup)

![Four-band observed strip](rank-47-native.png)

![Core-scaled color diagnostic](rank-47-residual.png)

## Rank #09 · No published lens or ring identification found

In fixed matched-PSF apertures, F150W−F277W is 0.550 mag in the core, 0.415 east and 0.430 west. The east is 0.135 mag bluer than the core but only 0.015 mag bluer than the mirrored west sector, which is brighter in all four filters. The aperture test does not isolate a distinct east-only color or a higher-redshift arc.

SIMBAD COSMOS2015 542612 and NED SDSS J100049.64+020724.7 match the center. The Khostovan compilation gives DESI zspec = 0.60041 at 0.052″; COSMOS2020 Classic EAZY gives zphot = 0.5969 [0.5911, 0.6071]. COSMOS2025 ID 139408 has no other segmented source within 2.96″. The ASTRODEEP PRIMER-COSMOS cone returned no row within 7″; that does not establish a coverage gap. There is no separate arc redshift. No matching published lens/ring classification surfaced in named searches; nearest COWLS and Dima rows are 88.1″ and 312.5″.

[COSMOS spectroscopy compilation](https://github.com/cosmosastro/speczcompilation) · [NED source](https://ned.ipac.caltech.edu/byname?objname=SDSS%20J100049.64%2B020724.7) · [COSMOS2020 release](https://www.ipac.caltech.edu/doi/10.26131/IRSA564)

![Four-band observed strip](rank-09-native.png)

![Core-scaled color diagnostic](rank-09-residual.png)

## Rank #51 · Blue annulus measured; origin unresolved

The 0.37″–0.66″ annulus is 0.44 mag bluer than the central 0.20″ aperture in F150W−F444W (0.804 vs 1.241 AB). Tested aperture and approximate PSF choices gave 0.36–0.48 mag. The contrast is localized on ring scales, but color is not redshift and annuli mix light along the line of sight.

SIMBAD COSMOS2015 519642 and NED COSMOS 1168048 coincide. Their older z ≈ 1.35 estimates are photometric, not spectra. COSMOS2020 Farmer gives LePhare zphot 1.4397 and EAZY 1.4873. COSMOS2025 matches ID 180013 and finds no other centroid within 2.32″. ASTRODEEP PRIMER-COSMOS and DAWN NIRSpec returned no nearby entries. One matched PRIMUS prism estimate, z = 0.61056, is flagged 1 (50% compilation confidence) and conflicts with the photo-z estimates. No secure spectrum resolves that discrepancy. No published lens/ring classification found; nearest LensCat row is 42.0″. No ring redshift.

[COSMOS2020 release](https://www.ipac.caltech.edu/doi/10.26131/IRSA564) · [COSMOS2025 catalog paper](https://doi.org/10.1051/0004-6361/202555799) · [NED source](https://ned.ipac.caltech.edu/byname?objname=COSMOS%201168048) · [COSMOS spectroscopic compilation](https://github.com/cosmosastro/speczcompilation)

![Four-band observed strip](rank-51-native.png)

![Core-scaled color diagnostic](rank-51-residual.png)

## Rank #65 · Published barred ring galaxy · zCOSMOS 831775

The outer annulus is 0.39 mag bluer than the core in F150W−F444W and 0.41 mag bluer in F150W−F277W, after excluding the northeastern catalog source. The annulus includes disk light. The northeastern source is not established as the ring and has no spectrum; its template photo-z choices span 0.225–0.426.

Central zCOSMOS spectroscopy gives z = 0.3803; SIMBAD and NED match the same galaxy. ASTRODEEP core 58910 reports z ≈ 0.383 and COSMOS2020 Farmer LePhare gives 0.3825. Pérez et al. classified this exact object as a barred ring galaxy, measured a 6.2 kpc outer ring, and published its HST/ACS F814W stamp. No published strong-lens or collisional-ring classification was established.

[Pérez et al. Table 2](https://www.aanda.org/articles/aa/pdf/2012/04/aa18396-11.pdf#page=5) · [Exact labelled Figure A.2 stamp](https://arxiv.org/pdf/1202.1929#page=16) · [NED redshift record](https://ned.ipac.caltech.edu/cgi-bin/datasearch?objname=SDSS+J100022.37%2B021915.0&search_type=Redshifts&of=ascii_tab)

![Four-band observed strip](rank-65-native.png)

![Core-scaled color diagnostic](rank-65-residual.png)
