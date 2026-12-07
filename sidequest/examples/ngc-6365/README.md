# NGC 6365 / Arp 30 in Euclid infrared and visible light

![NGC 6365 / Arp 30 in Euclid DR1-Foundation, version B](NGC6365-Euclid-B-native-800x1000.png)

NGC 6365 is an overlapping pair in Draco. A thin disk crosses the arms of a more face-on spiral. Euclid VIS resolves fine structure through the overlap, and the near-infrared bands contribute color. A physical interaction and the origin of any faint structures require additional evidence. The earlier Gran Telescopio Canarias / HiPERCAM portrait is the prior-art benchmark. Its exact observing dates and program remain unverified. [GTC portrait](https://www.gtc.iac.es/multimedia/media/GTC_Arp30.jpg) · [Prior-art and coverage receipt](../../scout/ngc-6365.md)

## Images

| File | Frame |
| --- | --- |
| [Native 16-bit PNG](NGC6365-Euclid-B-native-800x1000.png) · [Native 16-bit TIFF](NGC6365-Euclid-B-native-800x1000.tiff) | 800 × 1000 at 0.1″/pixel, 80″ × 100″ |
| [Presentation PNG](NGC6365-Euclid-B-presentation-3200x4000.png) | 3200 × 4000, 4× Mitchell upscale of the native master |
| [Wide Euclid PNG](NGC6365-Euclid-B-wide-2700.png) | 2700 × 2700 at 0.1″/pixel, 4.5′ × 4.5′ |
| [Matched Pan-STARRS1 / Euclid comparison](NGC6365-PanSTARRS1-Euclid-comparison.jpg) | Same 4.5′ field, center, orientation and display scale on both sides |

## Edit in Lightfield

[Open the project folder](lightfield-project). Its root manifest follows `lightfield.project.v1`, with three aligned, pre-balanced RGB FITS files and a separate VIS display-luminance FITS. In the current [Lightfield editor](https://junovhs.github.io/gravscope/lightfield/), choose **Open FITS** and select `base_r.fits.gz`, `base_g.fits.gz`, and `base_b.fits.gz` in order. The live editor applies its own import balance. The archived bundle manifest records the pre-balanced starting point. The folder also contains the original VIS, RMS, and flag cutouts and a separate display-repair mask. [Bundle format](../../../docs/lightfield-project-bundle.md)

## Processing receipt

- The wide field uses the requested J2000 center (260.6821°, +62.1700°). The tight crop is centered at (260.68236846°, +62.17000533°). The source is Euclid DR1-Foundation Wide MER tile **102156621**. Visits **3242** and **3261** contributed on 2024-08-17 and 2024-08-18 UTC. At the requested center, the detector polygons show three I_E exposures totaling 1210.56 s and two exposures in each of Y_E, J_E, and H_E totaling 174.49 s per band. The second visit contributes near the wide field edge. **98.86%** of that field has usable weight in all four Euclid bands. [Euclid MER data DOI](https://doi.org/10.26131/IRSA683)
- Version B uses native VIS luminance. WISHES z plus NISP J/H map to red, CFIS r plus NISP Y map to green, and WISHES g maps to blue. Science, RMS, and flag planes were checked on the common MER grid. The display grade removes a clipped residual sky pedestal after the MER subtraction, uses FITS AB zeropoints, balances chroma at coarser resolution, and applies Lightfield's highlight-compressed asinh tone curve. The Pan-STARRS1 comparison uses g/r/z stacks from skycell 2487.058 reprojected to the matching Euclid view. The plate compares image detail across distinct passbands. [MER documentation](https://euclid.esac.esa.int/dr/dr1/dpdd/merdpd/dpcards/mer_bksmosaic.html) · [Pan-STARRS1 service](https://outerspace.stsci.edu/spaces/PANSTARRS/pages/298812251/PS1%2BImage%2BCutout%2BService)
- Saturated Euclid star cores were filled for display using bounded interpolation from valid VIS wings. The repair fills 187 native portrait pixels at two stars, and 2,558 pixels at eight stars in the wide view. A feathered reduction in false chroma suppresses the neon rings. The bright comparison star also has local display infill and chroma reduction on the Pan-STARRS1 side. Inferred values are excluded from the original VIS FITS and its quality maps. Native 16-bit PNG and TIFF RGB samples match exactly. [Wide repair mask](display-repair-mask-wide.fits.gz) · [Native mask and editable FITS](lightfield-project) · [Product IDs, exposure layers, grading settings, and checksums](provenance.json)

This work has made use of the Data Release (DR1) data from the Euclid mission of the European Space Agency (ESA). Data from the Euclid Consortium and NASA/IPAC IRSA, Subaru HSC/WISHES, CFHT MegaCam/CFIS, and Pan-STARRS1. Image processing by Gravscope using Lightfield. Prior portrait credit goes to Gran Telescopio Canarias / HiPERCAM.
