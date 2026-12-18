# Real-world threshold selection and validation for method-level Android obfuscation localization

This repository contains the labels, thresholds and code behind the real-world
(wild) analysis of the paper *Method-Level Android Obfuscation Detection using Graph and
Bytecode Representations* (under review). The ensemble is applied to KronoDroid malware and
APKPure benign applications; its decision thresholds are chosen on methods
labeled by a large language model (LLM) and checked against manually labeled
methods.

## Version

* **1.2 (18 December 2026).** The ensemble is validated against the blind
  manual labels (`manual_label_blind`), as in the paper; the label after the
  author's review (`manual_label_reviewed`, the reference of versions 1.0 and
  1.1) is only compared with the LLM labels. Thresholds and LLM labels are
  unchanged.
* **1.1 (18 December 2026).** Renaming scores are those of the renaming
  ensemble reported in the paper (mixed setting, four obfuscators); the
  renaming threshold is 0.46. Added the number of parameters and the parameter
  lists of each method (`n_params`, `parameter_lists`), the stratum sizes
  (`data/strata.csv`) and the weighted measures in `code/validate.py`. Removed
  the empty `manual_note` column. Control-flow and string-encryption data are
  unchanged.
* **1.0 (15 December 2026).** First release; renaming scores of an earlier
  renaming ensemble (mixed setting, three obfuscators), threshold 0.39.

## Contents

| Path | Content |
|---|---|
| `guideline/labeling_guideline.md` | The instructions (prompt) given to the LLM |
| `data/llm_labels.csv` | Threshold-selection sample: 14,999 methods labeled by the LLM |
| `data/manual_labels.csv` | Validation sample: 600 methods with blind and reviewed manual labels and LLM labels |
| `data/strata.csv` | Sampling strata of the threshold-selection sample and their sizes |
| `data/thresholds.json` | Thresholds used in the paper |
| `code/validate.py` | Reproduces the threshold selection, cross-validation, weighted measures and manual validation |
| `code/se_rule.py` | Decoding-pattern rule applied to string-encryption detections |

Method bytecode is not redistributed; methods are identified by application,
class, method name and parameter types.

## Unit of analysis

A method is identified by its application, class, name and number of
parameters (`app`, `class`, `method`, `n_params`), the unit in which the
paper counts methods. Overloads with the same name and number of parameters
form one unit with one ensemble score; the samples contain only units with at
most six method bodies, and the LLM was shown all bodies of the unit.
`parameter_lists` gives their parameter types. The same class and method name
can therefore occur in several rows with different `n_params`. Within each
technique, the unit is unique in each file, and no unit occurs in both samples.

## Labeling

* **LLM:** Claude Opus 5.5, high reasoning effort. Each prompt shows the bytecode
  of one method (converted from dex; constant-pool indices replaced by `#`,
  branch targets relative) and asks about one technique. Answers are `yes`,
  `no` or `unsure` with evidence codes from the guideline; `unsure` counts as
  `no`. Methods were labeled in batches of twenty, each batch in a separate
  session that saw only its own methods.
* **Reference labels (validation sample):** one of the authors also labeled
  these methods, without access to the model scores or the LLM labels; these
  blind labels (`manual_label_blind`) serve as the reference. Where the
  author's label and the LLM's label differed, the author re-examined the
  bytecode of the method (`manual_label_reviewed`); this review measures how
  reliable the LLM labels are and is not used to score the ensemble. The blind
  labels agree with the LLM labels on 94.5% of the methods for renaming, 97.0%
  for string encryption and 98.0% for control-flow obfuscation (Cohen's kappa
  0.89, 0.86 and 0.92); after the review, the author's labels agree with them
  on 99.0% to 99.5% (kappa from 0.96 to 0.98).

## Samples

* **Threshold selection:** for each technique, 5,000 methods drawn from the
  analyzed methods that every member of the ensemble scores and whose unit has
  at most six bodies (for string encryption, the method must also contain a
  string constant): 1,250 from each combination of corpus (malware, benign)
  and stratum, at random within each stratum. Methods drawn in earlier
  samples, including the validation sample, were excluded before drawing.
  One string-encryption method received no LLM answer and is excluded (4,999
  methods).
* **Manual validation:** a separately drawn sample of 600 methods, 200 per
  technique and 50 per stratum. It is not used for threshold selection.

### Strata

The stratum (`stratum_detected`) is the decision of the ensemble at its
validation threshold, the threshold that maximizes F1 on the validation
applications of the mixed setting, at the time the samples were drawn
(`stratum_threshold` in `strata.csv`). For control-flow obfuscation and string
encryption this is the ensemble whose scores are given here. The renaming
samples were drawn with the earlier renaming ensemble of version 1.0
(validation threshold 0.3578); `ensemble_score` now holds the score of the
current renaming ensemble, so for renaming the stratum does not follow from
the score in the file. At its own validation threshold (0.40), the current
ensemble would place 43 of the 5,000 LLM-labeled and 3 of the 200 manually
labeled renaming methods in the other stratum.

The strata are part of the sampling design, so the weights below refer to the
strata as drawn and hold for any classifier applied to the sample, including
the current renaming ensemble. `N_h` in `strata.csv` is the number of analyzed
methods in the stratum after the exclusion described above. A method of
stratum h is weighted by N_h / n_h, where n_h is the number of labeled methods
in the stratum; weighted precision, recall and F1 then refer to all analyzed
methods that meet the sampling conditions rather than to the balanced sample.

## Thresholds

For each technique, the threshold is

    t* = argmax_t F1(t),  t in {0.01, 0.02, ..., 0.99}

where a method is detected if its ensemble score is at least t and F1 is
computed against the LLM labels, every labeled method counting once; ties go
to the smallest t. The choice is checked with five-fold cross-validation
grouped by application. For string encryption a detection additionally
requires a decoding pattern (`code/se_rule.py`).

| Technique | Threshold |
|---|---|
| Renaming | 0.46 |
| Control-flow obfuscation | 0.65 |
| String encryption | 0.77 + decoding pattern |

## Columns

`llm_labels.csv`

| Column | Meaning |
|---|---|
| `method_id` | Identifier of the labeled method |
| `technique` | `renaming`, `control_flow` or `string_encryption` |
| `corpus` | `malware` (KronoDroid) or `benign` (APKPure) |
| `app` | Application: `mw_krono_real_<SHA-256>` or `bw_apkpure_<name>` |
| `class`, `method` | Class and method name |
| `n_params` | Number of parameters |
| `parameter_lists` | Parameter types of the bodies of the unit, `;`-separated (one list per body) |
| `ensemble_score` | Soft-voting ensemble score (renaming: six decimals, others: four) |
| `stratum_detected` | Sampling stratum: ensemble decision at the validation threshold at sampling time (see Strata) |
| `se_decoding_pattern` | String encryption only: decoding pattern found by `se_rule.py`, empty if none |
| `llm_answer` | `yes`, `no` or `unsure` |
| `llm_evidence` | Evidence codes of a `yes` answer (guideline), `;`-separated |
| `llm_reason` | One-sentence rationale given by the LLM |

`manual_labels.csv` has the same identifying columns, `manual_label_blind`
(blind manual label, the reference; 1 = technique present),
`manual_label_reviewed` (manual label after the review of the disagreements
with the LLM) and `llm_label` (1 = LLM answered `yes`).

`strata.csv`

| Column | Meaning |
|---|---|
| `technique`, `corpus`, `stratum_detected` | Stratum of the threshold-selection sample |
| `stratum_threshold` | Validation threshold that defined the stratum (rounded) |
| `N_h` | Analyzed methods in the stratum that meet the sampling conditions |
| `n_sampled` | Methods drawn from the stratum |

## Reproducing the numbers

    python -m pip install -r requirements.txt
    python code/validate.py            # B = 2000 bootstrap resamples, about a minute

The script prints, per technique, the selected threshold, F1 at the threshold,
cross-validated F1 and fold thresholds, agreement and Cohen's kappa with the
LLM; the threshold selected with stratum weights and the weighted precision,
recall and F1 at the selected threshold; and, on the manual sample, the
agreement of the blind and of the reviewed manual labels with the LLM labels,
ensemble-reference and ensemble-LLM agreement, and precision, recall and F1 of
the ensemble against the blind reference labels with 95% bootstrap confidence
intervals over applications (resampled within each corpus).

### Correspondence with the paper

Output of `python code/validate.py` and the values of the paper (table of wild
thresholds and their validation, and the text of the threshold-selection
section). Agreement is given as percentage (Cohen's kappa).

| Measure | Renaming | Control-flow | String encryption |
|---|---|---|---|
| LLM-labeled methods | 5,000 | 5,000 | 4,999 |
| Threshold | 0.46 | 0.65 | 0.77 |
| F1 at the threshold | 94.3 | 96.2 | 92.0 |
| Cross-validated F1 | 94.1 | 96.2 | 90.4 |
| Fold thresholds | 0.42-0.46 | 0.65 | 0.77-0.86 |
| Ensemble-LLM agreement | 94.3 (0.89) | 98.4 (0.95) | 97.2 (0.90) |
| Threshold with stratum weights | 0.46 | 0.64 | 0.77 |
| Weighted precision / recall / F1 | 98.3 / 92.4 / 95.2 | 98.9 / 69.4 / 81.6 | 92.2 / 83.9 / 87.8 |
| Positive reference labels (of 200) | 105 | 28 | 25 |
| Reference differs from LLM (methods) | 11 | 4 | 6 |
| Blind-LLM agreement | 94.5 (0.89) | 98.0 (0.92) | 97.0 (0.86) |
| Reviewed-LLM agreement | 99.0 (0.98) | 99.5 (0.98) | 99.0 (0.96) |
| Ensemble-reference agreement | 93.0 (0.86) | 96.0 (0.84) | 94.0 (0.73) |
| Ensemble precision / recall | 96.0 / 90.5 | 83.3 / 89.3 | 76.0 / 76.0 |
| Ensemble F1 [95% CI] | 93.1 [89.1, 96.5] | 86.2 [74.3, 94.3] | 76.0 [61.5, 88.0] |

The reference labels are the blind manual labels; they differ from the LLM
labels in 21 of the 600 methods.

## License

Code: MIT (`LICENSE`). Data and guideline: CC BY 4.0 (`LICENSE-DATA`).
The analyzed applications are publicly available from KronoDroid and APKPure.
