# User Interface Metrics (UIM)

User Interface Metrics (UIM) computes quantitative metrics of graphical user interfaces (GUIs) from screenshots and live web pages. The metrics cover visual complexity, color perception, aesthetics, visual saliency, and accessibility.

UIM is the successor of [Aalto Interface Metrics (AIM)](https://github.com/aalto-ui/aim) by the User Interfaces group at Aalto University. AIM introduced the metric collection, the evaluation service, and the reference data set (Oulasvirta et al., 2018). UIM keeps these parts and replaces the infrastructure around them.

## What UIM measures

UIM groups its metrics into four categories:

- **Perceptual fluency:** visual complexity, clutter, symmetry, balance, and grid alignment.
- **Color perception:** colorfulness, color variety, luminance, and simulated color vision deficiency.
- **Aesthetics:** predicted aesthetic quality (NIMA) and color harmony.
- **Accessibility:** target size, text size, text contrast, reflow, and readability.

Most metrics analyze a screenshot. Some also use the detected GUI elements (segments). The accessibility metrics analyze the rendered document of a URL. The [metrics reference](metrics.md) lists every metric with its results, score ranges, and citations.

## Ways to use UIM

| Interface | Use case | Documentation |
| --- | --- | --- |
| Command line (`uim`) | Evaluate screenshots, URLs, and folders | [Usage](usage.md#command-line) |
| Python API (`uim.evaluate`) | Analysis scripts and notebooks | [Usage](usage.md#python-api) |
| Web application | Interactive evaluation with reference histograms | [Web application and API](web-api.md) |
| REST and WebSocket API | Integration with other tools | [Web application and API](web-api.md#rest-api) |

## Interpreting results

Each numeric result comes with its percentile in a reference dataset. By default, desktop results refer to 700 and mobile results to 699 home pages sampled from the Tranco list of popular domains in December 2026. The good, normal, and bad labels of image metrics mark the bottom quartile, the middle half, and the top quartile of ALEXA_500, a set of 427 screenshots of popular websites from 2023. Percentiles and labels describe how a GUI compares to popular websites. The [methods page](methods.md) explains capture, normalization, the reference data, and the limitations of each kind of metric.

## Citation

Cite UIM ([doi:10.5281/zenodo.25044837](https://doi.org/10.5281/zenodo.25044837)), the AIM paper, and the publications of the metrics you report. The [README](https://github.com/M-Colley/user-interface-metrics#citation) contains BibTeX entries.
