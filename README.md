# Real-world threshold selection and validation for method-level Android obfuscation localization

This repository contains the labels, thresholds and code behind the real-world
(wild) analysis of the paper *Method-Level Android Obfuscation Detection using Graph and
Bytecode Representations* (under review). The ensemble is applied to KronoDroid malware and
APKPure benign applications; its decision thresholds are chosen on methods
labeled by a large language model (LLM) and checked against manually labeled
methods.

## Contents

| Path | Content |
|---|---|
| `guideline/labeling_guideline.md` | The instructions (prompt) given to the LLM |
| `data/llm_labels.csv` | Threshold-selection sample: 14,999 methods labeled by the LLM |
| `data/manual_labels.csv` | Validation sample: 600 methods with reference labels and LLM labels |
| `data/thresholds.json` | Thresholds used in the paper |
| `code/validate.py` | Reproduces the threshold selection, cross-validation and manual validation |
| `code/se_rule.py` | Decoding-pattern rule applied to string-encryption detections |

Method bytecode is not redistributed; methods are identified by application,
class and method name.

## Labeling

* **LLM:** Claude Opus 5.5, high reasoning effort. Each prompt shows the bytecode
  of one method (converted from dex; constant-pool indices replaced by `#`,
  branch targets relative) and asks about one technique. Answers are `yes`,
  `no` or `unsure` with evidence codes from the guideline; `unsure` counts as
  `no`. Methods were labeled in batches of twenty, each batch in a separate
  session that saw only its own methods.
* **Reference labels (validation sample):** one of the authors also labeled
  these methods, without access to the ensemble scores; where the author's
  label and the LLM's label differed, the author re-examined the bytecode and
  set the final label (`manual_label`). `manual_note` gives the author's
  comment for these methods.

## Samples

* **Threshold selection:** for each technique, 5,000 methods drawn from the
  analyzed methods, 1,250 from each combination of corpus (malware, benign)
  and ensemble decision at the controlled-corpus validation threshold
  (`stratum_detected`), at random within each stratum. One string-encryption
  method received no LLM answer and is excluded (4,999 methods).
* **Manual validation:** a separately drawn sample of 600 methods, 200 per
  technique and 50 per stratum. It is not used for threshold selection.

## Thresholds

For each technique, the threshold is

    t* = argmax_t F1(t),  t in {0.01, 0.02, ..., 0.99}

where a method is detected if its ensemble score is at least t and F1 is
computed against the LLM labels. The choice is checked with five-fold
cross-validation grouped by application. For string encryption a detection
additionally requires a decoding pattern (`code/se_rule.py`).

| Technique | Threshold |
|---|---|
| Renaming | 0.39 |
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
| `ensemble_score` | Soft-voting ensemble score |
| `stratum_detected` | Ensemble decision at the controlled-corpus validation threshold (sampling stratum) |
| `se_decoding_pattern` | String encryption only: decoding pattern found by `se_rule.py`, empty if none |
| `llm_answer` | `yes`, `no` or `unsure` |
| `llm_evidence` | Evidence codes of a `yes` answer (guideline), `;`-separated |
| `llm_reason` | One-sentence rationale given by the LLM |

`manual_labels.csv` has the same identifying columns, `manual_label` (reference
label, 1 = technique present), `llm_label` (1 = LLM answered `yes`) and
`manual_note`.

## Reproducing the numbers

    python -m pip install -r requirements.txt
    python code/validate.py            # B = 2000 bootstrap resamples, about a minute

The script prints, per technique, the selected threshold, F1 at the threshold,
cross-validated F1 and fold thresholds, agreement and Cohen's kappa with the
LLM; and, on the manual sample, LLM-manual, ensemble-manual and ensemble-LLM
agreement, and precision, recall and F1 of the ensemble with 95% bootstrap
confidence intervals over applications (resampled within each corpus).

## License

Code: MIT (`LICENSE`). Data and guideline: CC BY 4.0 (`LICENSE-DATA`).
The analyzed applications are publicly available from KronoDroid and APKPure.
