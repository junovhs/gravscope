# Webb archive coverage for one spectroscopically resolved SLACS comparison

[Bolton et al. (2008), §V.1 and Tables 2 and 4](https://arxiv.org/html/0805.1931#S5.SS1), identify SDSS J1155+6237 (SDSS plate–MJD–fiber `0777-52320-501`) as a case where the spatially resolved emission-line source is not multiply imaged, even though Hubble imaging shows multiple features. This is a disposition for the published source, not all objects in the scene. The paper's 42 grade-X systems are a mixed category that includes weak or undetected background sources; none of the other 41 was promoted to a negative by grade alone.

[Bolton & Burles (2007), Tables 1 and 3 and Figure 2](https://arxiv.org/pdf/astro-ph/0703312#page=4), give the same spectroscopic identifier, foreground redshift 0.3751 and background redshift 0.6690. The [observation table](https://arxiv.org/pdf/astro-ph/0703312#page=6) records 2 × 900 s with Gemini GMOS-i in the [O III] 5007 line; it reports no successful lens model for those data. Figure 2 shows this comparison among the published emission-line maps; its caption flags a continuum discontinuity due to the IFU pseudo-slit overlap. The two papers report different rounded centers, separated by 0.364445″. Both printed positions were checked instead of silently selecting one.

| Printed coordinate (J2000) | CADC calibrated Webb product footprints containing point | Dima v1 Webb centers within 10″ | Nearest release center |
|---|---:|---:|---:|
| 2008 Table 4: 11:55:10.06 +62:37:22.4 | 0 | 0 | 4.712052° |
| 2007 Table 1: 11:55:10.09 +62:37:22.1 | 0 | 0 | 4.711995° |

The [CADC JWST archive](https://www4.cadc-ccda.hia-iha.nrc-cnrc.gc.ca/en/jwst/) returned valid VOTable responses for both exact-point queries. The known COSMOS control returned 521 calibrated product rows, 515 of type image. The entire checksummed [Dima v1 release metadata](https://zenodo.org/records/19147582) contained 614,015 centers and recovered the exact COSMOS control at zero separation, with 66 centers within 10″ of that control. This result does not rule out all possible Webb coverage elsewhere, especially off the exact points or absent from this archive. No image pixels were opened, no label was transferred to Webb and there were no split changes, fitting, release scoring, or discovery claims.

[Input coordinates](slacs-ifu-webb/positions.json) · [CADC result](slacs-ifu-webb/cadc-result.json) · [Release-coordinate result](slacs-ifu-webb/release-result.json) · [CADC reproducer](slacs-ifu-webb/cadc.py) · [Release reproducer](slacs-ifu-webb/release.py)

This research used the facilities of the Canadian Astronomy Data Centre operated by the National Research Council of Canada with the support of the Canadian Space Agency.
