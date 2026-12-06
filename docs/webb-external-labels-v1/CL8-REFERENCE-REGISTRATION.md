# CL8 coordinate registration against two independent Webb cutouts

The [DAWN cutout API](https://dawn-cph.github.io/dja/general/api_summary/) returned two WCS-bearing 480 × 480 cutouts, sampled at 0.05″ per pixel, in F115W and F277W. The `size=12` request yielded 24″-wide images. Both positions and the published center are within those arrays. The four exact original/reference inputs and returned file sizes are in the [acquisition receipt](cl8-reference-receipt.json). Homebox acquired 3,732,480 reference bytes and reverified the 6,909,635-byte author archive before extracting the two published members. The DAWN references are **not** treated as the authors' original reduction.

The initial inventory used HDU names to identify weights, which did not work because both extensions share the filter name. [Pinned Grizli producer code](https://github.com/gbrammer/grizli/blob/fd9ca39ae4f7f3055cbaed59d8d6f3e51dcbee3f/grizli/aws/api_cutout.py#L333-L392) defines `EXTVER`. Reopening and hashing both exact returned FITS files confirmed HDU 0 has `EXTVER=SCI`, HDU 1 `EXTVER=WHT`. All 230,400 pixels in each reference passed finite SCI and positive finite WHT checks; the weight grid matched SCI at four corners and the center. The first cross-run artifact extraction used a nested path and opened no images; the corrected run reused the same pinned artifact without fetching new astronomy files.

## Measured registration

We excluded the central 18 author pixels, used a five-pixel grid out to a radius of 100 pixels and fit the two filters independently. At the author's nominal 0.03″ sampling we tried both parities, rotations and translations, comparing asinh-scaled fluxes using normalized correlation. We checked each fit on the other filter without changing its parameters and applied four fixed 6.5″ translation controls per band. The table shows the tested gate, not a lens model.

| Filter | Fit samples | Own-fit correlation | Correlation with other band's fit | Highest fixed wrong-offset control |
| --- | ---: | ---: | ---: | ---: |
| F115W | 1209 | 0.9695 | 0.9650 | 0.1101 |
| F277W | 1179 | 0.9704 | 0.9689 | 0.1511 |

The two transforms agreed within 0.063″ at the three tested positions, passing the 0.08″ gate. This spread is an internal cross-band agreement, not an absolute astrometric error. Approximate zero-indexed coordinates in the original CL8 arrays:

| DAWN or paper position | F115W x, y | F277W x, y |
| --- | --- | --- |
| Published center | 146.50, 150.07 | 146.98, 151.28 |
| 5019/21909 | 149.09, 147.47 | 149.52, 148.65 |
| 6368/10240 | 97.61, 113.93 | 97.45, 116.01 |

Code and measured values: [acquisition code](cl8_reference_audit.py), [geometry test](cl8_registration.py), [registration receipt](cl8-registration-receipt.json). A registered spectrum position does not establish which pixels the paper assigned to the proposed arc. The paper does not provide its arc coordinate or region here; no classification or new training/test label was made. No spectra were downloaded and no lens model was fitted or scored.
